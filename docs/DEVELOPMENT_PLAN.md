# Development Plan

## Phase 1 — MVP foundation
- [x] FastAPI backend and React dashboard scaffold
- [x] Multi-user registration/login foundation
- [x] PDF resume parsing and profile extraction
- [x] Ollama local-model integration
- [x] Job ingestion API and deduplication key
- [x] Explainable initial matching service
- [x] Application draft generation with human approval status
- [ ] Alembic migrations and production-grade auth hardening
- [ ] Tenant-isolation, API and frontend tests
- [ ] Real job-source adapters and source verification

## Phase 2 — Job discovery and agent workflow
- Add source adapters for permitted APIs, RSS feeds, public company career pages and user-submitted URLs.
- Normalize job records and persist provenance/freshness metadata.
- Add LangGraph workflow with bounded retries, typed state and human checkpoints.
- Extract explicit remote-country eligibility, relocation and sponsorship fields.
- Add user-configurable preferences and exclusion lists.

## Phase 3 — SaaS readiness
- Add organizations/workspaces, roles and subscription/billing boundaries if needed.
- Add encrypted object storage for resumes, retention/deletion and export.
- Add Redis/Celery for scheduled searches and notifications.
- Add audit events, rate limits, observability and cost controls.
- Add pgvector only when semantic retrieval provides measurable value.

## Phase 4 — AI Quality Engineering
- Build a golden dataset of resumes and job descriptions with human-reviewed expected matches.
- Evaluate extraction accuracy, ranking precision/recall, eligibility accuracy and hallucination rate.
- Add prompt/model regression tests, tool-call tests, adversarial prompt-injection tests and cost/latency budgets.

## Phase 2: public job discovery foundation

- [x] Add Remote OK and Arbeitnow public-feed adapters.
- [x] Filter QA/SDET/automation/quality-engineering roles.
- [x] Normalize core fields and preserve source attribution/original URLs.
- [x] Upsert by source + source job ID to avoid duplicate records.
- [x] Expose authenticated `POST /api/v1/jobs/discover` endpoint.
- [x] Add dashboard discovery-and-match action.
- [x] Display explicit/unknown India eligibility and visa sponsorship separately.
- [ ] Add paginated incremental ingestion and scheduled refresh.
- [ ] Add Greenhouse/Lever company ATS integrations for selected employers.
- [ ] Add evidence-backed JD parsing and verification of India hiring / relocation / sponsorship.
- [ ] Add source freshness, expiry detection and stale-listing cleanup.

The first two feed connectors are a starting point, not an exhaustive worldwide job index. Unknown eligibility must remain unknown until a job post or employer source explicitly supports a conclusion.
