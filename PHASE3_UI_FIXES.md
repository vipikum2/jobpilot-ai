# Phase 3 UI fixes

## Changes
- Search Preferences now appears above Discover jobs in the sidebar.
- Preference checkboxes use a consistent two-column grid with left-aligned labels and controls; the layout collapses to one column on narrow screens.
- Application drafts can be fetched individually, reviewed, edited, and saved.
- Draft list entries include the job title and company name.
- Saving a draft only updates the prepared text. It does not submit an application.

## API changes
- `GET /api/v1/applications/{draft_id}` returns the draft plus job metadata.
- `PATCH /api/v1/applications/{draft_id}` updates `tailored_summary` and `cover_letter` for the authenticated owner only.

## Verification
- Backend Python compilation passed.
- Backend tests: 15 passed.
- SQLAlchemy model mappings validated.
- Frontend production build was not run in this environment because npm dependencies could not be installed before the environment timeout. Run the Docker Compose build on the development machine to validate the frontend bundle.
