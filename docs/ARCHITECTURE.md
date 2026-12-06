# JobPilot AI Architecture

## Architectural style
Start as a modular monolith with clear boundaries. This avoids premature microservices while keeping services extractable later.

## Phase 1 request flow
1. User registers or signs in; API issues a JWT.
2. User uploads a PDF. The resume service extracts text and creates a structured candidate profile.
3. Job ingestion API stores curated job listings with source identifiers for deduplication.
4. Matching service compares the selected resume profile to active jobs and persists score breakdowns.
5. Application preparation service generates a tailored summary and cover-letter draft using the configured LLM provider (Ollama or LiteLLM); every draft remains `pending_review`.

## Planned agent graph
- Resume Intelligence: extract structured candidate profile.
- Job Discovery: invoke source adapters and normalize job records.
- Job Analysis: extract skills, seniority, responsibilities, location, work authorization, sponsorship and compensation requirements.
- Matching & Ranking: combine deterministic eligibility gates with explainable weighted scoring; use an LLM for qualitative explanation only.
- Verification: confirm source URL, freshness, location eligibility and duplicate status.
- Application Preparation: create truthful, resume-grounded drafts.
- Reporting: summarize ranked opportunities and application pipeline.

## Important design constraints
- Tenant identity comes from the authenticated principal, never from request-supplied user IDs.
- Every resume, match and application query must be scoped to the current user.
- Job records are shared catalog data; user-specific matches and application drafts are tenant-owned.
- Do not treat LLM output as trusted. Validate structured outputs and never allow an agent to submit applications or disclose personal data without explicit user approval.
- Hard eligibility gates (e.g. role explicitly excludes applicant country) override semantic match scores.
- Store source URL, source ID, first-seen and last-verified timestamps when discovery adapters are added.

## LLM provider abstraction
- `LLM_PROVIDER=ollama` selects the local Ollama `/api/chat` integration (default: `qwen3:8b`).
- `LLM_PROVIDER=litellm` selects LiteLLM `acompletion`, supporting provider models or a LiteLLM proxy.
- All application services use the provider-neutral `complete_json` function. Provider failures return `None`, allowing existing deterministic fallbacks.
