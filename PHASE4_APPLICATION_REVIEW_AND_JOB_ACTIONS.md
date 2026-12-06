# Phase 4 – Application Review & Job Actions

## Implemented

- Added per-user `user_job_actions` persistence with a unique `(user_id, job_id)` constraint.
- Added shortlist toggle, dismiss, and restore APIs.
- Dismissed jobs are excluded from that user's jobs and matching results; shared job records are not deleted.
- Added a private **My Shortlist** sidebar page.
- Added Shortlist and Dismiss controls to job cards, plus an immediate Undo action after dismissal.
- Application review now contains editable tailored resume text, tailored professional summary, cover letter, and a four-item review checklist.
- Added `.txt` download actions for tailored resume and cover letter.
- Saving all checklist confirmations sets the draft to `ready_to_apply`; only then is the employer application link unlocked. JobPilot never submits the application.
- Added additive compatibility migration for existing `application_drafts` tables.

## API additions

- `GET /api/v1/jobs/shortlisted`
- `POST /api/v1/jobs/{job_id}/shortlist` – toggles the current user's shortlist state
- `POST /api/v1/jobs/{job_id}/dismiss` – dismisses for current user only
- `POST /api/v1/jobs/{job_id}/restore` – restores a dismissed job

## Install

Extract this ZIP over the existing project, preserving `.env` and the PostgreSQL volume, then rebuild the Docker services. No database reset is required; the API creates the new table and adds missing draft columns at startup.

## Verification

- Backend test suite: 16 passed.
- Python compilation: passed.
- TSX transpilation syntax check: passed.
- Full Vite/TypeScript build was not run because npm dependency installation timed out in the build environment. Run the Docker build locally to verify dependency-resolved frontend compilation.

## Known limitation

The tailored resume is currently editable plain text and downloadable as `.txt`. PDF/DOCX formatting/export is a separate enhancement. AI output must be checked for factual accuracy before use.
