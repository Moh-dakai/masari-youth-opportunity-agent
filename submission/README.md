# Masari (مساري) — Hackathon Submission Pack

**Hackathon:** Buildsoon AI Agent Hackathon / UAE AI Agents Championship  
**Category:** Best Youth AI Agent (lead applicant under 21)  
**Deadline:** 08 Jan 2027, 00:59

## Ready-to-Submit Links

| Field | Value |
|---|---|
| **Live Prototype URL (Web)** | https://masari-web-two.vercel.app |
| **Live Backend API / Docs** | https://masari-agent-c42y.onrender.com/docs |
| **Public GitHub Repo** | https://github.com/Moh-dakai/masari-youth-opportunity-agent |
| **Pitch Deck (PDF)** | `submission/Masari-Pitch-Deck.pdf` (10 slides, 16:9 widescreen, includes live screenshots) |
| **Demo Video Recording** | `submission/Masari-Demo-Walkthrough.webm` (automated live walkthrough of all 8 hero-flow steps) + `submission/demo-script.md` |

## What Was Verified Live
- **Frontend + API Proxy:** `GET https://masari-web-two.vercel.app` (`200 OK`) and `GET /api/health` (`{"status":"ok","app":"masari","opportunities":26,"llm_enabled":false}`)
- **End-to-End Browser Flow (Playwright):** Mariam Overview → Ask Masari (`discover` tool trace) → Opportunities → Roadmap task toggle → Essay Coach draft → 5-question Mock Interview evaluation (`29/50`) → Tracker → New student profile (Yousef Hassan)
- **Backend Tests & Evals:** `uv run pytest -q` (19/19 passed), `evals/run_evals.py` (13/13 profiles passed, 100% top-3 relevance)

## Remaining Manual Form Items (Only You Can Do)
1. **Host the demo video** (upload `submission/Masari-Demo-Walkthrough.webm` to YouTube/Loom/Google Drive, or record with voiceover using `submission/demo-script.md`), then paste that URL into `README.md` and the submission form.
2. **Submit on the hackathon portal** with:
   - Working prototype URL (`https://masari-web-two.vercel.app`)
   - Public repo URL (`https://github.com/Moh-dakai/masari-youth-opportunity-agent`)
   - Pitch deck (`submission/Masari-Pitch-Deck.pdf`)
   - Hosted demo video URL
   - Lead applicant details proving under-21 eligibility for the Youth category.
3. *(Tip)* Open https://masari-web-two.vercel.app/api/health once before finalist judging so Render's free instance is warm.
