"""Masari agent tools — every function here reads/writes real state.

The agent loop (agent.py) calls these tools; the API exposes them too.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timedelta, timezone

from . import db, llm
from .matching import days_left as compute_days_left, score_opportunity
from .models import (
    Application,
    ApplicationCreate,
    ApplicationStatus,
    ApplicationUpdate,
    EssayFeedback,
    EssayResult,
    InterviewEvaluation,
    InterviewQuestion,
    InterviewAnswerResult,
    Match,
    Opportunity,
    Reminder,
    Roadmap,
    RoadmapTask,
    Student,
    StudentCreate,
    StudentProfile,
)
from .seed import DEMO_STUDENT, SEED_OPPORTUNITIES

DEMO_STUDENT_ID = "stu_demo_mariam"


def _uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def _today() -> date:
    return datetime.now(timezone.utc).date()


# ---------------------------------------------------------------------------
# Opportunity index
# ---------------------------------------------------------------------------

def opportunity_index() -> list[Opportunity]:
    return [Opportunity(**o) for o in SEED_OPPORTUNITIES]


def get_opportunity(opp_id: str) -> Opportunity | None:
    for o in opportunity_index():
        if o.id == opp_id:
            return o
    return None


_ORG_STOPWORDS = frozenset(
    {
        "university",
        "colleges",
        "college",
        "group",
        "foundation",
        "programme",
        "program",
        "student",
        "students",
        "school",
        "schools",
        "national",
        "international",
        "local",
        "host",
        "partners",
        "republic",
    }
)


def find_opportunity_by_text(text: str) -> Opportunity | None:
    low = (text or "").lower()
    best: tuple[int, Opportunity] | None = None
    for o in opportunity_index():
        score = 0
        if o.id.lower() in low:
            score += 5
        for word in re.findall(r"[a-z]+", o.title.lower()):
            if len(word) > 3 and word in low:
                score += 1
        for word in re.findall(r"[a-z]+", o.org.lower()):
            if len(word) > 3 and word not in _ORG_STOPWORDS and word in low:
                score += 2
        if score and (best is None or score > best[0]):
            best = (score, o)
    return best[1] if best else None


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

def create_student(payload: StudentCreate, student_id: str | None = None) -> Student:
    sid = student_id or _uid("stu")
    existing = db.query_one("SELECT created_at FROM students WHERE id = ?", (sid,)) if student_id else None
    created = existing["created_at"] if existing else db.now_iso()
    data = payload.profile.model_dump(mode="json")
    db.execute(
        "INSERT OR REPLACE INTO students(id, data, story, created_at) VALUES (?, ?, ?, ?)",
        (sid, db.jdump(data), payload.story, created),
    )
    return Student(id=sid, created_at=created, **payload.model_dump())


def get_student(student_id: str) -> Student | None:
    row = db.query_one("SELECT * FROM students WHERE id = ?", (student_id,))
    if not row:
        return None
    data = db.jload(row["data"], {})
    return Student(
        id=row["id"],
        created_at=row["created_at"],
        profile=StudentProfile(**data),
        story=row["story"] or "",
    )


def list_students() -> list[Student]:
    rows = db.query_all("SELECT id FROM students ORDER BY created_at")
    out = []
    for r in rows:
        s = get_student(r["id"])
        if s:
            out.append(s)
    return out


def update_student(student_id: str, payload: StudentCreate) -> Student | None:
    if not get_student(student_id):
        return None
    student = create_student(payload, student_id=student_id)
    # Matches, the roadmap and roadmap reminders are all derived from the
    # profile. Drop them so the dashboard can never show stale eligibility
    # after a profile edit (they are recomputed on the next discover/plan).
    _invalidate_derived(student_id)
    return student


def _invalidate_derived(student_id: str) -> None:
    db.execute("DELETE FROM matches WHERE student_id = ?", (student_id,))
    db.execute("DELETE FROM roadmaps WHERE student_id = ?", (student_id,))
    db.execute("DELETE FROM reminders WHERE student_id = ? AND application_id IS NULL", (student_id,))


def ensure_demo_student() -> Student:
    existing = get_student(DEMO_STUDENT_ID)
    if existing:
        return existing
    student = create_student(StudentCreate(**DEMO_STUDENT), student_id=DEMO_STUDENT_ID)
    return student


# ---------------------------------------------------------------------------
# Discovery / matching
# ---------------------------------------------------------------------------

def _store_matches(student_id: str, matches: list[Match]) -> None:
    ts = db.now_iso()
    for m in matches:
        db.execute(
            """
            INSERT INTO matches(student_id, opportunity_id, fit_score, eligibility, reasons, gaps, dimensions, scored_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id, opportunity_id) DO UPDATE SET
                fit_score = excluded.fit_score,
                eligibility = excluded.eligibility,
                reasons = excluded.reasons,
                gaps = excluded.gaps,
                dimensions = excluded.dimensions,
                scored_at = excluded.scored_at
            """,
            (
                student_id,
                m.opportunity_id,
                m.fit_score,
                m.eligibility,
                db.jdump(m.reasons),
                db.jdump(m.gaps),
                db.jdump(m.dimensions),
                ts,
            ),
        )


def discover(student_id: str, limit: int = 8) -> list[Match]:
    student = get_student(student_id)
    if not student:
        raise ValueError("student_not_found")
    matches: list[Match] = []
    for opp in opportunity_index():
        matches.append(score_opportunity(student.profile, opp))
    _store_matches(student_id, matches)
    eligible = [m for m in matches if m.eligibility == "eligible"]
    eligible.sort(key=lambda m: (-m.fit_score, m.days_left))
    return eligible[: max(1, min(limit, 30))]


def _match_from_row(row, opp: Opportunity) -> Match:
    return Match(
        opportunity_id=opp.id,
        title=opp.title,
        org=opp.org,
        type=opp.type,
        deadline=opp.deadline,
        days_left=compute_days_left(opp.deadline),
        location=opp.location,
        benefits=opp.benefits,
        source_url=opp.source_url,
        verified=opp.verified,
        eligibility=row["eligibility"],
        fit_score=row["fit_score"],
        reasons=db.jload(row["reasons"], []),
        gaps=db.jload(row["gaps"], []),
        dimensions=db.jload(row["dimensions"], {}),
        tags=opp.tags,
        effort=opp.effort,
        competitiveness=opp.competitiveness,
    )


def get_matches(student_id: str) -> list[Match]:
    rows = db.query_all(
        "SELECT * FROM matches WHERE student_id = ? ORDER BY (eligibility = 'eligible') DESC, fit_score DESC, opportunity_id",
        (student_id,),
    )
    out: list[Match] = []
    for row in rows:
        opp = get_opportunity(row["opportunity_id"])
        if opp:
            out.append(_match_from_row(row, opp))
    return out


# ---------------------------------------------------------------------------
# Roadmap
# ---------------------------------------------------------------------------

def _sync_reminders(student_id: str, roadmap: Roadmap, matches: dict[str, Match]) -> None:
    db.execute("DELETE FROM reminders WHERE student_id = ? AND application_id IS NULL", (student_id,))
    created = db.now_iso()
    for m in matches.values():
        # Submit reminder ~3 days before deadline (but never in the past)
        submit_due = max(_today(), datetime.strptime(m.deadline, "%Y-%m-%d").date() - timedelta(days=3))
        db.execute(
            "INSERT INTO reminders(id, student_id, application_id, opportunity_id, due_date, message, done, created_at) VALUES (?, ?, NULL, ?, ?, ?, 0, ?)",
            (
                _uid("rem"),
                student_id,
                m.opportunity_id,
                submit_due.isoformat(),
                f"Submit '{m.title}' — deadline {m.deadline}",
                created,
            ),
        )
        draft_due = min(submit_due - timedelta(days=3), _today() + timedelta(days=14))
        db.execute(
            "INSERT INTO reminders(id, student_id, application_id, opportunity_id, due_date, message, done, created_at) VALUES (?, ?, NULL, ?, ?, ?, 0, ?)",
            (
                _uid("rem"),
                student_id,
                m.opportunity_id,
                max(_today(), draft_due).isoformat(),
                f"Finish first essay draft for '{m.title}'",
                created,
            ),
        )


def build_roadmap(student_id: str, limit: int = 4) -> Roadmap:
    student = get_student(student_id)
    if not student:
        raise ValueError("student_not_found")
    matches = [m for m in get_matches(student_id) if m.eligibility == "eligible"]
    if not matches:
        matches = discover(student_id, limit=limit)
    matches = matches[: max(1, min(limit, 6))]
    if not matches:
        roadmap = Roadmap(
            student_id=student_id,
            generated_at=db.now_iso(),
            target_opportunities=[],
            summary="No eligible opportunities found yet. Broaden your profile or update your grades/interests.",
            tasks=[],
        )
        _save_roadmap(roadmap)
        return roadmap

    today = _today()
    tasks: list[RoadmapTask] = []
    week_counter = 0

    def add_task(
        week: int,
        title: str,
        detail: str,
        category: str,
        opp: Match | None = None,
        due: date | None = None,
    ) -> None:
        due_date = due or (today + timedelta(days=7 * week))
        tasks.append(
            RoadmapTask(
                id=_uid("task"),
                week=week,
                due_date=due_date.isoformat(),
                title=title,
                detail=detail,
                opportunity_id=opp.opportunity_id if opp else None,
                opportunity_title=opp.title if opp else None,
                category=category,  # type: ignore[arg-type]
            )
        )

    # Week 0: cross-cutting foundations
    add_task(
        0,
        "Create your master documents folder",
        "Scan your latest transcript, passport/Emirates ID, CV, certificates and a list of 2 teachers for references. Store them in one place so each application is fast.",
        "documents",
    )
    add_task(
        0,
        "Shortlist your top targets",
        f"Review your {len(matches)} matched opportunities with a parent or counsellor. Confirm eligibility and exact deadlines on each official source page (links in the Opportunities tab).",
        "research",
    )

    for i, m in enumerate(matches):
        opp = get_opportunity(m.opportunity_id)
        dl = max(2, m.days_left)
        # Schedule work backwards from the deadline, but keep everything starting ASAP.
        submit_week = min(max(2, (dl // 7) - 1), 6 + i)
        submit_day = min(today + timedelta(days=7 * submit_week), today + timedelta(days=max(1, dl - 2)))
        if submit_day < today:
            submit_day = today + timedelta(days=3)
        prep_week = max(0, min(2, submit_week - 2))
        essay_week = max(0, min(3, submit_week - 1))
        req = ", ".join(opp.requirements[:3]) if opp else "Check the official requirements"

        add_task(
            max(1, min(prep_week + 1 + i, 4)),
            f"Check eligibility + collect documents: {m.title}",
            f"Open {m.source_url} and confirm dates and rules. Requirements: {req}.",
            "documents",
            m,
        )
        add_task(
            essay_week,
            f"Draft your essay for {m.title}",
            f"Use the Essay Coach with the prompt for {m.org}. Aim for 250–400 words, one real story and one measurable achievement.",
            "essay",
            m,
            due=today + timedelta(days=7 * essay_week + 2),
        )
        add_task(
            max(1, prep_week + 1),
            f"Request a reference / school nomination for {m.title}",
            "Ask a teacher or mentor early and share your CV + a few bullet points about what you want them to highlight.",
            "references",
            m,
        )
        add_task(
            submit_week,
            f"Submit: {m.title}",
            f"Final check on {m.org}'s portal, then submit with at least 2 days to spare. Mark the tracker as Submitted.",
            "submit",
            m,
            due=submit_day,
        )

    # Skills boosters
    add_task(
        1,
        "Practice a mock interview",
        "Run the 5-question Mock Interview for your top choice. Save the feedback and repeat in 2 weeks.",
        "interview",
        matches[0],
        due=today + timedelta(days=9),
    )
    add_task(
        2,
        "Strengthen one evidence point",
        "Add a concrete result to your CV (olympiad rank, project outcome, volunteer hours). Numbered achievements are remembered.",
        "skills",
    )
    add_task(
        4,
        "Mid-plan review",
        "Re-run Discover, mark completed tasks, and check upcoming deadlines in your Tracker.",
        "research",
    )

    tasks.sort(key=lambda t: (t.due_date, t.week))
    summary = (
        f"A {max(t.week for t in tasks) + 1}-week plan targeting {len(matches)} opportunities: "
        + ", ".join(m.title for m in matches)
        + ". Next up: "
        + tasks[0].title
        + "."
    )
    roadmap = Roadmap(
        student_id=student_id,
        generated_at=db.now_iso(),
        target_opportunities=[m.opportunity_id for m in matches],
        summary=summary,
        tasks=tasks,
    )
    _save_roadmap(roadmap)
    _sync_reminders(student_id, roadmap, {m.opportunity_id: m for m in matches})
    return roadmap


def _save_roadmap(roadmap: Roadmap) -> None:
    db.execute(
        "INSERT INTO roadmaps(student_id, data, generated_at) VALUES (?, ?, ?) ON CONFLICT(student_id) DO UPDATE SET data = excluded.data, generated_at = excluded.generated_at",
        (roadmap.student_id, db.jdump(roadmap.model_dump(mode="json")), roadmap.generated_at),
    )


def get_roadmap(student_id: str) -> Roadmap | None:
    row = db.query_one("SELECT data FROM roadmaps WHERE student_id = ?", (student_id,))
    if not row:
        return None
    return Roadmap(**db.jload(row["data"]))


def toggle_roadmap_task(student_id: str, task_id: str) -> Roadmap | None:
    roadmap = get_roadmap(student_id)
    if not roadmap:
        return None
    for t in roadmap.tasks:
        if t.id == task_id:
            t.done = not t.done
            _save_roadmap(roadmap)
            return roadmap
    return None


# ---------------------------------------------------------------------------
# Essay coach
# ---------------------------------------------------------------------------

def _heuristic_essay_feedback(text: str, opp: Opportunity, student: Student) -> EssayFeedback:
    words = re.findall(r"[A-Za-z0-9%'’\-]+", text)
    wc = len(words)
    low = text.lower()
    paragraphs = len([p for p in re.split(r"\n\s*\n|\n", text.strip()) if p.strip()])
    numbers = len(re.findall(r"\d", text))
    org_mentioned = any(w.lower() in low for w in re.findall(r"[A-Za-z]{4,}", opp.org))
    field_mentioned = any(f.lower() in low for f in opp.fields if f.lower() not in ("any", "all"))
    has_story = any(p in low for p in ("i ", "my ", "when i", "i've", "i was"))
    has_future = any(w in low for w in ("will", "hope", "plan", "future", "contribute", "dream", "goal"))
    has_evidence = bool(re.search(r"\d", text))

    clarity = min(5, 2 + (1 if 120 <= wc <= 650 else 0) + (1 if paragraphs >= 3 else 0) + (1 if wc >= 180 else 0))
    specificity = min(5, 1 + min(2, numbers // 2) + (1 if has_story else 0) + (1 if has_evidence else 0))
    motivation = min(5, 2 + (1 if has_story else 0) + (1 if has_future else 0) + (1 if wc >= 160 else 0))
    fit = min(5, 2 + (2 if org_mentioned else 0) + (1 if field_mentioned else 0))
    structure = min(5, 2 + (1 if paragraphs >= 4 else 0) + (1 if wc >= 180 else 0) + (1 if has_future else 0))

    strengths: list[str] = []
    improvements: list[str] = []
    if has_story:
        strengths.append("Uses a personal, first-person story — this makes it memorable")
    if has_evidence:
        strengths.append("Includes concrete details/numbers that back up your claims")
    if org_mentioned:
        strengths.append(f"Explicitly connects to {opp.org} — shows genuine interest")
    if has_future:
        strengths.append("Articulates a clear future goal")
    if cuts := (paragraphs >= 3 and 150 <= wc <= 650):
        strengths.append("Readable length and structure")
    if not strengths:
        strengths.append("You have a starting draft — the raw material is there")

    if wc < 150:
        improvements.append("Expand to roughly 250–400 words with one full story and one result")
    if not has_evidence:
        improvements.append("Add at least one measurable achievement (rank, %, hours, number of people impacted)")
    if not org_mentioned:
        improvements.append(f"Name {opp.org} and explain why this specific programme — not any scholarship")
    if not has_story:
        improvements.append("Open with a specific moment from your life instead of a general statement")
    if paragraphs < 4:
        improvements.append("Break the draft into 4–5 short paragraphs: hook, academic spark, programme fit, impact, goal")
    if "passion" in low and not has_evidence:
        improvements.append("Replace abstract words like 'passion' with a concrete action you took")
    improvements.append("Read it aloud once; cut any sentence that doesn't add new information")

    return EssayFeedback(
        word_count=wc,
        strengths=strengths[:4],
        improvements=improvements[:5],
        rubric={
            "clarity": clarity,
            "specificity": specificity,
            "motivation": motivation,
            "fit": fit,
            "structure": structure,
        },
    )


def _template_essay(student: Student, opp: Opportunity, story: str) -> tuple[list[str], str]:
    p = student.profile
    story_text = (story or student.story or "").strip()
    if not story_text:
        story_text = (
            f"For as long as I can remember, I have been drawn to {', '.join(p.interests[:2]) or 'how things work'}. "
            "One moment that shaped me was building my first independent project and seeing, for the first time, "
            "how curiosity becomes something useful for other people."
        )
    top_subjects = sorted(p.subjects.items(), key=lambda kv: kv[1], reverse=True)[:3]
    strengths = ", ".join(p.strengths[:3]) or "curiosity, persistence and a habit of finishing hard things"
    interest = ", ".join(p.interests[:3]) or "my chosen field"
    goal = p.goals or f"make a meaningful contribution through {interest}"

    outline = [
        "Hook: a specific moment that sparked your interest (your story)",
        f"Academic spark: what you have done in {interest} (subjects, projects, results)",
        f"Programme fit: why {opp.org} and '{opp.title}' specifically (cite the benefit: {opp.benefits})",
        "Impact: a problem you want to solve and who benefits",
        f"Future goal: {goal}",
        "Closing: how this opportunity is the bridge to that future",
    ]
    academic = "; ".join(f"{name} ({score:.0f}%)" for name, score in top_subjects) or "a strong academic record"
    draft = (
        f"{story_text}\n\n"
        f"That experience is part of why I have pushed myself academically. My strongest subjects are {academic}, "
        f"and my teachers would describe me as {strengths}. I do not just enjoy {interest} — I enjoy turning it into "
        f"results, asking better questions, and bringing others along in the work.\n\n"
        f"I am applying for {opp.title} at {opp.org} because it offers {opp.benefits.lower()}. "
        f"{'The programme aligns closely with my focus on ' + interest + ' and would give me the structure and mentorship I am looking for.' if 'any' not in opp.fields else 'The programme is open to ambitious students from every field, and it fits the direction I have already started building.'} "
        f"I want to be among students who take ideas seriously, and I intend to contribute the same curiosity and discipline to the cohort.\n\n"
        f"Longer term, {goal[0].lower() + goal[1:] if goal else 'I want to make a meaningful contribution'}. "
        f"I also want to use what I learn to give back — by mentoring younger students and working on problems that matter in the UAE and beyond.\n\n"
        f"{opp.title} is the next step toward that future. I would be grateful for the opportunity to study with {opp.org} "
        f"and to show through my work that this scholarship would be in good hands."
    )
    return outline, draft


def essay_coach(student_id: str, opportunity_id: str, story: str = "") -> EssayResult:
    student = get_student(student_id)
    if not student:
        raise ValueError("student_not_found")
    opp = get_opportunity(opportunity_id)
    if not opp:
        raise ValueError("opportunity_not_found")

    outline, draft = _template_essay(student, opp, story)
    llm_used = False
    if llm.available():
        prompt = (
            f"Write a first-person scholarship/application essay draft (300-380 words, 5 short paragraphs) for {student.profile.name}, "
            f"age {student.profile.age}, applying to '{opp.title}' at {opp.org} ({opp.description}). "
            f"Benefits: {opp.benefits}. Interests: {', '.join(student.profile.interests)}. Strengths: {', '.join(student.profile.strengths)}. "
            f"Subjects: {json.dumps(student.profile.subjects)}. Goal: {student.profile.goals}. "
            f"Student's own story (must be central and expanded, do not invent awards): {story or student.story}. "
            "Return only the essay text. Truthful, specific, warm, no clichés, no title."
        )
        better = llm.chat(
            [
                {"role": "system", "content": "You are a careful scholarship essay coach. Never fabricate experiences or awards. Keep the student's voice."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.6,
            max_tokens=800,
        )
        if better and len(re.findall(r"\w+", better)) >= 120:
            draft = better.strip()
            llm_used = True

    feedback = _heuristic_essay_feedback(draft, opp, student)
    essay_id = _uid("essay")
    result = EssayResult(
        id=essay_id,
        opportunity_id=opp.id,
        opportunity_title=opp.title,
        draft=draft,
        outline=outline,
        feedback=feedback,
        llm_used=llm_used,
    )
    db.execute(
        "INSERT INTO essays(id, student_id, opportunity_id, story, result, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (essay_id, student_id, opp.id, story or student.story, db.jdump(result.model_dump(mode="json")), db.now_iso()),
    )
    # Auto-track in applications if not already there
    existing = db.query_one(
        "SELECT id FROM applications WHERE student_id = ? AND opportunity_id = ?", (student_id, opp.id)
    )
    if not existing:
        create_application(student_id, ApplicationCreate(opportunity_id=opp.id, status="drafting", next_step="Review essay draft and request a teacher's feedback"))
    return result


# ---------------------------------------------------------------------------
# Mock interview
# ---------------------------------------------------------------------------

INTERVIEW_BANKS: dict[str, list[tuple[str, str]]] = {
    "general": [
        ("Tell me about yourself and what drives you.", "Checks whether you can tell a focused story with a clear thread."),
        ("Why are you applying for this opportunity specifically?", "Tests genuine motivation and fit — use the organisation's name."),
        ("Describe a challenge you faced and how you handled it.", "Use a STAR answer with a concrete result."),
        ("Give an example of a time you worked in a team or led others.", "Shows collaboration and ownership."),
        ("Where do you see yourself in five years, and how does this opportunity help?", "Tests direction and alignment with your goals."),
    ],
    "scholarship": [
        ("Why should you receive this scholarship? Walk us through the evidence.", "Focus on accomplishments and future contribution, not need alone."),
        ("Tell us about a time you failed or struggled academically — what changed?", "Tests resilience and self-awareness."),
        ("Which subject do you love most, and how have you gone beyond the syllabus in it?", "Shows intellectual curiosity."),
        ("How do you plan to give back to your school or community this year?", "Leadership impact matters as much as grades."),
        ("What will you do if you receive this scholarship that you could not do otherwise?", "Shows clarity of the opportunity's value to you."),
    ],
    "internship": [
        ("Why this industry, and why now?", "Tests industry knowledge and motivation."),
        ("Describe a project you built or contributed to that is relevant here.", "Look for specifics, your role and the result."),
        ("Tell us about a time you had to learn something difficult very quickly.", "Tests learning agility."),
        ("Describe a disagreement on a team and how you resolved it.", "Tests maturity and communication."),
        ("If you joined us for 8 weeks, what would you want to contribute?", "Tests initiative and realistic expectations."),
    ],
    "admission": [
        ("Why this major, and what sparked your interest in it?", "Shows depth of interest."),
        ("Tell us about a project or idea you are proud of.", "Tests initiative and follow-through."),
        ("What community contribution matters most to you and why?", "Tests values and leadership."),
        ("Which teacher has shaped you most, and what did you learn?", "Shows self-reflection."),
        ("Why this university/programme rather than another?", "Shows research into the institution."),
    ],
}


def _kind_for_opportunity(opp: Opportunity | None) -> str:
    if not opp:
        return "general"
    if opp.type == "scholarship":
        return "scholarship"
    if opp.type == "internship":
        return "internship"
    if opp.type in ("admission",):
        return "admission"
    return "general"


def start_interview(student_id: str, opportunity_id: str | None = None) -> tuple[str, list[InterviewQuestion]]:
    if not get_student(student_id):
        raise ValueError("student_not_found")
    opp = get_opportunity(opportunity_id) if opportunity_id else None
    kind = _kind_for_opportunity(opp)
    qs = INTERVIEW_BANKS[kind]
    questions: list[InterviewQuestion] = []
    for idx, (q, why) in enumerate(qs):
        text = q
        if opp and idx == 1:
            text = f"Why are you applying for {opp.title} at {opp.org} specifically?"
        questions.append(InterviewQuestion(id=f"q{idx + 1}", question=text, why=why))
    session_id = _uid("int")
    db.execute(
        "INSERT INTO interview_sessions(id, student_id, opportunity_id, questions, evaluation, created_at) VALUES (?, ?, ?, ?, NULL, ?)",
        (session_id, student_id, opportunity_id, db.jdump([q.model_dump(mode="json") for q in questions]), db.now_iso()),
    )
    return session_id, questions


def _score_answer(answer: str, question: str | None = None, opp: Opportunity | None = None) -> tuple[int, list[str], list[str]]:
    text = (answer or "").strip()
    wc = len(re.findall(r"\w+", text))
    if wc == 0:
        return 0, [], ["No answer given — even a short honest answer is better than a blank"]
    low = text.lower()
    structured = any(k in low for k in ("first", "then", "after", "finally", "because", "so that", "as a result", "learned", "realised", "realized"))
    has_result = bool(re.search(r"\d", text)) or any(k in low for k in ("result", "achieved", "improved", "reduced", "increased", "won", "launched", "built", "completed"))
    ownership = bool(re.search(r"\bi\b", low))
    mentions_context = bool(opp and any(w.lower() in low for w in re.findall(r"[A-Za-z]{4,}", opp.org + " " + opp.title)))
    specific = bool(re.search(r"\d", text))

    score = 1
    if wc >= 12:
        score += 2
    if wc >= 30:
        score += 2
    if wc >= 70:
        score += 1
    if structured:
        score += 1
    if has_result:
        score += 1
    if ownership:
        score += 1
    if mentions_context or (opp is None and specific):
        score += 1
    score = min(10, score)

    strengths: list[str] = []
    improvements: list[str] = []
    if wc >= 30:
        strengths.append("Gave a complete answer with enough detail")
    if structured:
        strengths.append("Used a clear structure (situation → action → result)")
    if has_result:
        strengths.append("Backed the answer with a concrete result")
    if mentions_context:
        strengths.append("Connected the answer to the specific opportunity")
    if wc < 30:
        improvements.append("Expand to 60–120 words with one concrete example")
    if not structured:
        improvements.append("Use STAR: Situation, Task, Action, Result — say 'as a result' out loud")
    if not has_result:
        improvements.append("End with a measurable outcome (rank, %, people helped, time saved)")
    if not mentions_context and opp:
        improvements.append(f"Weave in why this matters at {opp.org}")
    if len(strengths) == 0:
        strengths.append("You answered — now sharpen it with a real example")
    return score, strengths[:3], improvements[:3]


def evaluate_interview(
    student_id: str,
    answers: list[str],
    opportunity_id: str | None = None,
    session_id: str | None = None,
) -> InterviewEvaluation:
    if not get_student(student_id):
        raise ValueError("student_not_found")
    opp = get_opportunity(opportunity_id) if opportunity_id else None

    questions: list[InterviewQuestion] = []
    if session_id:
        row = db.query_one("SELECT * FROM interview_sessions WHERE id = ? AND student_id = ?", (session_id, student_id))
        if row:
            questions = [InterviewQuestion(**q) for q in db.jload(row["questions"], [])]
            if not opp and row["opportunity_id"]:
                opp = get_opportunity(row["opportunity_id"])
    if not questions:
        session_id, questions = start_interview(student_id, opportunity_id)

    results: list[InterviewAnswerResult] = []
    for idx, q in enumerate(questions):
        ans = answers[idx] if idx < len(answers) else ""
        score, strengths, improvements = _score_answer(ans, q.question, opp)
        results.append(
            InterviewAnswerResult(
                question_id=q.id,
                score=score,
                strengths=strengths,
                improvements=improvements,
            )
        )
    total = sum(r.score for r in results)
    max_score = 10 * len(results)
    pct = round(100 * total / max_score) if max_score else 0
    if pct >= 80:
        band = "Strong"
        summary = "Strong answers — keep the specifics and practice aloud so the delivery matches the content."
    elif pct >= 60:
        band = "Promising"
        summary = "Good foundation. Add concrete results and tighten each answer to 60–90 seconds."
    elif pct >= 40:
        band = "Developing"
        summary = "The ideas are there, but answers need structure. Use STAR and end with a measurable result."
    else:
        band = "Needs practice"
        summary = "Start with one real example per question, then record yourself and repeat."

    evaluation = InterviewEvaluation(
        total_score=total,
        max_score=max_score,
        band=band,
        summary=summary,
        per_question=results,
    )
    db.execute(
        "UPDATE interview_sessions SET evaluation = ? WHERE id = ?",
        (db.jdump(evaluation.model_dump(mode="json")), session_id),
    )
    # Advance tracker if the opportunity is already tracked
    if opp:
        app_row = db.query_one(
            "SELECT id, status FROM applications WHERE student_id = ? AND opportunity_id = ?", (student_id, opp.id)
        )
        if app_row and app_row["status"] in ("exploring", "preparing", "drafting"):
            update_application(app_row["id"], ApplicationUpdate(status="interview", next_step="Review interview feedback and keep practising"))
    return evaluation


# ---------------------------------------------------------------------------
# Applications + reminders
# ---------------------------------------------------------------------------

def _application_from_row(row) -> Application:
    opp = get_opportunity(row["opportunity_id"])
    return Application(
        id=row["id"],
        student_id=row["student_id"],
        opportunity_id=row["opportunity_id"],
        opportunity_title=opp.title if opp else row["opportunity_id"],
        status=row["status"],
        next_step=row["next_step"] or "",
        notes=row["notes"] or "",
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def create_application(student_id: str, payload: ApplicationCreate) -> Application:
    if not get_student(student_id):
        raise ValueError("student_not_found")
    if not get_opportunity(payload.opportunity_id):
        raise ValueError("opportunity_not_found")
    existing = db.query_one(
        "SELECT id FROM applications WHERE student_id = ? AND opportunity_id = ?", (student_id, payload.opportunity_id)
    )
    if existing:
        # Re-adding an already tracked opportunity must not duplicate the row
        # or silently reset an advanced status / next step back to defaults.
        updates: dict = {}
        if payload.status and payload.status != "exploring":
            updates["status"] = payload.status
        if payload.next_step:
            updates["next_step"] = payload.next_step
        if updates:
            return update_application(existing["id"], ApplicationUpdate(**updates))  # type: ignore[return-value]
        row = db.query_one("SELECT * FROM applications WHERE id = ?", (existing["id"],))
        return _application_from_row(row)  # type: ignore[arg-type]
    app_id = _uid("app")
    ts = db.now_iso()
    db.execute(
        "INSERT INTO applications(id, student_id, opportunity_id, status, next_step, notes, created_at, updated_at) VALUES (?, ?, ?, ?, ?, '', ?, ?)",
        (app_id, student_id, payload.opportunity_id, payload.status, payload.next_step, ts, ts),
    )
    return _application_from_row(db.query_one("SELECT * FROM applications WHERE id = ?", (app_id,)))  # type: ignore[arg-type]


def update_application(app_id: str, payload: ApplicationUpdate) -> Application | None:
    row = db.query_one("SELECT * FROM applications WHERE id = ?", (app_id,))
    if not row:
        return None
    status = payload.status or row["status"]
    next_step = payload.next_step if payload.next_step is not None else row["next_step"]
    notes = payload.notes if payload.notes is not None else row["notes"]
    db.execute(
        "UPDATE applications SET status = ?, next_step = ?, notes = ?, updated_at = ? WHERE id = ?",
        (status, next_step, notes, db.now_iso(), app_id),
    )
    return _application_from_row(db.query_one("SELECT * FROM applications WHERE id = ?", (app_id,)))  # type: ignore[arg-type]


def list_applications(student_id: str) -> list[Application]:
    rows = db.query_all("SELECT * FROM applications WHERE student_id = ? ORDER BY updated_at DESC", (student_id,))
    return [_application_from_row(r) for r in rows]


def list_reminders(student_id: str, include_done: bool = False) -> list[Reminder]:
    sql = "SELECT * FROM reminders WHERE student_id = ?"
    if not include_done:
        sql += " AND done = 0"
    sql += " ORDER BY due_date, created_at"
    rows = db.query_all(sql, (student_id,))
    return [
        Reminder(
            id=r["id"],
            student_id=r["student_id"],
            application_id=r["application_id"],
            due_date=r["due_date"],
            message=r["message"],
            done=bool(r["done"]),
        )
        for r in rows
    ]


def mark_reminder_done(reminder_id: str, student_id: str) -> bool:
    row = db.query_one("SELECT id FROM reminders WHERE id = ? AND student_id = ?", (reminder_id, student_id))
    if not row:
        return False
    db.execute("UPDATE reminders SET done = 1 WHERE id = ?", (reminder_id,))
    return True


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def dashboard(student_id: str) -> dict:
    student = get_student(student_id)
    if not student:
        raise ValueError("student_not_found")
    all_matches = get_matches(student_id)
    eligible = [m for m in all_matches if m.eligibility == "eligible"]
    roadmap = get_roadmap(student_id)
    apps = list_applications(student_id)
    reminders = list_reminders(student_id)
    essays = db.query_all("SELECT result FROM essays WHERE student_id = ? ORDER BY created_at DESC LIMIT 1", (student_id,))
    latest_essay = db.jload(essays[0]["result"]) if essays else None
    next_deadline = min(eligible, key=lambda m: m.days_left) if eligible else None
    tasks_total = len(roadmap.tasks) if roadmap else 0
    tasks_done = len([t for t in roadmap.tasks if t.done]) if roadmap else 0
    return {
        "student": student.model_dump(mode="json"),
        "stats": {
            "eligible_count": len(eligible),
            "applications_count": len(apps),
            "tasks_total": tasks_total,
            "tasks_done": tasks_done,
            "next_deadline_days": next_deadline.days_left if next_deadline else None,
            "next_deadline_title": next_deadline.title if next_deadline else None,
            "llm_enabled": llm.available(),
        },
        "matches": [m.model_dump(mode="json") for m in eligible[:8]],
        "roadmap": roadmap.model_dump(mode="json") if roadmap else None,
        "applications": [a.model_dump(mode="json") for a in apps],
        "reminders": [r.model_dump(mode="json") for r in reminders[:12]],
        "latest_essay": latest_essay,
        "note": "Opportunity index is seed data for the demo — confirm dates and rules on each official source before applying.",
    }
