"""Pydantic schemas shared by the API, agent tools and tests."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


EducationLevel = Literal["high_school", "undergrad", "postgrad", "any"]
OpportunityType = Literal["scholarship", "internship", "competition", "program", "admission"]
Eligibility = Literal["eligible", "review", "ineligible"]
ApplicationStatus = Literal["exploring", "preparing", "drafting", "submitted", "interview", "offer", "closed"]
InterviewKind = Literal["general", "scholarship", "internship", "admission"]


class StudentProfile(BaseModel):
    name: str
    age: int = Field(ge=10, le=35)
    grade: str = "Grade 12"
    education_level: EducationLevel = "high_school"
    school: str = ""
    nationality: str = "United Arab Emirates"
    emirate: str = "Dubai"
    languages: list[str] = Field(default_factory=lambda: ["Arabic", "English"])
    interests: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    subjects: dict[str, float] = Field(default_factory=dict)
    goals: str = ""
    constraints: dict[str, object] = Field(default_factory=dict)


class StudentCreate(BaseModel):
    profile: StudentProfile
    story: str = ""


class Student(StudentCreate):
    id: str
    created_at: str


class Opportunity(BaseModel):
    id: str
    title: str
    org: str
    type: OpportunityType
    description: str
    fields: list[str]
    eligible_nationalities: list[str]
    min_age: int = 14
    max_age: Optional[int] = None
    education_levels: list[EducationLevel] = Field(default_factory=lambda: ["high_school"])
    benefits: str = ""
    deadline: str
    deadline_note: str = "Seed window — confirm exact date on the official source."
    location: str = "UAE"
    url: str
    source_url: str
    verified: bool = False
    competitiveness: int = Field(3, ge=1, le=5)
    effort: int = Field(3, ge=1, le=5)
    tags: list[str] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)


class Match(BaseModel):
    opportunity_id: str
    title: str
    org: str
    type: OpportunityType
    deadline: str
    days_left: int
    location: str
    benefits: str
    source_url: str
    verified: bool
    eligibility: Eligibility
    fit_score: int
    reasons: list[str]
    gaps: list[str]
    dimensions: dict[str, int]
    tags: list[str]
    effort: int
    competitiveness: int


class RoadmapTask(BaseModel):
    id: str
    week: int
    due_date: str
    title: str
    detail: str
    opportunity_id: Optional[str] = None
    opportunity_title: Optional[str] = None
    category: Literal["research", "documents", "essay", "references", "skills", "submit", "interview", "exam"] = "research"
    done: bool = False


class Roadmap(BaseModel):
    student_id: str
    generated_at: str
    target_opportunities: list[str]
    summary: str
    tasks: list[RoadmapTask]


class EssayFeedback(BaseModel):
    word_count: int
    strengths: list[str]
    improvements: list[str]
    rubric: dict[str, int]


class EssayResult(BaseModel):
    id: str
    opportunity_id: str
    opportunity_title: str
    draft: str
    outline: list[str]
    feedback: EssayFeedback
    llm_used: bool = False


class InterviewQuestion(BaseModel):
    id: str
    question: str
    why: str


class InterviewAnswerResult(BaseModel):
    question_id: str
    score: int
    strengths: list[str]
    improvements: list[str]


class InterviewEvaluation(BaseModel):
    total_score: int
    max_score: int
    band: str
    summary: str
    per_question: list[InterviewAnswerResult]


class Application(BaseModel):
    id: str
    student_id: str
    opportunity_id: str
    opportunity_title: str = ""
    status: ApplicationStatus = "exploring"
    next_step: str = ""
    notes: str = ""
    created_at: str
    updated_at: str


class Reminder(BaseModel):
    id: str
    student_id: str
    application_id: Optional[str] = None
    due_date: str
    message: str
    done: bool = False


class ToolCall(BaseModel):
    tool: str
    args: dict
    summary: str


class AgentReply(BaseModel):
    reply: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    data: dict = Field(default_factory=dict)


class ChatRequest(BaseModel):
    student_id: str
    message: str


class DiscoverRequest(BaseModel):
    limit: int = 8


class RoadmapRequest(BaseModel):
    limit: int = 4


class EssayRequest(BaseModel):
    opportunity_id: str
    story: str = ""


class InterviewStartRequest(BaseModel):
    opportunity_id: Optional[str] = None


class InterviewEvaluateRequest(BaseModel):
    opportunity_id: Optional[str] = None
    session_id: Optional[str] = None
    answers: list[str]


class ApplicationCreate(BaseModel):
    opportunity_id: str
    status: ApplicationStatus = "exploring"
    next_step: str = ""


class ApplicationUpdate(BaseModel):
    status: Optional[ApplicationStatus] = None
    next_step: Optional[str] = None
    notes: Optional[str] = None
