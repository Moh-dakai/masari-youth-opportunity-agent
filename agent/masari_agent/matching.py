"""Explainable eligibility + fit scoring for Masari."""
from __future__ import annotations

import re
from datetime import date

from .models import Match, Opportunity, StudentProfile

ALIASES: dict[str, set[str]] = {
    "aerospace": {"engineering", "stem", "space", "aerospace"},
    "aviation": {"aerospace", "engineering", "aviation"},
    "space": {"aerospace", "space", "stem"},
    "astronomy": {"physics", "space", "stem", "astronomy"},
    "physics": {"stem", "physics", "engineering"},
    "mathematics": {"stem", "mathematics"},
    "maths": {"stem", "mathematics"},
    "math": {"stem", "mathematics"},
    "chemistry": {"stem"},
    "biology": {"stem", "health"},
    "coding": {"computer_science", "engineering", "stem"},
    "programming": {"computer_science", "engineering", "stem"},
    "ai": {"computer_science", "engineering", "stem"},
    "robotics": {"engineering", "computer_science", "stem", "aerospace"},
    "mechanical": {"engineering"},
    "electrical": {"engineering"},
    "civil": {"engineering"},
    "energy": {"engineering", "sustainability", "stem"},
    "environment": {"sustainability"},
    "climate": {"sustainability"},
    "medicine": {"health", "medicine", "stem"},
    "medical": {"health", "medicine", "stem"},
    "nursing": {"health", "nursing"},
    "finance": {"business", "finance"},
    "entrepreneurship": {"business", "entrepreneurship"},
    "startup": {"business", "entrepreneurship"},
    "leadership": {"leadership"},
    "research": {"research", "stem"},
    "sustainability": {"sustainability", "engineering"},
}


def _tokens(*values: str) -> set[str]:
    out: set[str] = set()
    for value in values:
        for tok in re.findall(r"[a-z0-9]+", (value or "").lower()):
            if len(tok) <= 1:
                continue
            out.add(tok)
            out |= ALIASES.get(tok, set())
    return out


def _is_emirati(nationality: str) -> bool:
    n = (nationality or "").lower()
    return any(k in n for k in ("emirat", "uae", "united arab"))


def _education_ok(profile: StudentProfile, opp: Opportunity) -> bool:
    levels = opp.education_levels or ["any"]
    if "any" in levels or profile.education_level in levels:
        return True
    return False


def days_left(deadline: str, today: date | None = None) -> int:
    today = today or date.today()
    y, m, d = (int(x) for x in deadline.split("-"))
    return (date(y, m, d) - today).days


def score_opportunity(
    profile: StudentProfile,
    opp: Opportunity,
    today: date | None = None,
) -> Match:
    today = today or date.today()
    dl = days_left(opp.deadline, today)
    gaps: list[str] = []

    # ---- Eligibility ----
    nats = [n.lower() for n in opp.eligible_nationalities] or ["all"]
    nationality_ok = "all" in nats or ("uae" in nats and _is_emirati(profile.nationality))
    if not nationality_ok:
        gaps.append(f"Nationality requirement: {', '.join(opp.eligible_nationalities)}")
    if profile.age < opp.min_age:
        gaps.append(f"Minimum age is {opp.min_age} (you are {profile.age})")
    if opp.max_age is not None and profile.age > opp.max_age:
        gaps.append(f"Maximum age is {opp.max_age} (you are {profile.age})")
    if not _education_ok(profile, opp):
        gaps.append(
            f"Education level required: {', '.join(opp.education_levels)} (you are {profile.education_level})"
        )
    if dl < 0:
        gaps.append("Deadline has passed — plan for the next cycle")

    if gaps:
        eligibility = "ineligible"
    else:
        eligibility = "eligible"

    # ---- Fit dimensions (total 100) ----
    student_tokens = _tokens(
        *profile.interests, *profile.strengths, profile.goals, " ".join(profile.subjects.keys())
    )

    general = any(f.lower() in ("any", "all") for f in opp.fields)
    if general:
        field_fit = 20 if student_tokens else 12
        field_overlaps: set[str] = set()
    else:
        expanded_student = set(student_tokens)
        expanded_fields: set[str] = set()
        for f in opp.fields:
            expanded_fields |= _tokens(f)
            expanded_fields.add(f.lower())
        field_overlaps = expanded_student & expanded_fields
        if field_overlaps:
            field_fit = 35 if len(field_overlaps) >= 2 else 28
        else:
            field_fit = 0

    tag_tokens = _tokens(*opp.tags)
    tag_overlaps = tag_tokens & student_tokens
    interest_boost = 15 if len(tag_overlaps) >= 2 else (10 if tag_overlaps else 0)

    subject_scores = sorted((float(v) for v in profile.subjects.values()), reverse=True)
    if subject_scores:
        top3 = subject_scores[:3]
        avg = sum(top3) / len(top3)
    else:
        avg = 0.0
    if avg >= 90:
        academic = 20
    elif avg >= 85:
        academic = 16
    elif avg >= 80:
        academic = 12
    elif avg >= 70:
        academic = 8
    else:
        academic = 4

    goal_tokens = _tokens(profile.goals)
    opp_text_tokens = _tokens(opp.title, opp.description, " ".join(opp.tags), " ".join(opp.fields))
    goal_overlaps = goal_tokens & opp_text_tokens
    goal_fit = 10 if len(goal_overlaps) >= 2 else (6 if goal_overlaps else 0)

    if dl < 0:
        urgency = 0
    elif dl <= 14:
        urgency = 10
    elif dl <= 30:
        urgency = 8
    elif dl <= 60:
        urgency = 6
    elif dl <= 120:
        urgency = 4
    elif dl <= 240:
        urgency = 2
    else:
        urgency = 1

    if eligibility == "ineligible":
        competitiveness_fit = 0
    elif avg >= 88 and opp.competitiveness >= 4:
        competitiveness_fit = 10
    elif avg >= 80 and opp.competitiveness <= 3:
        competitiveness_fit = 9
    elif opp.competitiveness <= 2:
        competitiveness_fit = 8
    else:
        competitiveness_fit = 6

    dimensions = {
        "field_fit": field_fit,
        "interest_boost": interest_boost,
        "academic": academic,
        "goal_fit": goal_fit,
        "urgency": urgency,
        "competitiveness_fit": competitiveness_fit,
    }
    fit_score = 0 if eligibility == "ineligible" else min(100, sum(dimensions.values()))

    # ---- Human-readable reasons ----
    reasons: list[str] = []
    if general:
        reasons.append("Open to all fields — strong general fit")
    if field_overlaps:
        sample = ", ".join(sorted(field_overlaps)[:3])
        reasons.append(f"Matches your focus: {sample}")
    if tag_overlaps:
        sample = ", ".join(sorted(tag_overlaps)[:3])
        reasons.append(f"Aligned with your experience/interests: {sample}")
    if subject_scores:
        reasons.append(
            f"Academic fit: {avg:.0f}% average across your top subjects ({', '.join(profile.subjects.keys())})"
        )
    if goal_fit:
        reasons.append("Advances your stated goal: " + (profile.goals[:90] + ("…" if len(profile.goals) > 90 else "")))
    if eligibility == "eligible":
        reasons.append(f"You meet the core eligibility criteria (age {profile.age}, {profile.education_level.replace('_', ' ')})")
    if dl >= 0:
        if dl <= 14:
            reasons.append(f"Deadline in {dl} day(s) — act now")
        elif dl <= 60:
            reasons.append(f"Deadline in {dl} days — start preparing")
        else:
            reasons.append(f"Deadline in {dl} days — plan ahead")
    if opp.effort >= 4:
        reasons.append(f"High-effort application (effort {opp.effort}/5) — break it into steps")
    else:
        reasons.append(f"Manageable application (effort {opp.effort}/5)")

    return Match(
        opportunity_id=opp.id,
        title=opp.title,
        org=opp.org,
        type=opp.type,
        deadline=opp.deadline,
        days_left=dl,
        location=opp.location,
        benefits=opp.benefits,
        source_url=opp.source_url,
        verified=opp.verified,
        eligibility=eligibility,
        fit_score=fit_score,
        reasons=reasons[:6],
        gaps=gaps,
        dimensions=dimensions,
        tags=opp.tags,
        effort=opp.effort,
        competitiveness=opp.competitiveness,
    )
