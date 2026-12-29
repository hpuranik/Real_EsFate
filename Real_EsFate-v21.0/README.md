# Urban Intelligence — Real_EsFate v21.1

Additive implementation on the `urban-intelligence-v21` branch. The existing `Real_EsFate-v19.1` directory remains unchanged.

## What changed in v21.1
- Census ACS 5-year tract estimates are retrieved on demand when a user selects a Pittsburgh tract.
- Successful ACS responses are persisted in a dedicated `context_observations` table and exposed by `GET /v1/context/{geography_id}`.
- Six descriptive measures are shown: population, median household income, median gross rent, median home value, owner-occupied units, and renter-occupied units.
- Repeated ingestion upserts the same source-period-indicator rows rather than duplicating them.
- ACS context is intentionally separate from scored indicators. It does not create artificial growth rates or opportunity scores.
- Census unavailable-value sentinels are treated as missing.
- API requires a known 11-digit Allegheny County tract present in the configured boundary GeoJSON.

## Important analytical limitation
ACS 5-year tract estimates are pooled multi-year estimates. A single current estimate is a descriptive level, not an annual trend. It cannot by itself establish rent growth, income momentum, appreciation, displacement, or a forecast. The score card may therefore continue to say that scored indicators are insufficient even after the Census context panel displays live values. This is intentional.

## Engineering truth
- Backend provides versioned APIs, source status, separate provisional assessments, deterministic Monte Carlo simulation, naive-drift forecast gating, evaluation diagnostics, and protected admin diagnostics.
- Census adapter is implemented and performs an on-demand provider request; actual connectivity depends on the runtime network and Census API availability.
- HMDA and Pittsburgh permits are not integrated.
- Forecast requests currently return insufficient data because no historical panel is loaded.
- Monte Carlo is a conditional assumption simulator, not a probability-of-profit model.
- Catalysts and parcel-level land scoring are not implemented.

## Requirements
Python 3.11+, Node.js 18+, PostgreSQL 15+ with PostGIS for production. SQLite is supported for local development. Mapbox public token is required for the interactive map.

## Backend
```bash
cd Real_EsFate-v21.0/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
API docs: http://localhost:8000/docs

## Frontend
```bash
cd Real_EsFate-v21.0/frontend
cp .env.example .env.local
# Set NEXT_PUBLIC_MAPBOX_TOKEN and NEXT_PUBLIC_API_URL
npm install
npm run dev
```
Open http://localhost:3000. Select a tract; ACS context ingestion runs automatically if no stored ACS observations exist.

## Database
For local SQLite, SQLAlchemy creates the tables on backend startup. For PostgreSQL, configure `DATABASE_URL` and apply the SQL migrations in order:
1. `backend/db/migrations/001_initial.sql`
2. `backend/db/migrations/002_context_observations.sql`

Example:
```
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME
```
Set exact production origins in `CORS_ORIGINS`; keep `ADMIN_API_TOKEN` secret.

## Useful endpoints
- `GET /health`
- `GET /v1/geographies`
- `GET /v1/data-sources`
- `GET /v1/context/{11-digit-tract-geoid}`
- `POST /v1/ingestion/acs/{11-digit-tract-geoid}`
- `GET /v1/assessments/{11-digit-tract-geoid}`
- `GET /v1/admin/data-status` (Bearer token required)

## Tests
```bash
cd backend
pip install -r requirements.txt
pytest -q
```
Unit tests are not a live provider contract test. No live Census response, browser test, production database migration, security certification, or predictive model validation is claimed by this delivery.

## Known limitations
No verified HMDA/permit integrations, scheduled ingestion, catalyst feeds, parcel intelligence, historical panel ingestion, fully implemented identity provider, production monitoring/backups, or legal/fair-housing review. ACS margin-of-error fields are not yet displayed. See `TRACEABILITY.md`.
