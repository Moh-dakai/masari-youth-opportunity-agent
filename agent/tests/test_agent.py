from __future__ import annotations

from datetime import date

import pytest

from masari_agent import agent as agent_loop, db, tools
from masari_agent.matching import days_left, score_opportunity
from masari_agent.models import ApplicationCreate, StudentCreate, StudentProfile
from masari_agent.seed import DEMO_STUDENT, SEED_OPPORTUNITIES


@pytest.fixture()
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("MASARI_DB", str(tmp_path / "masari_test.db"))
    db.init_db()
    return tmp_path


@pytest.fixture()
def demo(tmp_db):
    return tools.ensure_demo_student()


def test_seed_index_is_sane():
    assert len(SEED_OPPORTUNITIES) >= 24
    ids = [o["id"] for o in SEED_OPPORTUNITIES]
    assert len(ids) == len(set(ids))
    for o in SEED_OPPORTUNITIES:
        assert o["source_url"].startswith("https://")
        assert o["url"].startswith("https://")
        assert o["type"] in ("scholarship", "internship", "competition", "program", "admission")
        assert date.fromisoformat(o["deadline"])


def test_demo_student_discovery_ranks_relevant_matches(demo):
    matches = tools.discover(demo.id, limit=8)
    assert len(matches) >= 5
    assert all(m.eligibility == "eligible" for m in matches)
    scores = [m.fit_score for m in matches]
    assert scores == sorted(scores, reverse=True)
    for m in matches:
        assert m.reasons, f"{m.title} has no reasons"
        assert 0 < m.fit_score <= 100
    top_ids = {m.opportunity_id for m in matches}
    space_related = {
        "khalifa-merit",
        "uae-space-student",
        "nasa-space-apps",
        "strata-aero-intern",
        "edge-intern",
        "iaac",
        "nyuad-global",
        "mbrsc-scholars",
    }
    assert top_ids & space_related, "expected aerospace/space opportunities in top matches"


def test_ineligible_candidate_gets_gaps_and_zero_score():
    profile = StudentProfile(
        name="Omar",
        age=15,
        education_level="high_school",
        nationality="Jordan",
        interests=["business"],
        subjects={"Maths": 80},
    )
    opp = tools.get_opportunity("mubadala-intern")
    assert opp is not None
    m = score_opportunity(profile, opp, today=date(2026, 12, 17))
    assert m.eligibility == "ineligible"
    assert m.fit_score == 0
    assert any("Minimum age" in g for g in m.gaps)


def test_days_left_math():
    assert days_left("2027-01-08", date(2026, 12, 17)) == 22
    assert days_left("2026-12-01", date(2026, 12, 17)) == -16


def test_roadmap_and_reminders_and_toggle(tmp_db, demo):
    tools.discover(demo.id, limit=8)
    roadmap = tools.build_roadmap(demo.id, limit=3)
    assert len(roadmap.tasks) >= 8
    assert len(roadmap.target_opportunities) == 3
    dues = [t.due_date for t in roadmap.tasks]
    assert dues == sorted(dues)
    assert any(t.category == "submit" for t in roadmap.tasks)
    reminders = tools.list_reminders(demo.id)
    assert len(reminders) >= 3

    task = roadmap.tasks[0]
    updated = tools.toggle_roadmap_task(demo.id, task.id)
    assert updated is not None
    assert updated.tasks[0].done is True


def test_essay_coach_creates_draft_feedback_and_tracker(tmp_db, demo):
    result = tools.essay_coach(demo.id, "khalifa-merit")
    assert result.opportunity_title == "Undergraduate Merit Scholarship"
    assert result.feedback.word_count >= 150
    assert "Khalifa" in result.draft
    assert set(result.feedback.rubric) == {"clarity", "specificity", "motivation", "fit", "structure"}
    assert all(0 <= v <= 5 for v in result.feedback.rubric.values())
    assert len(result.outline) >= 4
    apps = tools.list_applications(demo.id)
    assert any(a.opportunity_id == "khalifa-merit" and a.status == "drafting" for a in apps)


def test_interview_start_and_evaluate(tmp_db, demo):
    session_id, questions = tools.start_interview(demo.id, "khalifa-merit")
    assert len(questions) == 5
    good = [
        "I am Mariam, a Grade 12 student in Dubai who fell in love with aerospace after watching the Hope Probe reach Mars. I led my school physics olympiad team to the national finals and built a solar water purifier that reduced school garden water use by 30 percent. I want to study aerospace engineering at Khalifa University because its research labs and scholarship would let me focus fully on space systems. As a result, I hope to contribute to the UAE space sector and mentor younger girls in STEM.",
        "I am applying to Khalifa University specifically because its aerospace engineering programme, research centres and scholarship support match my goal of becoming a space systems engineer. First, I researched the curriculum and found the spacecraft systems courses. Then I spoke to an alumnus. As a result, I know this is where I can grow fastest.",
        "When my team's water purifier failed its first test, I organised daily debugging sessions. We found the filter seal was leaking, redesigned it and tested again, improving clean water output by 40 percent. I learned that clear measurements and calm communication solve more than rushing.",
        "In our physics olympiad team, I led a group of four students with different strengths. I assigned roles based on strengths and set a weekly check-in. As a result, we finished second in the national round while every member presented part of the solution.",
        "In five years I see myself completing an aerospace engineering degree and working on satellite systems in the UAE. This scholarship would remove financial pressure and let me take part in research from my first year, which is the fastest path to that goal.",
    ]
    evaluation = tools.evaluate_interview(demo.id, good, opportunity_id="khalifa-merit", session_id=session_id)
    assert evaluation.max_score == 50
    assert evaluation.total_score >= 35, evaluation.model_dump()
    assert evaluation.band in ("Strong", "Promising")
    assert len(evaluation.per_question) == 5

    weak = tools.evaluate_interview(demo.id, ["", "I like space.", "I worked hard."], opportunity_id="khalifa-merit")
    assert weak.total_score < evaluation.total_score


def test_agent_chat_intents(tmp_db, demo):
    reply = agent_loop.handle(demo.id, "Find opportunities for me")
    assert reply.tool_calls and reply.tool_calls[0].tool == "discover"
    assert "Khalifa" in reply.reply or "fit" in reply.reply

    reply2 = agent_loop.handle(demo.id, "Build my roadmap")
    assert any(tc.tool == "build_roadmap" for tc in reply2.tool_calls)

    reply3 = agent_loop.handle(demo.id, "Draft my essay for the Khalifa University scholarship")
    assert any(tc.tool == "essay_coach" for tc in reply3.tool_calls)
    assert reply3.data.get("essay")

    reply4 = agent_loop.handle(demo.id, "Run a mock interview for the UAE Space Agency internship")
    assert any(tc.tool == "start_interview" for tc in reply4.tool_calls)
    assert len(reply4.data["questions"]) == 5

    reply5 = agent_loop.handle(demo.id, "Track the NASA Space Apps Challenge")
    assert "NASA" in reply5.reply


def test_api_end_to_end(tmp_db):
    from fastapi.testclient import TestClient

    from masari_agent.api import app

    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["opportunities"] >= 24

        demo = client.get("/api/students/demo").json()
        sid = demo["id"]

        dash = client.get(f"/api/students/{sid}/dashboard").json()
        assert dash["student"]["profile"]["name"] == "Mariam Al Nuaimi"
        assert dash["stats"]["eligible_count"] >= 1
        assert dash["matches"]
        assert dash["roadmap"]["tasks"]

        chat = client.post("/api/agent/chat", json={"student_id": sid, "message": "Find opportunities for me"}).json()
        assert chat["reply"]
        assert chat["tool_calls"]

        new_student = StudentCreate(
            profile=StudentProfile(
                name="Test Student",
                age=16,
                grade="Grade 11",
                education_level="high_school",
                nationality="Egypt",
                interests=["health", "biology"],
                strengths=["volunteering"],
                subjects={"Biology": 92, "Chemistry": 88, "English": 85},
                goals="Study medicine and serve communities.",
            ),
            story="I volunteered at a clinic and want to become a doctor.",
        )
        created = client.post("/api/students", json=new_student.model_dump(mode="json")).json()
        assert created["id"].startswith("stu_")
        discovered = client.post(f"/api/students/{created['id']}/discover", json={"limit": 5}).json()
        assert any(m["opportunity_id"] == "mbru-scholarship" for m in discovered)
