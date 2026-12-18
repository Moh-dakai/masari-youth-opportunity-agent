"""FastAPI application for Masari."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import agent as agent_loop
from . import config, db, llm, tools
from .models import (
    AgentReply,
    Application,
    ApplicationCreate,
    ApplicationUpdate,
    ChatRequest,
    DiscoverRequest,
    EssayRequest,
    EssayResult,
    InterviewEvaluation,
    InterviewEvaluateRequest,
    InterviewStartRequest,
    Match,
    Opportunity,
    Roadmap,
    RoadmapRequest,
    Student,
    StudentCreate,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    try:
        demo = tools.ensure_demo_student()
        if not tools.get_matches(demo.id):
            tools.discover(demo.id, limit=8)
        if not tools.get_roadmap(demo.id):
            tools.build_roadmap(demo.id)
    except Exception:
        # Never block startup because of demo seeding
        pass
    yield


app = FastAPI(title="Masari — Youth Opportunity Agent", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _raise(e: ValueError):
    code = str(e)
    if code == "student_not_found":
        raise HTTPException(status_code=404, detail="Student not found")
    if code == "opportunity_not_found":
        raise HTTPException(status_code=404, detail="Opportunity not found")
    raise HTTPException(status_code=400, detail=code)


def _require_student(student_id: str) -> Student:
    student = tools.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "app": "masari",
        "opportunities": len(tools.opportunity_index()),
        "llm_enabled": llm.available(),
    }


@app.get("/api/opportunities", response_model=list[Opportunity])
def list_opportunities(
    type: Optional[str] = None,
    field: Optional[str] = None,
    q: Optional[str] = None,
) -> list[Opportunity]:
    items = tools.opportunity_index()
    if type:
        items = [o for o in items if o.type == type.lower()]
    if field:
        f = field.lower()
        items = [o for o in items if any(f in x.lower() for x in o.fields + o.tags) or "any" in [x.lower() for x in o.fields]]
    if q:
        ql = q.lower()
        items = [o for o in items if ql in (o.title + " " + o.org + " " + o.description).lower()]
    return items


@app.post("/api/students", response_model=Student)
def create_student(payload: StudentCreate) -> Student:
    return tools.create_student(payload)


@app.get("/api/students", response_model=list[Student])
def list_students() -> list[Student]:
    return tools.list_students()


@app.get("/api/students/demo", response_model=Student)
def get_demo_student() -> Student:
    return tools.ensure_demo_student()


@app.get("/api/students/{student_id}", response_model=Student)
def get_student(student_id: str) -> Student:
    s = tools.get_student(student_id)
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    return s


@app.put("/api/students/{student_id}", response_model=Student)
def update_student(student_id: str, payload: StudentCreate) -> Student:
    s = tools.update_student(student_id, payload)
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    return s


@app.get("/api/students/{student_id}/dashboard")
def get_dashboard(student_id: str) -> dict:
    try:
        return tools.dashboard(student_id)
    except ValueError as e:
        _raise(e)


@app.post("/api/students/{student_id}/discover", response_model=list[Match])
def discover(student_id: str, payload: DiscoverRequest = DiscoverRequest()) -> list[Match]:
    try:
        return tools.discover(student_id, limit=payload.limit)
    except ValueError as e:
        _raise(e)


@app.get("/api/students/{student_id}/matches", response_model=list[Match])
def get_matches(student_id: str) -> list[Match]:
    _require_student(student_id)
    return tools.get_matches(student_id)


@app.post("/api/students/{student_id}/roadmap", response_model=Roadmap)
def build_roadmap(student_id: str, payload: RoadmapRequest = RoadmapRequest()) -> Roadmap:
    try:
        return tools.build_roadmap(student_id, limit=payload.limit)
    except ValueError as e:
        _raise(e)


@app.get("/api/students/{student_id}/roadmap", response_model=Roadmap)
def get_roadmap(student_id: str) -> Roadmap:
    r = tools.get_roadmap(student_id)
    if not r:
        raise HTTPException(status_code=404, detail="No roadmap yet")
    return r


class ToggleRequest(BaseModel):
    task_id: str


@app.post("/api/students/{student_id}/roadmap/toggle", response_model=Roadmap)
def toggle_task(student_id: str, payload: ToggleRequest) -> Roadmap:
    r = tools.toggle_roadmap_task(student_id, payload.task_id)
    if not r:
        raise HTTPException(status_code=404, detail="Roadmap or task not found")
    return r


@app.post("/api/students/{student_id}/essay", response_model=EssayResult)
def essay(student_id: str, payload: EssayRequest) -> EssayResult:
    try:
        return tools.essay_coach(student_id, payload.opportunity_id, payload.story)
    except ValueError as e:
        _raise(e)


class InterviewStartResponse(BaseModel):
    session_id: str
    opportunity_id: Optional[str] = None
    questions: list[dict]


@app.post("/api/students/{student_id}/interview/start", response_model=InterviewStartResponse)
def interview_start(student_id: str, payload: InterviewStartRequest = InterviewStartRequest()) -> dict:
    try:
        sid, questions = tools.start_interview(student_id, payload.opportunity_id)
    except ValueError as e:
        _raise(e)
    return {
        "session_id": sid,
        "opportunity_id": payload.opportunity_id,
        "questions": [q.model_dump(mode="json") for q in questions],
    }


@app.post("/api/students/{student_id}/interview/evaluate", response_model=InterviewEvaluation)
def interview_evaluate(student_id: str, payload: InterviewEvaluateRequest) -> InterviewEvaluation:
    try:
        return tools.evaluate_interview(student_id, payload.answers, payload.opportunity_id, payload.session_id)
    except ValueError as e:
        _raise(e)


@app.get("/api/students/{student_id}/applications", response_model=list[Application])
def get_applications(student_id: str) -> list[Application]:
    _require_student(student_id)
    return tools.list_applications(student_id)


@app.post("/api/students/{student_id}/applications", response_model=Application)
def post_application(student_id: str, payload: ApplicationCreate) -> Application:
    try:
        return tools.create_application(student_id, payload)
    except ValueError as e:
        _raise(e)


@app.patch("/api/applications/{app_id}", response_model=Application)
def patch_application(app_id: str, payload: ApplicationUpdate) -> Application:
    a = tools.update_application(app_id, payload)
    if not a:
        raise HTTPException(status_code=404, detail="Application not found")
    return a


@app.get("/api/students/{student_id}/reminders")
def get_reminders(student_id: str, include_done: bool = False) -> list[dict]:
    _require_student(student_id)
    return [r.model_dump(mode="json") for r in tools.list_reminders(student_id, include_done=include_done)]


@app.post("/api/students/{student_id}/reminders/{reminder_id}/done")
def complete_reminder(student_id: str, reminder_id: str) -> dict:
    ok = tools.mark_reminder_done(reminder_id, student_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return {"ok": True}


@app.post("/api/agent/chat", response_model=AgentReply)
def chat(payload: ChatRequest) -> AgentReply:
    return agent_loop.handle(payload.student_id, payload.message)
