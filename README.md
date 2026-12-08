# Autonomous B2B Lead Research, ICP Qualification & Personalized Outreach Agent

## Architecture
```mermaid
flowchart TD
 A[URL + Offer + ICP] --> B[Gemini tool-calling loop]
 B --> C[Website fetch tool]
 C --> D[Technology audit tool]
 D --> E[Company news RSS tool]
 E --> F[Structured company dossier]
 F --> G[ICP score and pain points]
 G --> H[Email and LinkedIn drafts]
 H --> I[Pending human approval]
 I --> J[Edit, regenerate, approve or reject]
 J --> K[CSV and JSON export]
 B --> L[Tool execution traces]
 F --> M[(SQLite)]
 G --> M
 H --> M
```

## Setup (Windows PowerShell)
```powershell
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
Add `GEMINI_API_KEY` to `.env`, then:
```powershell
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 and API docs at http://127.0.0.1:8000/docs.

## Main capabilities
- Gemini function-calling loop with three explicit tools.
- Website homepage, /about, /services and /pricing fetch.
- Heuristic technology, analytics and chat-widget detection.
- Google News RSS headline discovery.
- Pydantic structured company dossier, ICP score and outreach.
- Fit scoring: industry 40, tech opportunity 35, growth signals 25.
- Cold email, 3-day follow-up, LinkedIn connection note and DM.
- Human review: edit, regenerate, approve/reject, export.
- SQLite storage for leads, agent runs and drafts.
- Dark dashboard, CSV and JSON export.

## API endpoints
GET /health · POST /api/research · GET /api/leads · GET /api/leads/{id} ·
PUT /api/leads/{id}/outreach · POST /api/leads/{id}/regenerate ·
PATCH /api/leads/{id}/approval · GET /api/export/{id}.json · GET /api/export.csv · POST /api/batch.

## Database
SQLite is the active database. `docs/schema.sql` is a Supabase/PostgreSQL schema template only; Supabase is not connected in this starter build.

## Limitations and production hardening
- Technology detection is heuristic and limited to HTML markers; JavaScript-rendered apps may be missed.
- RSS headlines are discovery signals, not independently verified company announcements.
- Website fetching is bounded and blocks many private/local targets, but production deployment needs stronger SSRF defenses, DNS pinning, redirect validation, rate limiting and authentication.
- Trace UI displays completed tool results; it is not token streaming.
- Batch CSV currently validates up to five URLs; it does not automatically run all of them.
- Approval does not send email or LinkedIn messages. It only updates state and permits export.
- Add authentication, monitoring, retry/backoff, tests and a deployed hosting environment before calling this production-ready.

Keep `.env` private. Never commit API keys.
