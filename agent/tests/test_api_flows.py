from __future__ import annotations

import pytest

from masari_agent import db, tools
from masari_agent.models import StudentCreate, StudentProfile


@pytest.fixture()
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("MASARI_DB", str(tmp_path / "masari_test.db"))
    db.init_db()
    return tmp_path


@pytest.fixture()
def client(tmp_db):
    from fastapi.testclient import TestClient

    from masari_agent.api import app

    with TestClient(app) as c:
        yield c


def _profile(**overrides) -> StudentProfile:
    base = dict(
        name="Test Student",
        age=17,
        grade="Grade 12",
        education_level="high_school",
        school="Test School",
        nationality="Egypt",
        emirate="Dubai",
        languages=["Arabic", "English"],
        interests=["medicine", "biology", "health"],
        strengths=["volunteering"],
        subjects={"Biology": 92, "Chemistry": 88, "English": 85},
        goals="Study medicine and serve communities.",
        constraints={"needs_funding": True},
    )
    base.update(overrides)
    return StudentProfile(**base)


def _create(client, **overrides):
    payload = StudentCreate(
        profile=_profile(**overrides),
        story="I volunteered at a clinic and want to become a doctor.",
    )
    r = client.post("/api/students", json=payload.model_dump(mode="json"))
    assert r.status_code == 200, r.text
    return r.json()


def test_api_application_create_update_and_duplicates(client):
    student = _create(client)
    sid = student["id"]

    r = client.post(
        f"/api/students/{sid}/applications",
        json={"opportunity_id": "mbru-scholarship", "status": "preparing", "next_step": "Gather documents"},
    )
    assert r.status_code == 200, r.text
    app = r.json()
    assert app["status"] == "preparing"
    assert app["next_step"] == "Gather documents"
    assert app["opportunity_title"]

    # Advance status + notes via PATCH
    patched = client.patch(
        f"/api/applications/{app['id']}",
        json={"status": "submitted", "notes": "Submitted on the portal"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "submitted"
    assert patched.json()["notes"] == "Submitted on the portal"

    # Re-creating with defaults must not duplicate or downgrade the advanced row
    dup = client.post(f"/api/students/{sid}/applications", json={"opportunity_id": "mbru-scholarship"})
    assert dup.status_code == 200
    assert dup.json()["id"] == app["id"]
    assert dup.json()["status"] == "submitted"
    assert dup.json()["next_step"] == "Gather documents"

    # Re-creating with an explicit next_step updates just that field
    dup2 = client.post(
        f"/api/students/{sid}/applications",
        json={"opportunity_id": "mbru-scholarship", "next_step": "Book interview slot"},
    )
    assert dup2.status_code == 200
    assert dup2.json()["id"] == app["id"]
    assert dup2.json()["status"] == "submitted"
    assert dup2.json()["next_step"] == "Book interview slot"

    listed = client.get(f"/api/students/{sid}/applications").json()
    assert len([a for a in listed if a["opportunity_id"] == "mbru-scholarship"]) == 1

    # Invalid references
    assert client.post(
        "/api/students/stu_missing/applications", json={"opportunity_id": "mbru-scholarship"}
    ).status_code == 404
    assert client.post(
        f"/api/students/{sid}/applications", json={"opportunity_id": "not-a-real-opportunity"}
    ).status_code == 404
    assert client.patch("/api/applications/app_missing", json={"status": "submitted"}).status_code == 404


def test_api_roadmap_toggle_and_reminder_done(client):
    student = _create(client)
    sid = student["id"]
    assert client.post(f"/api/students/{sid}/discover", json={"limit": 5}).status_code == 200
    roadmap = client.post(f"/api/students/{sid}/roadmap", json={"limit": 3}).json()
    assert len(roadmap["tasks"]) >= 8
    task = roadmap["tasks"][0]

    toggled = client.post(f"/api/students/{sid}/roadmap/toggle", json={"task_id": task["id"]})
    assert toggled.status_code == 200
    assert next(t for t in toggled.json()["tasks"] if t["id"] == task["id"])["done"] is True

    toggled_back = client.post(f"/api/students/{sid}/roadmap/toggle", json={"task_id": task["id"]})
    assert next(t for t in toggled_back.json()["tasks"] if t["id"] == task["id"])["done"] is False

    # Unknown task -> 404
    assert client.post(
        f"/api/students/{sid}/roadmap/toggle", json={"task_id": "task_missing"}
    ).status_code == 404

    reminders = client.get(f"/api/students/{sid}/reminders").json()
    assert reminders
    rid = reminders[0]["id"]
    done = client.post(f"/api/students/{sid}/reminders/{rid}/done")
    assert done.status_code == 200
    assert done.json()["ok"] is True

    after = client.get(f"/api/students/{sid}/reminders").json()
    assert all(x["id"] != rid for x in after)
    incl = client.get(f"/api/students/{sid}/reminders?include_done=true").json()
    assert any(x["id"] == rid and x["done"] for x in incl)

    assert client.post(f"/api/students/{sid}/reminders/rem_missing/done").status_code == 404


def test_api_profile_update_invalidates_and_refreshes_matches(client):
    student = _create(client)  # Egyptian medicine
    sid = student["id"]
    first = client.post(f"/api/students/{sid}/discover", json={"limit": 5}).json()
    assert any(m["opportunity_id"] == "mbru-scholarship" for m in first)

    updated = StudentCreate(
        profile=_profile(
            name="Aisha Al Marzouqi",
            age=17,
            nationality="United Arab Emirates",
            interests=["aerospace", "space", "engineering", "physics"],
            subjects={"Mathematics": 97, "Physics": 95, "Chemistry": 90},
            goals="Study aerospace engineering and join the UAE space sector.",
        ),
        story="I watched the Hope Probe reach Mars and fell in love with space.",
    )
    r = client.put(f"/api/students/{sid}", json=updated.model_dump(mode="json"))
    assert r.status_code == 200, r.text
    assert r.json()["profile"]["name"] == "Aisha Al Marzouqi"
    assert r.json()["created_at"] == student["created_at"]

    # Derived matches are invalidated so stale eligibility never leaks
    assert client.get(f"/api/students/{sid}/matches").json() == []

    refreshed = client.post(f"/api/students/{sid}/discover", json={"limit": 5}).json()
    ids = {m["opportunity_id"] for m in refreshed}
    assert ids & {
        "khalifa-merit",
        "uae-space-student",
        "nasa-space-apps",
        "strata-aero-intern",
        "iaac",
    }
    assert all(m["eligibility"] == "eligible" for m in refreshed)

    assert client.put(
        "/api/students/stu_missing", json=updated.model_dump(mode="json")
    ).status_code == 404


def test_api_invalid_inputs_return_404(client):
    demo = client.get("/api/students/demo").json()
    sid = demo["id"]
    missing = "stu_missing"

    assert client.get(f"/api/students/{missing}/dashboard").status_code == 404
    assert client.get(f"/api/students/{missing}/matches").status_code == 404
    assert client.post(f"/api/students/{missing}/discover", json={"limit": 3}).status_code == 404
    assert client.post(f"/api/students/{missing}/roadmap", json={"limit": 3}).status_code == 404
    assert client.get(f"/api/students/{missing}/applications").status_code == 404
    assert client.get(f"/api/students/{missing}/reminders").status_code == 404
    assert client.post(
        f"/api/students/{missing}/essay", json={"opportunity_id": "khalifa-merit"}
    ).status_code == 404
    assert client.post(f"/api/students/{missing}/interview/start", json={}).status_code == 404
    assert client.post(
        f"/api/students/{missing}/interview/evaluate", json={"answers": []}
    ).status_code == 404

    # Unknown opportunity for a real student
    assert client.post(
        f"/api/students/{sid}/essay", json={"opportunity_id": "nope"}
    ).status_code == 404
    assert client.post(
        f"/api/students/{sid}/applications", json={"opportunity_id": "nope"}
    ).status_code == 404


def test_create_student_discover_roadmap_flow(client):
    created = _create(client, name="Flow Student")
    sid = created["id"]

    matches = client.post(f"/api/students/{sid}/discover", json={"limit": 30}).json()
    assert matches
    assert all(m["eligibility"] == "eligible" for m in matches)
    fits = [m["fit_score"] for m in matches]
    assert fits == sorted(fits, reverse=True)
    assert all(0 < f <= 100 for f in fits)
    assert all(m["source_url"].startswith("https://") for m in matches)
    assert all(m["reasons"] for m in matches)

    roadmap = client.post(f"/api/students/{sid}/roadmap", json={"limit": 4}).json()
    assert len(roadmap["tasks"]) >= 8
    eligible_ids = {m["opportunity_id"] for m in matches}
    assert set(roadmap["target_opportunities"]) <= eligible_ids
    assert all(t["title"] and t["due_date"] and t["category"] for t in roadmap["tasks"])

    dash = client.get(f"/api/students/{sid}/dashboard").json()
    assert dash["stats"]["eligible_count"] >= 1
    assert dash["stats"]["tasks_total"] == len(roadmap["tasks"])
    assert dash["student"]["profile"]["name"] == "Flow Student"

    students = client.get("/api/students").json()
    assert any(s["id"] == sid for s in students)


def test_agent_chat_tracker_help_and_fallback(client):
    demo = client.get("/api/students/demo").json()
    sid = demo["id"]

    tracker = client.post(
        "/api/agent/chat", json={"student_id": sid, "message": "Show my tracker"}
    ).json()
    assert any(tc["tool"] == "list_applications" for tc in tracker["tool_calls"])

    tracked = client.post(
        "/api/agent/chat",
        json={"student_id": sid, "message": "Track the Khalifa University scholarship"},
    ).json()
    assert any(tc["tool"] == "create_application" for tc in tracked["tool_calls"])
    # Organisation name must resolve to Khalifa, not the first generic scholarship
    assert tracked["data"]["application"]["opportunity_id"] == "khalifa-merit"

    help_reply = client.post(
        "/api/agent/chat", json={"student_id": sid, "message": "help"}
    ).json()
    assert "Masari" in help_reply["reply"]
    assert help_reply["tool_calls"] == []

    fallback = client.post(
        "/api/agent/chat", json={"student_id": sid, "message": "asdfgh qwerty"}
    ).json()
    assert any(tc["tool"] == "discover" for tc in fallback["tool_calls"])
    assert "wasn't sure" in fallback["reply"].lower() or "re-scored" in fallback["reply"].lower()

    missing = client.post(
        "/api/agent/chat", json={"student_id": "stu_missing", "message": "Find opportunities"}
    ).json()
    assert "couldn't find that student" in missing["reply"].lower()


def test_api_opportunity_filters(client):
    all_opps = client.get("/api/opportunities").json()
    assert len(all_opps) >= 24

    scholarships = client.get("/api/opportunities?type=scholarship").json()
    assert scholarships and all(o["type"] == "scholarship" for o in scholarships)

    space = client.get("/api/opportunities?q=space").json()
    assert any(
        "space" in (o["title"] + " " + o["org"] + " " + o["description"]).lower() for o in space
    )

    engineering = client.get("/api/opportunities?field=engineering").json()
    assert engineering
    assert all(
        any("engineering" in f.lower() for f in o["fields"] + o["tags"])
        or "any" in [f.lower() for f in o["fields"]]
        for o in engineering
    )


def test_matching_eligibility_edge_cases():
    from datetime import date

    from masari_agent.matching import score_opportunity

    # Nationality blocked on an Emirati-only opportunity
    non_emirati = StudentProfile(
        name="A",
        age=17,
        education_level="high_school",
        nationality="India",
        interests=["engineering"],
        subjects={"Maths": 90},
    )
    m = score_opportunity(
        non_emirati, tools.get_opportunity("moe-federal-scholarship"), today=date(2026, 12, 17)
    )
    assert m.eligibility == "ineligible"
    assert any("Nationality" in g for g in m.gaps)

    # Education level mismatch (postgrad vs undergrad-only)
    postgrad = StudentProfile(
        name="B",
        age=20,
        education_level="postgrad",
        nationality="India",
        interests=["engineering"],
        subjects={"Maths": 90},
    )
    m2 = score_opportunity(postgrad, tools.get_opportunity("khalifa-merit"), today=date(2026, 12, 17))
    assert m2.eligibility == "ineligible"
    assert any("Education level" in g for g in m2.gaps)

    # Age above maximum
    older = StudentProfile(
        name="C",
        age=26,
        education_level="undergrad",
        nationality="India",
        interests=["engineering"],
        subjects={"Maths": 90},
    )
    m3 = score_opportunity(older, tools.get_opportunity("nyuad-global"), today=date(2026, 12, 17))
    assert m3.eligibility == "ineligible"
    assert any("Maximum age" in g for g in m3.gaps)

    # Deadline already passed
    m4 = score_opportunity(
        non_emirati, tools.get_opportunity("khalifa-merit"), today=date(2028, 1, 1)
    )
    assert m4.eligibility == "ineligible"
    assert any("Deadline has passed" in g for g in m4.gaps)
    assert m4.fit_score == 0


def test_tools_toggle_unknown_task_and_update_profile_invalidation(tmp_db):
    student = _create_agent_student(tmp_db)
    tools.discover(student.id, limit=5)
    roadmap = tools.build_roadmap(student.id, limit=3)
    assert roadmap.tasks
    assert tools.toggle_roadmap_task(student.id, "nope") is None
    assert tools.toggle_roadmap_task("stu_missing", roadmap.tasks[0].id) is None

    # Updating a profile clears stale derived data and keeps created_at
    updated = StudentCreate(
        profile=_profile(name="Changed", interests=["aerospace", "engineering"]),
        story="Changed story.",
    )
    changed = tools.update_student(student.id, updated)
    assert changed is not None
    assert changed.created_at == student.created_at
    assert tools.get_matches(student.id) == []
    assert tools.get_roadmap(student.id) is None


def _create_agent_student(tmp_db) -> object:
    payload = StudentCreate(profile=_profile(), story="I want to study medicine.")
    return tools.create_student(payload)
