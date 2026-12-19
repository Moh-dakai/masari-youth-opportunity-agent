# Masari (مساري) — Youth Opportunity Agent

**Hackathon:** Buildsoon AI Agent Hackathon / UAE AI Agents Championship
**Category:** Best Youth AI Agent (Top Youth-Led Venture) — lead applicant must be under 21 at registration
**Deadline:** 08 Jan 2027, 00:59
**Submission:** Working prototype + pitch deck + demo video. Finalists present a fully functional agent live.
**Public Repo:** https://github.com/Moh-dakai/masari-youth-opportunity-agent
**Live Web App (Vercel):** https://masari-web-two.vercel.app
**Live Agent API (Render):** https://masari-agent-c42y.onrender.com ([Health](https://masari-agent-c42y.onrender.com/api/health) · [API Docs](https://masari-agent-c42y.onrender.com/docs))
**Pitch Deck:** [`submission/Masari-Pitch-Deck.pdf`](submission/Masari-Pitch-Deck.pdf)
**Demo Walkthrough & Script:** [`submission/Masari-Demo-Walkthrough.webm`](submission/Masari-Demo-Walkthrough.webm) · [`submission/demo-script.md`](submission/demo-script.md) · [`submission/README.md`](submission/README.md)

---

## 1. One-liner
An AI agent that finds the right scholarships, internships and competitions for UAE students, builds their personal roadmap, coaches their applications, and tracks every deadline — from the student's own story.

## 2. The problem (Identify)
- UAE high-school and university students face a fragmented opportunity landscape: scholarships, internships, competitions, admissions — spread across ministries, universities, foundations and sponsors, in mixed Arabic/English, with inconsistent deadlines.
- School counselling is uneven and mostly English-first. Generic AI gives shallow, often hallucinated advice and does nothing with the student's actual profile.
- Result: capable youth — especially first-generation and Arabic-first students — miss life-changing opportunities purely because of information and process friction.

**Who is affected:** 16–22 year old students in the UAE (Emirati and resident), their parents, and school career counsellors.
**Desired outcome:** Every student gets a personalised, verified pipeline of opportunities and submits stronger applications on time, with an agent doing the legwork.

## 3. The agent (Build)
Not a chatbot. A proactive agent with a profile, memory, tools and a loop.

| Stage | What the agent does | Tools |
|---|---|---|
| **Perceive** | Structured intake + uploads (grade report, CV, certificates); builds a student profile (grades, subjects, languages, interests, goals, constraints, portfolio) | profile parser, OCR, chat intake |
| **Discover** | Periodically scrapes/ingests only verified official sources (universities, ministries, foundations, comp sites, MOHESR, EDAAD-type pages) into an opportunity index | source crawler, verifier, dedupe |
| **Reason / Plan** | Scores each opportunity on fit vs profile, selectivity, effort and deadline; produces a 6-month roadmap of weekly milestones | fit scorer, eligibility checker, planner |
| **Act** | Sends WhatsApp/Telegram nudges; auto-fills application forms (metadata: name, school, grades); drafts essay v1 *from the student's own story* with coaching feedback; runs voice mock interviews; saves files; sets reminders; tracks status | WhatsApp/Telegram sender, PDF/doc generator, form-filler, voice interview engine, reminder scheduler, tracker DB |
| **Memory** | Persists profile, application history, feedback, deadlines; reflects on what worked | Postgres/SQLite + vector store for official docs |

**Guardrails**
- Verified sources only; every opportunity cites a source URL and last-checked date. Never invent scholarships.
- Essay feature is explicit **coaching/drafts** based on the student's inputs — integrity policy shown in-app.
- Minors' data: explicit consent, data minimisation, encrypted at rest, easy delete/export.
- Human handoff: if uncertain eligibility, flag "verify with counsellor" rather than guessing.

## 4. Hero demo (90 seconds)
**Persona:** Mariam, 17, Emirati, strong maths, wants aerospace engineering, is willing to go abroad, needs funding.

1. Mariam completes a 60-second intake (chat + photo of grade report) in Arabic.
2. Agent shows profile summary and starts discovery.
3. Agent surfaces 3 scholarships + 1 internship + 1 competition, each with fit %, deadline, verified source link and required documents.
4. Agent generates a 6-month roadmap with concrete weekly actions.
5. Agent drafts Mariam's personal statement v1 from her story, highlights 3 weak spots to improve.
6. Agent runs a 90-second voice mock interview and gives feedback.
7. Agent schedules the next check-in and sends a WhatsApp reminder with the deadline calendar.

**Money moment:** It doesn't just list opportunities — it turns a vague dream into a drafted application and a scheduled plan in minutes.

## 5. MVP scope (21 days)

**In scope (must work live):**
- Web app (Next.js) + Telegram bot (fastest to demo; WhatsApp Cloud API only if sandbox approved in time).
- Student onboarding + profile + document upload parse.
- Curated, verified opportunity dataset of 20–30 real opportunities (start with UAE/MENA + 2–3 international), stored locally with source URLs; a refresh script that checks live pages.
- Fit scoring + eligibility checks (rule-based + LLM reasoning, explainable).
- Roadmap generator with calendar/task view.
- Essay drafting/coaching from structured story inputs.
- Voice mock interview: browser Web Speech API or Whisper STT + TTS, 5 school/University questions, scored rubric feedback.
- Tracker with statuses and reminders (cron + Telegram/WhatsApp message or email).
- Simple counsellor view (read-only student progress) — differentiate for schools.
- Auth, data deletion, privacy page.

**Out of scope for v1:**
- Real auto-submission into university portals (use prefilled downloads + checklists; integrations impossible/unreliable in 21 days).
- Full Arabic dialect voice UX (English + Modern Standard Arabic text first; Arabic intake via text, voice if time allows).
- Payments (pilot schools free).

## 6. Architecture (suggested)
- **Frontend:** Next.js (App Router, TypeScript) + Tailwind; Arabic/English toggle; dashboard, profile, opportunities, roadmap, applications, mock interview.
- **Backend:** Python FastAPI.
- **Agent:** LangGraph (or OpenAI Agents SDK) state machine: `intake -> profile -> discover -> score -> plan -> draft -> interview -> track`. Tools as typed functions. Structured JSON outputs validated with Pydantic.
- **LLM:** managed API via env key; temperature low for scoring, higher for drafting. Prompt templates versioned in repo.
- **Data:** Postgres (Neon/Supabase) or SQLite for MVP; `pgvector` for verified opportunity docs; object storage for uploads (encrypted, signed URLs).
- **Messaging:** Telegram Bot API first (zero approval friction), WhatsApp Cloud API if available.
- **Reminders:** scheduler (APScheduler/cron) + message sender.
- **Observability/evals:** every run logs tool calls + latency; `evals/` with 15 synthetic student profiles and expected top opportunities; demo mode uses cached index for reliability with live refresh shown in a separate admin step.

## 7. Validation plan (Validate)
- Recruit 10–15 real students (schools, family, student groups, X/LinkedIn) + 2 counsellors.
- Run the hero flow with 5 of them; collect: time-to-first-plan, perceived usefulness (1–10), would-use-again, applications started.
- Measure agent quality on 15-persona eval set: top-3 opportunity relevance, citation validity, roadmap feasibility.
- Log metrics for the deck: e.g., "12 students, 38 matched opportunities, 9 essay drafts, 6 mock interviews in 10 days."

## 8. Business model
- **Students:** free.
- **Schools / career counsellors:** SaaS per student per year (dashboard, cohort analytics, roadmap templates).
- **Foundations / sponsors:** sponsored opportunity listings and verified pipeline reporting.
- **Long-term:** MENA expansion; Arabic-first differentiation.
- **KPI story:** applications completed, deadlines met, offers received, counsellor hours saved.

## 9. Why Masari wins
- Fits the **Youth** award perfectly: authentic founder story, under-21 lead, youth-led team requirement.
- Genuinely agentic: proactive discovery, planning, tool use, content generation, voice interaction, follow-through.
- Localised for UAE/MENA with bilingual support and verified local sources.
- Feasible as a reliable live demo in 21 days; real students can validate quickly.
- Clear social impact and credible school-funded business model.

## 10. Risks & mitigations
| Risk | Mitigation |
|---|---|
| Hallucinated opportunities/dates | Verified local index with source URLs; LLM only ranks/explains from index; citation check in eval |
| Essay integrity concerns | Position as coaching + student-owned drafts; show outline-first workflow |
| Minors' data privacy | Consent, encrypt, minimal PII, delete/export, privacy page in deck |
| Live demo failure | Deterministic seeded demo student + cached index; record backup video; also show live refresh |
| Youth eligibility | Confirm lead applicant is under 21 at registration; if not, enter under Personal/Societal instead or adjust team lead |
| Arabic quality | MSA + English v1; native-speaker review of all Arabic strings |

## 11. 21-day sprint
- **Days 1–3:** Repo scaffold, agent graph, schema, verified opportunity dataset v1 (20–30 items), eval set.
- **Days 4–9:** Backend tools (profile parse, scoring, planner, essay coach, form filler), Next.js dashboard core.
- **Days 10–13:** Mock interview, notifications, tracker, Arabic toggle, auth/privacy.
- **Days 14–16:** Real-student tests, fix issues, collect metrics.
- **Days 17–18:** Pitch deck (Identify / Build / Validate / Business), 90-second demo video.
- **Days 19–21:** Live-demo rehearsal, backup recording, submit before 08 Jan 00:59.

## 12. Pitch deck outline
1. Hook: Mariam's missed scholarship.
2. Problem + who (local stats + user quotes).
3. Insight: the gap is process, not talent.
4. Meet Masari: agent loop (Perceive → Discover → Plan → Act → Track).
5. Live demo highlights (screens/video).
6. Under the hood: architecture, verified-sources guardrail, privacy.
7. Validation: real students, metrics, quotes.
8. Business model + go-to-market (schools, counsellors, sponsors).
9. Roadmap + team story (youth-led).
10. Ask: USD 150K grant → pilot with 5 schools, 500 students in 6 months.

---

## 13. Working MVP — run it

Built in this folder:

```
masari/
  agent/   FastAPI + SQLite AI agent backend (Python, uv)
  web/     Next.js 16 + React 19 + Tailwind v4 frontend
```

### 1. Backend (port 8000)

```powershell
cd agent
uv sync
uv run python -m masari_agent
```

- DB: `agent/masari.db` (SQLite, auto-created). Re-seeds the 26-opportunity demo index + demo student on startup.
- Tests: `uv run pytest -q` (19 tests: scoring, eligibility gaps, edge cases, deadlines, roadmap/reminders, essay coach, interview, agent chat intents, API E2E, API flows, eval harness).
- Interactive API docs: http://127.0.0.1:8000/docs

### 2. Frontend (port 3000 — or pass `-p 3001` if occupied)

```powershell
cd web
npm install
npm run dev
```

Open http://localhost:3000. `/api/*` is rewritten to `MASARI_API_URL` (default `http://127.0.0.1:8000`).

### 3. What works end-to-end

- **Overview** — readiness score, stats, top matches, roadmap preview, next deadlines, applications.
- **Opportunities** — 8 ranked matches with 6-dimension fit breakdown, eligibility gaps, source links, demo-index disclaimer, track/draft/interview actions.
- **Roadmap** — 4 target opportunities, 21 tasks across 4 phases, check-off with progress, reminders.
- **Essay Coach** — picks an opportunity, uses the student's own story, returns a draft + rubric feedback (word count, structure, evidence, specificity, originality). Coaching-only integrity notice.
- **Interview** — starts a 5-question mixer (general/scholarship/internship/admission), evaluates each answer with score, feedback and stronger sample; ends with band + total.
- **Tracker** — add application, advance status (exploring → in_progress → submitted → interview → offer), next steps, reminders check-off.
- **Agent Chat** — natural language intents (discover, roadmap, essay, interview, tracker, help, profile update) with visible tool-call trace; refresh keeps dashboard in sync.
- **New Profile** — create a second student (or "Try a sample profile" = Yousef, 16, CS/robotics) → auto-discovery + roadmap; switch by reloading for demo.

### 4. Demo data & guardrails

- The 26 opportunities in `agent/masari_agent/seed.py` are a **curated demo index** — names, dates, amounts and eligibility must be verified against each official source before public use; the UI marks every card "Seed — verify on source" and links out.
- Scoring is deterministic offline: field/interest fit 50%, academic 20%, goal 10%, urgency 10%, competitiveness 10%, with hard eligibility gates (age, education level, nationality/emirate).
- **Optional LLM upgrade:** set `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` in `agent/.env` (see `.env.example`). Essay drafting, roadmap rationales and chat replies then use the LLM with deterministic fallback. Chat intent routing, scoring, eligibility, deadlines and reminders stay deterministic.
- Essay output is coaching/drafting help from the student's inputs — not ghostwritten claims; shown in-app.

### 5. API surface

`GET /api/health` · `GET /api/opportunities` · `GET/POST /api/students` · `GET /api/students/demo` · `GET/PUT /api/students/{id}` ·
`GET /api/students/{id}/dashboard` · `POST /api/students/{id}/discover` · `GET /api/students/{id}/matches` ·
`GET/POST /api/students/{id}/roadmap` · `POST /api/students/{id}/roadmap/toggle` · `POST /api/students/{id}/essay` ·
`POST /api/students/{id}/interview/start|evaluate` · `GET/POST /api/students/{id}/applications` · `PATCH /api/applications/{app_id}` ·
`GET /api/students/{id}/reminders` · `POST /api/students/{id}/reminders/{rid}/done` · `POST /api/agent/chat`

### 6. Hero demo path (90 seconds)

1. Open app as Mariam → Overview shows readiness + top picks.
2. Agent Chat → "Find opportunities for me" → shows fit-scored matches.
3. Opportunities → open a scholarship → **Draft essay** → generate → feedback.
4. **Mock interview** on an internship → answer 5 questions → score band.
5. **Track** → status moves through pipeline; reminders update on Roadmap.
6. Header **New profile** → "Try a sample profile" → create → Yousef gets his own matches + roadmap.

### 7. QA hardening & offline eval harness

**Backend tests:** `cd agent; uv run pytest -q` — **19 passing** (9 original + 10 added in `tests/test_api_flows.py` and `tests/test_evals.py`). Added coverage for:

- `POST /api/students/{id}/applications` + `PATCH /api/applications/{app_id}` (including duplicate re-add preservation and 404s),
- roadmap toggle via API (including unknown task → 404) and reminder completion (`include_done`),
- `PUT /api/students/{id}` invalidating stale matches and re-discovering against the updated profile,
- create → discover → roadmap → dashboard flow,
- unknown student/opportunity → 404 across student-scoped endpoints,
- matching edge cases (nationality, max age, education mismatch, passed deadline),
- agent chat intents `tracker` / `help` / unknown fallback / missing student.

**Offline eval harness:** `agent/evals/run_evals.py`

```powershell
cd agent
uv run python -m evals.run_evals
# or
uv run python evals/run_evals.py
```

- Deterministic, no network, no LLM: uses a throwaway temp SQLite DB (`MASARI_DB`) that is deleted on exit (demo DB untouched) and forces `LLM_API_KEY`/`OPENAI_API_KEY` empty so the deterministic fallback always runs.
- 13 synthetic profiles: Emirati aerospace, Egyptian medicine (needs funding), Indian CS, female law/public policy, low-income high achiever, Grade 9 (age 14), undergrad finance/entrepreneurship, postgrad public health, arts/design, Sharjah/Ras Al Khaimah, a deliberately ineligible profile (age 31 → 0 eligible), an all-rounder, and an Emirati engineering undergrad.
- Per profile it runs `create_student → discover → build_roadmap → essay_coach → start_interview → evaluate_interview` and checks: match counts, top-3 relevance heuristic, official `source_url` + reasons + fit score range + descending sort, no ineligible candidate with positive fit or missing gaps, roadmap ≥ 8 tasks referencing eligible targets with valid title/phase/due/category, non-empty essay draft + feedback (word count/strengths/improvements), 5 interview questions and an in-range evaluation.
- Exits `1` if any hard check fails. Optional pytest wrapper: `tests/test_evals.py`.

**Last recorded run (2026-12-18):**

```text
PROFILES 13 | PASS 13 | FAIL 0 | eligible matches 84 | mean fit 83.2
Top-3 relevance 100% (34/34) | roadmap tasks 236 | essay words 2929 | interview avg 56%
```

**Notable fixes from QA review:**

- `find_opportunity_by_text` now also scores organisation names (ignoring generic words like "University"), so "Track the Khalifa University scholarship" resolves to `khalifa-merit` instead of the first generic scholarship.
- Duplicate application creation no longer duplicates rows or resets an advanced status/`next_step` back to defaults.
- `PUT /api/students/{id}` preserves `created_at` and invalidates derived matches/roadmap/roadmap-reminders so stale eligibility is never shown after a profile edit.
- Toggling an unknown roadmap task now returns 404 (previously returned the unchanged roadmap with 200).
- `GET .../matches`, `.../applications` and `.../reminders` now return 404 for unknown students.
- Removed a dead unreachable scoring branch in `matching.py`.

**Remaining caveats:** the 26-opportunity index is still a curated demo seed (verify dates/eligibility on official sources); the index has no dedicated law/public-policy or arts opportunities yet, so niche profiles rely on broad/`any`-field matches; live smoke tests were run on backend `:8000` and built frontend `:3300` (health + proxied `/api/health` + demo student OK).
