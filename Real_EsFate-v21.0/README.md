# Urban Intelligence — Real_EsFate v21.0

Additive prototype based on the Master Product Specification. The existing `Real_EsFate-v19.1` directory is preserved unchanged.

## Engineering truth
- Backend provides versioned APIs, source status, separate provisional assessments, deterministic simulation, naive-drift forecast gating, evaluation diagnostics, and protected admin diagnostics.
- Census ACS 5-year adapter makes an on-demand public API request; it has not been live-contract-tested in this delivery.
- HMDA and Pittsburgh permits are marked unverified in v21 and are not represented as live.
- Forecast requests currently return insufficient data because no historical panel is loaded into the v21 store.
- Monte Carlo is a conditional assumption simulator, not a probability-of-profit model.
- Catalysts and parcel-level land scoring are not implemented and are not simulated.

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
Open http://localhost:3000.

## Production database
Create PostgreSQL with PostGIS and apply `backend/db/migrations/001_initial.sql`. Set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME`. Set exact production origins in `CORS_ORIGINS`; keep `ADMIN_API_TOKEN` secret.

## Tests
```bash
cd backend
pip install -r requirements.txt
pytest -q
```
Tests are deterministic unit tests only; they do not prove live provider connectivity, model validity, security certification, or production readiness.

## Known limitations
See CHANGELOG.md and TRACEABILITY.md. SQLAlchemy runtime tables are relational; PostGIS migration is provided but runtime geometry ingestion/querying is not wired. No scheduled ingestion worker, complete identity provider, catalyst provider, verified parcel data, historical panel ingestion, production monitoring/backups, or legal/fair-housing review is included yet.
