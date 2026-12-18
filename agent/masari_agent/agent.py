"""Masari's agent loop: intent -> plan -> tool calls -> grounded reply."""
from __future__ import annotations

import re

from . import db, tools
from .models import AgentReply, ApplicationCreate, ToolCall


def _contains(text: str, *words: str) -> bool:
    low = text.lower()
    return any(w in low for w in words)


def _fmt_match(m) -> str:
    return f"**{m.title}** — {m.org} · fit {m.fit_score}% · {m.days_left} days left"


def handle(student_id: str, message: str) -> AgentReply:
    student = tools.get_student(student_id)
    if not student:
        return AgentReply(reply="I couldn't find that student profile. Create one first.", data={})
    msg = (message or "").strip()
    low = msg.lower()
    trace: list[ToolCall] = []
    data: dict = {}
    reply = ""

    if not msg:
        reply = "Tell me what you want to do — I can discover opportunities, build a roadmap, coach an essay, or run a mock interview."
        return _save(student_id, message, reply, trace, data)

    # --- Greeting / help ---
    if _contains(low, "hello", "hi ", "hey", "marhaba", "salam", "help", "what can you do") and len(msg) < 60:
        reply = (
            f"Marhaba {student.profile.name.split()[0]}! I'm Masari, your opportunity agent. I can:\n"
            "• **Discover** verified scholarships, internships and competitions that fit you\n"
            "• **Build** a week-by-week roadmap with deadlines\n"
            "• **Coach** your personal statement and run **mock interviews**\n"
            "• **Track** every application. Try: 'Find opportunities for me' or 'Build my roadmap'."
        )
        return _save(student_id, message, reply, trace, data)

    # --- Interview intent (check before generic "apply") ---
    if _contains(low, "interview", "mock", "practice"):
        opp = tools.find_opportunity_by_text(msg)
        session_id, questions = tools.start_interview(student_id, opp.id if opp else None)
        trace.append(ToolCall(tool="start_interview", args={"opportunity_id": opp.id if opp else None}, summary=f"Generated {len(questions)} questions"))
        data = {"session_id": session_id, "questions": [q.model_dump(mode="json") for q in questions], "opportunity_id": opp.id if opp else None}
        target = f" for **{opp.org} — {opp.title}**" if opp else " (general practice set)"
        reply = f"Here is your {len(questions)}-question mock interview{target}. Answer them in the Mock Interview tab (or reply with all 5 answers) and I'll score them with specific feedback.\n\n" + "\n".join(
            f"{i + 1}. {q.question}" for i, q in enumerate(questions)
        )
        return _save(student_id, message, reply, trace, data)

    # --- Essay intent ---
    if _contains(low, "essay", "personal statement", "statement of purpose", "write", "draft"):
        opp = tools.find_opportunity_by_text(msg)
        if not opp:
            matches = tools.get_matches(student_id) or tools.discover(student_id, 5)
            if not matches:
                reply = "I need an eligible opportunity first. Try 'Find opportunities for me'."
                return _save(student_id, message, reply, trace, data)
            top = [m for m in matches if m.eligibility == "eligible"][0]
            opp = tools.get_opportunity(top.opportunity_id)
        if not opp:
            reply = "I couldn't identify which opportunity you mean. Try naming it, e.g. 'Draft my essay for the Khalifa University scholarship'."
            return _save(student_id, message, reply, trace, data)
        story = ""
        if "about" in low:
            story = msg.split("about", 1)[1].strip()
        result = tools.essay_coach(student_id, opp.id, story)
        trace.append(
            ToolCall(
                tool="essay_coach",
                args={"opportunity_id": opp.id, "story_len": len(story)},
                summary=f"Drafted {result.feedback.word_count} words + rubric feedback for {opp.title}",
            )
        )
        data = {"essay": result.model_dump(mode="json")}
        rubric = result.feedback.rubric
        reply = (
            f"I drafted a **{result.feedback.word_count}-word** personal statement for **{opp.title}** ({opp.org})"
            f"{' using the LLM upgrade' if result.llm_used else ''} and logged it in your tracker.\n\n"
            f"**Rubric:** clarity {rubric['clarity']}/5 · specificity {rubric['specificity']}/5 · motivation {rubric['motivation']}/5 · fit {rubric['fit']}/5 · structure {rubric['structure']}/5\n\n"
            f"**Top improvement:** {result.feedback.improvements[0] if result.feedback.improvements else 'Keep refining the draft.'}\n\n"
            "Open the Essay Coach tab to read the full draft, edit your story, and regenerate."
        )
        return _save(student_id, message, reply, trace, data)

    # --- Tracker intent ---
    if _contains(low, "track", "application", "applied", "progress", "status"):
        opp = tools.find_opportunity_by_text(msg)
        if opp and _contains(low, "apply", "start", "track", "add", "begin"):
            app = tools.create_application(student_id, ApplicationCreate(opportunity_id=opp.id, status="preparing", next_step="Review requirements and gather documents"))
            trace.append(ToolCall(tool="create_application", args={"opportunity_id": opp.id}, summary=f"Tracking {opp.title} as preparing"))
            data = {"application": app.model_dump(mode="json")}
            reply = f"Added **{opp.title}** to your tracker as *preparing*. Next step: {app.next_step}."
            return _save(student_id, message, reply, trace, data)
        apps = tools.list_applications(student_id)
        trace.append(ToolCall(tool="list_applications", args={}, summary=f"{len(apps)} applications tracked"))
        data = {"applications": [a.model_dump(mode="json") for a in apps]}
        if apps:
            reply = "Your tracked applications:\n" + "\n".join(
                f"• **{a.opportunity_title}** — {a.status}" + (f" · next: {a.next_step}" if a.next_step else "") for a in apps
            )
        else:
            reply = "You aren't tracking any applications yet. Say 'Track the Khalifa University scholarship' or open the Tracker tab."
        return _save(student_id, message, reply, trace, data)

    # --- Roadmap intent ---
    if _contains(low, "roadmap", "plan", "timeline", "schedule", "what should i do", "next step", "prepare"):
        roadmap = tools.build_roadmap(student_id)
        trace.append(
            ToolCall(
                tool="build_roadmap",
                args={"targets": roadmap.target_opportunities},
                summary=f"Built {len(roadmap.tasks)} tasks across {len(roadmap.target_opportunities)} opportunities",
            )
        )
        data = {"roadmap": roadmap.model_dump(mode="json")}
        upcoming = [t for t in roadmap.tasks if not t.done][:4]
        reply = f"Here's your plan: {roadmap.summary}\n\n" + "\n".join(
            f"• **Week {t.week}** ({t.due_date}) — {t.title}" for t in upcoming
        ) + "\n\nOpen the Roadmap tab to check tasks off as you go."
        return _save(student_id, message, reply, trace, data)

    # --- Discover intent (and sensible default) ---
    if _contains(low, "discover", "find", "match", "opportunit", "scholarship", "internship", "competition", "eligible", "apply to", "suggest"):
        matches = tools.discover(student_id, limit=6)
        trace.append(
            ToolCall(
                tool="discover",
                args={"opportunities_scored": len(tools.opportunity_index()), "limit": 6},
                summary=f"Scored {len(tools.opportunity_index())} opportunities; {len(matches)} eligible in top list",
            )
        )
        data = {"matches": [m.model_dump(mode="json") for m in matches]}
        if matches:
            reply = (
                f"I scored {len(tools.opportunity_index())} opportunities against your profile and found **{len(matches)} eligible matches**. Top picks:\n\n"
                + "\n".join(f"{i + 1}. {_fmt_match(m)}" for i, m in enumerate(matches[:3]))
                + "\n\nEvery entry links to its official source — verify dates before applying. Want me to build a roadmap for these?"
            )
        else:
            reply = "I couldn't find eligible matches with the current profile. Update your grades/interests or age in your profile and try again."
        return _save(student_id, message, reply, trace, data)

    # --- Profile intent ---
    if _contains(low, "profile", "who am i", "my info", "my grades"):
        p = student.profile
        trace.append(ToolCall(tool="get_student", args={"student_id": student_id}, summary="Read profile"))
        data = {"student": student.model_dump(mode="json")}
        reply = (
            f"**{p.name}** · {p.age} · {p.grade} ({p.education_level.replace('_', ' ')})\n"
            f"Interests: {', '.join(p.interests) or '—'}\n"
            f"Strengths: {', '.join(p.strengths) or '—'}\n"
            f"Goal: {p.goals or '—'}"
        )
        return _save(student_id, message, reply, trace, data)

    # --- Fallback: treat as discovery query ---
    matches = tools.discover(student_id, limit=5)
    trace.append(ToolCall(tool="discover", args={"fallback": True}, summary="Fallback discovery run"))
    data = {"matches": [m.model_dump(mode="json") for m in matches]}
    reply = (
        "I wasn't sure which task you meant, so I re-scored your matches. "
        + (f"Top pick: {_fmt_match(matches[0])}. " if matches else "")
        + "You can ask me to: discover opportunities, build a roadmap, draft an essay for a named opportunity, run a mock interview, or show your tracker."
    )
    return _save(student_id, message, reply, trace, data)


def _save(student_id: str, message: str, reply: str, trace: list[ToolCall], data: dict) -> AgentReply:
    result = AgentReply(reply=reply, tool_calls=trace, data=data)
    try:
        db.execute(
            "INSERT INTO agent_runs(id, student_id, message, trace, created_at) VALUES (?, ?, ?, ?, ?)",
            (tools._uid("run"), student_id, message, db.jdump({"tool_calls": [t.model_dump() for t in trace], "reply": reply}), db.now_iso()),
        )
    except Exception:
        pass
    return result
