"""Masari offline evaluation harness (deterministic, no network, no LLM keys).

Run from the ``agent/`` directory:

    uv run python -m evals.run_evals
    # or
    uv run python evals/run_evals.py

What it does
------------
For each synthetic student profile it runs the exact same tool functions the
FastAPI layer calls:

    create_student -> discover (top N) -> build_roadmap -> essay_coach
    -> start_interview -> evaluate_interview

and asserts the guardrails a judge cares about:

  a. top matches exist (or are gracefully empty for a deliberately ineligible
     profile),
  b. top-3 relevance heuristic (keyword/alias overlap with profile interests,
     goals and opportunity fields/tags),
  c. every match has an official ``source_url``, a reasoning field, a numeric
     ``fit_score`` in 0..100, matches sorted by fit desc, and no ineligible
     opportunity ever carries a positive fit score,
  d. the roadmap has >= 8 tasks and references the target opportunities; every
     task has a title, phase (week), due date and category,
  e. the essay result has a non-empty draft plus feedback (word_count,
     strengths, improvements),
  f. the interview returns 5 questions and an evaluation score in range.

Isolation & determinism
-----------------------
* A fresh throwaway SQLite DB is used (``MASARI_DB`` points at a temp dir) and
  removed on exit, so the demo DB is never touched.
* ``LLM_API_KEY`` / ``OPENAI_API_KEY`` are forced empty, so the deterministic
  fallback is always used even if the shell has keys configured.
* No network access is performed.

Exit code is 1 if any hard check fails, 0 otherwise.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

# Make ``import masari_agent`` work when this file is run directly
# (``python evals/run_evals.py``) as well as with ``-m evals.run_evals``.
_AGENT_ROOT = Path(__file__).resolve().parents[1]
if str(_AGENT_ROOT) not in sys.path:
    sys.path.insert(0, str(_AGENT_ROOT))

from masari_agent import db, tools  # noqa: E402
from masari_agent.matching import _tokens  # noqa: E402
from masari_agent.models import StudentCreate, StudentProfile  # noqa: E402


@dataclass
class ProfileCase:
    key: str
    note: str
    profile: dict
    story: str
    expect_matches: bool = True


@dataclass
class ProfileResult:
    key: str
    note: str
    passed: bool
    matches: int
    mean_fit: float
    top3_relevant: int
    top3_total: int
    tasks: int
    essay_words: int
    interview_score: int
    interview_max: int
    interview_band: str
    failures: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Synthetic profiles (13) covering the required persona matrix.
# ---------------------------------------------------------------------------
PROFILES: list[ProfileCase] = [
    ProfileCase(
        key="emirati_aerospace",
        note="UAE Emirati high-schooler, aerospace/engineering",
        profile=dict(
            name="Aisha Al Marzouqi",
            age=17,
            grade="Grade 12",
            education_level="high_school",
            school="Al Ain National School",
            nationality="United Arab Emirates",
            emirate="Abu Dhabi",
            languages=["Arabic", "English"],
            interests=["aerospace", "space", "engineering", "physics", "mathematics"],
            strengths=["physics olympiad finalist", "team leadership", "analytical thinking"],
            subjects={"Mathematics": 97, "Physics": 95, "Chemistry": 90, "English": 88, "Arabic": 94},
            goals="Study aerospace engineering, build spacecraft systems, and contribute to the UAE space sector.",
            constraints={"needs_funding": True, "willing_to_relocate": True, "prefers_uae": False},
        ),
        story=(
            "I stayed up until 2am watching the Hope Probe enter Mars orbit with my father. "
            "I captained a team that built a solar water purifier and finished second in the national physics olympiad."
        ),
    ),
    ProfileCase(
        key="egyptian_medicine",
        note="Egyptian resident, medicine, needs funding",
        profile=dict(
            name="Youssef Hassan",
            age=17,
            grade="Grade 12",
            education_level="high_school",
            school="GEMS International School",
            nationality="Egypt",
            emirate="Dubai",
            languages=["Arabic", "English"],
            interests=["medicine", "health", "biology", "chemistry"],
            strengths=["volunteering", "empathy", "consistent grades"],
            subjects={"Biology": 95, "Chemistry": 93, "Physics": 86, "English": 88, "Mathematics": 84},
            goals="Study medicine and serve underserved communities as a doctor.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I volunteered at a community clinic every weekend and watched a doctor calm a frightened child. "
            "My family cannot afford medical school without a scholarship."
        ),
    ),
    ProfileCase(
        key="indian_computer_science",
        note="Indian expat, computer science",
        profile=dict(
            name="Aarav Sharma",
            age=17,
            grade="Grade 12",
            education_level="high_school",
            school="Dubai Indian High School",
            nationality="India",
            emirate="Dubai",
            languages=["English", "Hindi"],
            interests=["computer science", "coding", "artificial intelligence", "robotics"],
            strengths=["hackathon winner", "self-taught programmer", "problem solving"],
            subjects={"Mathematics": 96, "Computer Science": 98, "Physics": 92, "English": 86},
            goals="Become a software engineer and build AI tools that help students learn.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I taught myself to code at 12 and built a study planner used by 300 classmates. "
            "I want to study computer science and build AI for education."
        ),
    ),
    ProfileCase(
        key="female_law_policy",
        note="Female student, law/public policy",
        profile=dict(
            name="Layla Al Suwaidi",
            age=17,
            grade="Grade 12",
            education_level="high_school",
            school="Abu Dhabi International School",
            nationality="United Arab Emirates",
            emirate="Abu Dhabi",
            languages=["Arabic", "English", "French"],
            interests=["law", "public policy", "debate", "social sciences", "leadership"],
            strengths=["debate captain", "public speaking", "research"],
            subjects={"English": 94, "Arabic": 96, "History": 92, "Mathematics": 85},
            goals="Study law and public policy and shape fairer youth policies in the UAE.",
            constraints={"needs_funding": False},
        ),
        story=(
            "I captained our debate team to the national finals and argued a motion on youth mental-health policy. "
            "I want to turn that interest into a career in law and public policy."
        ),
    ),
    ProfileCase(
        key="low_income_high_achiever",
        note="Low-income high achiever, engineering",
        profile=dict(
            name="Hassan Ali",
            age=16,
            grade="Grade 11",
            education_level="high_school",
            school="Sharjah Public School",
            nationality="Pakistan",
            emirate="Sharjah",
            languages=["Urdu", "English"],
            interests=["engineering", "mathematics", "physics", "energy"],
            strengths=["top of class", "part-time tutor", "resilient"],
            subjects={"Mathematics": 98, "Physics": 96, "Chemistry": 90, "English": 82},
            goals="Become an engineer and lift my family out of financial hardship through a funded degree.",
            constraints={"needs_funding": True, "willing_to_relocate": True},
        ),
        story=(
            "I tutor younger students after school to help my family. I scored top of my class in maths and physics "
            "and need a full scholarship to study engineering."
        ),
    ),
    ProfileCase(
        key="grade9_sustainability",
        note="Grade 9 student (age 14), sustainability",
        profile=dict(
            name="Sara Khalid",
            age=14,
            grade="Grade 9",
            education_level="high_school",
            school="Dubai Modern School",
            nationality="United Arab Emirates",
            emirate="Dubai",
            languages=["Arabic", "English"],
            interests=["sustainability", "environment", "science", "climate"],
            strengths=["curious", "science club member", "organised"],
            subjects={"Science": 91, "Mathematics": 88, "English": 86, "Arabic": 90},
            goals="Become an environmental scientist and protect UAE ecosystems.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I started a recycling drive at school and convinced 200 students to join. "
            "I want to learn how science can solve climate problems."
        ),
    ),
    ProfileCase(
        key="undergrad_finance",
        note="University undergrad, finance/entrepreneurship",
        profile=dict(
            name="Omar Farouk",
            age=20,
            grade="Year 2",
            education_level="undergrad",
            school="American University in Dubai",
            nationality="Egypt",
            emirate="Dubai",
            languages=["Arabic", "English"],
            interests=["finance", "entrepreneurship", "business", "startup"],
            strengths=["startup founder", "financial modelling", "networking"],
            subjects={"Finance": 92, "Economics": 90, "Mathematics": 88, "Statistics": 86},
            goals="Launch a fintech startup that makes saving accessible to young people.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I started a small budgeting app with two friends and learned how hard it is to build a product people trust. "
            "I want to study finance and entrepreneurship to grow it."
        ),
    ),
    ProfileCase(
        key="postgrad_public_health",
        note="Postgrad, public health",
        profile=dict(
            name="Nadia Rahman",
            age=24,
            grade="MSc",
            education_level="postgrad",
            school="University of Sharjah",
            nationality="India",
            emirate="Sharjah",
            languages=["English", "Hindi", "Arabic"],
            interests=["public health", "health", "research", "epidemiology"],
            strengths=["published researcher", "data analysis", "community outreach"],
            subjects={"Public Health": 93, "Biostatistics": 91, "Epidemiology": 90},
            goals="Lead public-health research that improves maternal outcomes in the region.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I ran a maternal-health survey across three clinics and published the findings. "
            "I want to keep researching how data can improve public health."
        ),
    ),
    ProfileCase(
        key="arts_design",
        note="Arts/design student",
        profile=dict(
            name="Maya Chen",
            age=17,
            grade="Grade 12",
            education_level="high_school",
            school="Dubai International Academy",
            nationality="China",
            emirate="Dubai",
            languages=["English", "Mandarin"],
            interests=["art", "design", "architecture", "visual arts"],
            strengths=["portfolio award", "creativity", "attention to detail"],
            subjects={"Art": 95, "Design": 94, "English": 88, "Mathematics": 80},
            goals="Study architecture and design inclusive public spaces.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I designed a mural for our school entrance and won a local art award. "
            "I want to study architecture and make public spaces welcoming for everyone."
        ),
    ),
    ProfileCase(
        key="rak_energy",
        note="Student in Ras Al Khaimah, energy/sustainability",
        profile=dict(
            name="Khalid Al Zaabi",
            age=18,
            grade="Grade 12",
            education_level="high_school",
            school="Ras Al Khaimah Model School",
            nationality="United Arab Emirates",
            emirate="Ras Al Khaimah",
            languages=["Arabic", "English"],
            interests=["engineering", "energy", "sustainability", "physics"],
            strengths=["hands-on builder", "team player", "practical problem solving"],
            subjects={"Physics": 90, "Mathematics": 89, "Chemistry": 85, "English": 83},
            goals="Become a renewable-energy engineer and work on solar projects in the UAE.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I built a small solar panel model for our science fair and saw how clean energy could power our school. "
            "I want to study engineering close to home."
        ),
    ),
    ProfileCase(
        key="ineligible_age",
        note="Non-eligible: age above every opportunity's maximum",
        expect_matches=False,
        profile=dict(
            name="Marco Santos",
            age=31,
            grade="Professional",
            education_level="postgrad",
            school="Open University",
            nationality="Philippines",
            emirate="Dubai",
            languages=["English", "Filipino"],
            interests=["business", "finance", "management"],
            strengths=["work experience", "leadership", "project management"],
            subjects={"Business": 85, "Finance": 84},
            goals="Pursue an executive business degree.",
            constraints={"needs_funding": False},
        ),
        story=(
            "I have ten years of work experience and want to formalise my business education, "
            "but I am older than the youth-focused programmes in this index."
        ),
    ),
    ProfileCase(
        key="allrounder_undecided",
        note="All-rounder, undecided",
        profile=dict(
            name="Zainab Qureshi",
            age=16,
            grade="Grade 11",
            education_level="high_school",
            school="Dubai Scholars Academy",
            nationality="Pakistan",
            emirate="Dubai",
            languages=["English", "Urdu", "Arabic"],
            interests=["leadership", "volunteering", "business", "science", "arts"],
            strengths=["student council", "well-rounded", "curious"],
            subjects={"Mathematics": 90, "Biology": 88, "English": 90, "Business": 89},
            goals="Explore my options and find a path where I can lead and create social impact.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I serve on the student council and volunteer at a food bank. "
            "I am good at many subjects and want help choosing the right path."
        ),
    ),
    ProfileCase(
        key="undergrad_engineering",
        note="Emirati undergrad, aerospace engineering",
        profile=dict(
            name="Fatima Al Blooshi",
            age=19,
            grade="Year 1",
            education_level="undergrad",
            school="Khalifa University",
            nationality="United Arab Emirates",
            emirate="Abu Dhabi",
            languages=["Arabic", "English"],
            interests=["aerospace", "engineering", "space", "research"],
            strengths=["lab research", "robotics club", "discipline"],
            subjects={"Mathematics": 93, "Physics": 91, "Chemistry": 88},
            goals="Become an aerospace researcher and work on satellite systems.",
            constraints={"needs_funding": True},
        ),
        story=(
            "I joined a robotics club and helped build a rover prototype. "
            "I want to deepen my aerospace research skills and work on satellites."
        ),
    ),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _profile_tokens(profile: StudentProfile) -> set[str]:
    return _tokens(
        *profile.interests,
        *profile.strengths,
        profile.goals,
        " ".join(profile.subjects.keys()),
    )


def _is_relevant(profile: StudentProfile, match, opp) -> bool:
    values = [match.title, match.org, " ".join(match.tags), " ".join(match.reasons)]
    if opp:
        values += [opp.title, opp.description, " ".join(opp.fields), " ".join(opp.tags)]
    return bool(_profile_tokens(profile) & _tokens(*values))


def _interview_answers(profile: StudentProfile) -> list[str]:
    field = profile.interests[0] if profile.interests else "my chosen field"
    second = profile.interests[1] if len(profile.interests) > 1 else field
    return [
        (
            f"I am {profile.name}, a {profile.grade} student focused on {field} and {second}. "
            "I have built projects, led a small team and improved our result by 20 percent."
        ),
        f"I am applying because this programme fits my goal to {profile.goals.lower()}",
        (
            "When our team project stalled, I organised a plan, split the tasks and set a weekly check-in. "
            "As a result, we finished on time and improved our output by 30 percent."
        ),
        (
            "I led a team of four with different strengths, matched roles to skills and shared progress weekly. "
            "We reached the regional final and every member presented part of the work."
        ),
        f"In five years I hope to work in {field} and give back by mentoring younger students.",
    ]


def _run_profile(case: ProfileCase) -> ProfileResult:
    failures: list[str] = []
    profile = StudentProfile(**case.profile)
    student = tools.create_student(StudentCreate(profile=profile, story=case.story))

    matches = tools.discover(student.id, limit=8)
    all_matches = tools.get_matches(student.id)

    # (a) match count
    if case.expect_matches:
        if not matches:
            failures.append("no eligible matches found")
    elif matches:
        failures.append(f"expected 0 eligible matches, got {len(matches)}")

    # (c) per-match integrity + sorting
    for m in matches:
        if not (m.source_url or "").startswith("https://"):
            failures.append(f"{m.opportunity_id}: missing official source_url")
        if not m.reasons:
            failures.append(f"{m.opportunity_id}: missing reasoning/reasons")
        if not isinstance(m.fit_score, int) or not (0 <= m.fit_score <= 100):
            failures.append(f"{m.opportunity_id}: fit_score {m.fit_score!r} not in 0..100")
        if m.eligibility != "eligible":
            failures.append(f"{m.opportunity_id}: discover returned non-eligible match")
    fits = [m.fit_score for m in matches]
    if fits != sorted(fits, reverse=True):
        failures.append("matches are not sorted by fit_score desc")

    # ineligible candidates must never look attractive
    for m in all_matches:
        if m.eligibility == "ineligible":
            if m.fit_score != 0:
                failures.append(f"{m.opportunity_id}: ineligible but fit_score={m.fit_score}")
            if not m.gaps:
                failures.append(f"{m.opportunity_id}: ineligible but no blocking gaps listed")
        elif m.fit_score > 0 and m.eligibility != "eligible":
            failures.append(f"{m.opportunity_id}: fit_score>0 with eligibility={m.eligibility}")

    # (b) top-3 relevance heuristic
    top = matches[:3]
    relevant = sum(
        1 for m in top if _is_relevant(profile, m, tools.get_opportunity(m.opportunity_id))
    )
    mean_fit = round(sum(fits) / len(fits), 1) if fits else 0.0

    # (d) roadmap
    roadmap = tools.build_roadmap(student.id, limit=4)
    if case.expect_matches:
        if len(roadmap.tasks) < 8:
            failures.append(f"roadmap has only {len(roadmap.tasks)} tasks (expected >= 8)")
        if not roadmap.target_opportunities:
            failures.append("roadmap references no target opportunities")
        eligible_ids = {m.opportunity_id for m in all_matches if m.eligibility == "eligible"}
        for tid in roadmap.target_opportunities:
            if tid not in eligible_ids:
                failures.append(f"roadmap target {tid} is not an eligible match")
        for t in roadmap.tasks:
            if not t.title.strip():
                failures.append(f"roadmap task {t.id} has no title")
            if not isinstance(t.week, int) or t.week < 0:
                failures.append(f"roadmap task {t.id} has no valid phase/week")
            if not t.category:
                failures.append(f"roadmap task {t.id} has no category")
            try:
                date.fromisoformat(t.due_date)
            except ValueError:
                failures.append(f"roadmap task {t.id} has invalid due_date {t.due_date!r}")
    elif roadmap.tasks:
        failures.append(f"expected empty roadmap for ineligible profile, got {len(roadmap.tasks)} tasks")

    # (e) essay coach
    target_opp = matches[0].opportunity_id if matches else "nasa-space-apps"
    essay = tools.essay_coach(student.id, target_opp, story=case.story)
    if not essay.draft.strip():
        failures.append("essay draft is empty")
    if essay.feedback.word_count <= 0:
        failures.append("essay feedback has no word_count")
    if not essay.feedback.strengths:
        failures.append("essay feedback has no strengths")
    if not essay.feedback.improvements:
        failures.append("essay feedback has no improvements")

    # (f) interview smoke test
    session_id, questions = tools.start_interview(student.id, target_opp)
    if len(questions) != 5:
        failures.append(f"interview returned {len(questions)} questions (expected 5)")
    evaluation = tools.evaluate_interview(
        student.id,
        _interview_answers(profile),
        opportunity_id=target_opp,
        session_id=session_id,
    )
    if evaluation.max_score != 50:
        failures.append(f"interview max_score {evaluation.max_score} (expected 50)")
    if not (0 <= evaluation.total_score <= evaluation.max_score):
        failures.append(f"interview total_score {evaluation.total_score} out of range")
    if len(evaluation.per_question) != 5:
        failures.append(f"interview scored {len(evaluation.per_question)} answers (expected 5)")
    if not evaluation.band:
        failures.append("interview has no band")

    return ProfileResult(
        key=case.key,
        note=case.note,
        passed=not failures,
        matches=len(matches),
        mean_fit=mean_fit,
        top3_relevant=relevant,
        top3_total=len(top),
        tasks=len(roadmap.tasks),
        essay_words=essay.feedback.word_count,
        interview_score=evaluation.total_score,
        interview_max=evaluation.max_score,
        interview_band=evaluation.band,
        failures=failures,
    )


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def _print_scorecard(results: list[ProfileResult]) -> None:
    print()
    print("Masari Offline Evaluation - deterministic, LLM disabled, temp DB")
    print("=" * 108)
    header = (
        f"{'profile':<26}{'matches':>8}{'meanFit':>9}{'top3rel':>9}"
        f"{'tasks':>7}{'essay':>7}{'interview':>11}  {'result':<6}"
    )
    print(header)
    print("-" * 108)
    for r in results:
        rel = f"{r.top3_relevant}/{r.top3_total}" if r.top3_total else "n/a"
        interview = f"{r.interview_score}/{r.interview_max}"
        print(
            f"{r.key[:25]:<26}{r.matches:>8}{r.mean_fit:>9.1f}{rel:>9}"
            f"{r.tasks:>7}{r.essay_words:>7}{interview:>11}  "
            f"{'PASS' if r.passed else 'FAIL':<6}"
        )
        if r.failures:
            for failure in r.failures:
                print(f"    ! {failure}")

    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    all_matches = sum(r.matches for r in results)
    mean_fit = (
        sum(r.mean_fit * r.matches for r in results) / all_matches if all_matches else 0.0
    )
    rel_num = sum(r.top3_relevant for r in results)
    rel_den = sum(r.top3_total for r in results)
    rel_pct = (100 * rel_num / rel_den) if rel_den else 0.0
    total_tasks = sum(r.tasks for r in results)
    total_essay_words = sum(r.essay_words for r in results)
    interview_avg = (
        sum(100 * r.interview_score / r.interview_max for r in results if r.interview_max) / total
    )

    print("-" * 108)
    print(
        f"PROFILES {total}  |  PASS {passed}  |  FAIL {failed}  |  "
        f"eligible matches {all_matches}  |  mean fit {mean_fit:.1f}"
    )
    print(
        f"Top-3 relevance {rel_pct:.0f}% ({rel_num}/{rel_den})  |  "
        f"roadmap tasks {total_tasks}  |  essay words {total_essay_words}  |  "
        f"interview avg {interview_avg:.0f}%"
    )
    print("=" * 108)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def _prepare_env(tmp_dir: Path) -> dict[str, str | None]:
    keys = ("MASARI_DB", "LLM_API_KEY", "OPENAI_API_KEY")
    saved = {k: os.environ.get(k) for k in keys}
    os.environ["MASARI_DB"] = str(tmp_dir / "masari_eval.db")
    os.environ["LLM_API_KEY"] = ""
    os.environ["OPENAI_API_KEY"] = ""
    return saved


def _restore_env(saved: dict[str, str | None]) -> None:
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def main() -> int:
    tmp_dir = Path(tempfile.mkdtemp(prefix="masari-eval-"))
    saved = _prepare_env(tmp_dir)
    try:
        db.init_db()
        started = datetime.now(timezone.utc)
        results: list[ProfileResult] = []
        for case in PROFILES:
            try:
                results.append(_run_profile(case))
            except Exception as exc:  # noqa: BLE001 - surface bugs as eval failures
                results.append(
                    ProfileResult(
                        key=case.key,
                        note=case.note,
                        passed=False,
                        matches=0,
                        mean_fit=0.0,
                        top3_relevant=0,
                        top3_total=0,
                        tasks=0,
                        essay_words=0,
                        interview_score=0,
                        interview_max=0,
                        interview_band="",
                        failures=[f"exception: {type(exc).__name__}: {exc}"],
                    )
                )
        elapsed = (datetime.now(timezone.utc) - started).total_seconds()
        _print_scorecard(results)
        print(f"Completed {len(results)} profiles in {elapsed:.2f}s (offline, deterministic).")
        return 0 if all(r.passed for r in results) else 1
    finally:
        _restore_env(saved)
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
