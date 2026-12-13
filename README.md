# JobPilot AI

Multi-tenant SaaS for resume-based worldwide job discovery, matching and human-approved application preparation.

## Phase 1 MVP capabilities
- Email/password registration and login with JWT authentication.
- Per-user PDF resume upload and text extraction.
- Candidate profile extraction using a selectable LLM provider (local Qwen through Ollama by default, or LiteLLM), with deterministic fallback.
- Job listing ingestion API (manual/curated jobs; external source adapters are a next step).
- Explainable heuristic job matching with weighted score breakdown.
- Application cover-letter and tailored-summary drafts, always pending human review.
- React dashboard for account creation, resume upload and viewing matches.

## Quick start (Docker)
1. Install Ollama locally, pull your Qwen model, then copy `.env.example` to `.env`. Set a strong `JWT_SECRET` and the exact model name shown by `ollama list`.
2. Run `docker compose -f infrastructure/docker-compose.yml up --build`.
3. Open `http://localhost:5173` (dashboard), `http://localhost:8000/docs` (API docs).

## Local backend development
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Local frontend development
```bash
cd frontend
npm install
npm run dev
```
Set `VITE_API_URL=http://localhost:8000/api/v1` if needed.

## Add a job (authenticated)
Register/login via `/api/v1/auth/register` or `/api/v1/auth/login`, then POST `/api/v1/jobs` with a Bearer token and JSON:
```json
{"title":"Senior SDET - AI Platform","company":"Example Co","location":"Worldwide Remote","remote_type":"remote","description":"Python, Cypress, LLM evaluation, agentic workflows...","url":"https://example.com/careers/job-123","source":"company-careers","source_job_id":"job-123"}
```

## Important product/security notes
- Phase 1 does not scrape LinkedIn or bypass access controls. Job discovery adapters must use official APIs, permitted feeds, public company career pages or user-provided links, respecting source terms and robots/access restrictions.
- Matching scores are heuristic decision support, not a guarantee. Remote-country eligibility, sponsorship, salary and job freshness must be verified against the original listing before recommending an application.
- Resume text and profile data are sensitive personal data. This starter uses per-user ownership checks, but production requires encrypted storage, strict tenant isolation tests, retention/deletion controls, rate limiting, audit logs, secrets management, secure cookies/token lifecycle, malware scanning and privacy/legal review.
- JWT secret and database credentials in Compose are development-only. Replace before deployment.
- Application materials are drafts. No application is submitted automatically.

## Phase plan
See `docs/DEVELOPMENT_PLAN.md` and `docs/ARCHITECTURE.md`.

## LLM provider selection (Ollama or LiteLLM)

The application keeps both providers available. Select one in `.env` with `LLM_PROVIDER=ollama` or `LLM_PROVIDER=litellm`. Application services call the same `complete_json` interface, so switching providers does not require code changes.

### Ollama + Qwen (current development default)

Your installed model is `qwen3:8b`. Confirm it with `ollama list`, then set:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT_SECONDS=180
```

When using Docker Compose on Linux, the API container reaches host Ollama through `host.docker.internal:11434`; the Compose file configures this host mapping. Ensure Ollama is listening on an interface reachable from Docker. Do not expose the Ollama port to the public internet. For a backend running directly on the host, use `OLLAMA_BASE_URL=http://localhost:11434`.

### LiteLLM (retained for future use)

Set `LLM_PROVIDER=litellm` and configure the model/provider details:

```env
LLM_PROVIDER=litellm
LITELLM_MODEL=openai/gpt-4o-mini
LITELLM_API_KEY=your-provider-api-key
LITELLM_API_BASE=
LITELLM_TIMEOUT_SECONDS=120
```

For a LiteLLM proxy, set `LITELLM_API_BASE` to its OpenAI-compatible endpoint and `LITELLM_MODEL` to the model alias configured on that proxy. Keep API keys in `.env` or a secrets manager; never commit them.

### Linux Docker networking note

Ollama commonly binds to `127.0.0.1` by default. A backend running inside Docker cannot reach the host's loopback address. If Docker cannot connect, configure the Ollama service to listen on `0.0.0.0:11434` using `OLLAMA_HOST=0.0.0.0:11434`, restart Ollama, and keep port `11434` restricted by your host firewall to trusted local access. Do not expose it publicly. On a systemd-based Linux installation, create a service override with `sudo systemctl edit ollama`, add:

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
```

Then run `sudo systemctl daemon-reload && sudo systemctl restart ollama`.

## Live public job discovery (Phase 2 starter)

The dashboard's **Discover live jobs & match** action calls `POST /api/v1/jobs/discover` and currently integrates two public feeds:

- **Remote OK** (`https://remoteok.com/api`): remote listings. JobPilot keeps the original Remote OK URL and displays `Source: Remote OK` beside each listing, as its feed terms request.
- **Arbeitnow** (`https://www.arbeitnow.com/api/job-board-api`): regional and remote listings. JobPilot keeps the original listing URL and identifies Arbeitnow as the source.

The adapters ingest broad technology and engineering listings (software, data, platform, cloud, security, QA and related roles) and skip clearly non-technical listings. Which ingested jobs match a candidate is decided per resume by the matching service, using the resume's roles, skills and keywords, so a developer resume is no longer limited to a QA-only job pool. They normalize fields, retain source IDs, and upsert by `(source, source_job_id)` so repeated discovery runs do not create duplicate records. A source failure is reported separately and does not prevent results from another source being stored.

### Run discovery

1. Start/rebuild the stack:

   ```bash
   sudo docker compose -f infrastructure/docker-compose.yml up --build -d
   ```
2. Open `http://localhost:5173`, sign in and upload a PDF resume if you have not already.
3. Click **Discover live jobs & match**.
4. Open each original listing and verify that it is still active before applying.

You can also call the authenticated API directly:

```http
POST /api/v1/jobs/discover
Content-Type: application/json
Authorization: Bearer <access-token>

{"sources":["remoteok","arbeitnow"],"max_results":300}
```

### Important limitations

- These are initial public-feed connectors, not comprehensive worldwide coverage. They are mostly useful for remote listings and the regions represented by each source.
- Remote does **not** mean worldwide. `India eligibility` is shown as confirmed only when the feed explicitly says India or worldwide/anywhere. Otherwise it remains unknown.
- Visa sponsorship is `Yes` or `No` only when a source supplies an explicit value; otherwise it remains `Unknown`. No AI-generated guess is treated as fact.
- Listings can expire or change. JobPilot does not currently verify that an employer is still accepting applications; always check the original source page.
- Source attribution and original links are retained. Do not republish feed content to another job board or search engine without checking the source's current terms.
- The discovery endpoint fetches the first available feed page(s) only. Scheduled refresh, pagination, ATS/company career-page connectors and stronger location/visa verification are future work.
- Applications are never submitted automatically. JobPilot only prepares drafts for user review.

## Phase 3: preferences, workspace pages and scheduled discovery

- Sidebar pages are implemented: Overview, Discover jobs, My resumes, Applications, Search preferences and Search activity.
- Preferences are stored per user in PostgreSQL (`job_search_preferences`).
- Work arrangements, target locations, employment types, seniority, salary target, visa preference and unknown-eligibility handling are configurable.
- Daily, weekly and monthly schedules use the selected IANA timezone (default `Asia/Kolkata`).
- A lightweight background worker checks due user searches every 30 seconds. Searches run in the API process and are recorded in `search_runs`.
- Scheduled discovery uses Remote OK and Arbeitnow, then applies each user's preferences before generating matches.
- Application drafts remain review-only; the product does not submit applications automatically.

For a local single-instance development setup this in-process scheduler is suitable. Before running multiple API replicas in production, move scheduling to a single dedicated worker or shared scheduler with distributed locking to prevent duplicate runs.


## Application review and job management

- Each user can shortlist or dismiss a job without changing the shared job record.
- Dismissed jobs are hidden only from that user's discovery and matching results; the dashboard offers an Undo action immediately after dismissal.
- The My Shortlist page is private to the signed-in user.
- Preparing an application creates an editable package containing a tailored resume text, professional summary, cover letter, and review checklist.
- Saving all checklist confirmations changes the draft status to `ready_to_apply`; this does not submit the application. The user continues to the employer's own application page and submits there.
- The tailored resume is downloadable as `.txt`; PDF/DOCX export is a future enhancement.
