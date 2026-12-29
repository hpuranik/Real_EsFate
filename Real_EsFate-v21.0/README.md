# Urban Intelligence — Real_EsFate v21.3

## Purpose of this release

Frontend runtime: Next.js 16.5.3 with React 19.3.1 (patched active-LTS line as of this release). CI runs dependency audit, TypeScript checks, and production build.

The implementation directory intentionally remains named Real_EsFate-v21.0 so existing Codespaces paths and local environment files remain stable; the active release branch and API version are v21.3. Do not rename the directory as part of this update.

v21.3 formalizes a parcel-first, multiscale geography model. Individual tax parcels are the finest property-level objects; Census block groups are the primary small-area statistical context; Census tracts provide broader and longitudinal context. Census blocks are not treated as the universal unit and are not required for the current MVP.

## Spatial hierarchy

| Level | What it represents | v21.2 behavior |
|---|---|---|
| Parcel | Primary property-level object | County parcel polygons load by map viewport at zoom 15+; click exposes parcel PIN; property records can be looked up by 16-character alphanumeric parcel ID |
| Building / address | Structure or address point | Mapbox basemap supplies visual building/street context; separate authoritative building/address datasets are not yet ingested |
| Street | Street network and names | Official Allegheny County centerlines and names load by viewport at zoom 13+; Mapbox basemap remains underneath |
| Census block | Optional decennial population/housing context | Not required for the current MVP; add only for a justified use case |
| Census block group | Primary small-area statistical context | 214 configured Pittsburgh block-group geometries; selected metric choropleth uses actual stored ACS estimates; never treated as parcel facts |
| Census tract | Larger demographic context | Existing configured tract geometry and context |
| Neighborhood / city | Planning and reporting context | Future roll-up layer |

The 214 block-group geometries are the currently configured local coverage, not a claim of complete coverage across the whole city. Parcel boundaries are separately sourced and loaded by viewport. Missing geography remains visibly missing. Area-level ACS statistics are never downscaled into parcel-specific facts.

## Implemented in code

- GET /v1/geographies?level=tract|block_group serves the configured spatial layers.
- POST /v1/ingestion/acs-batch/block-groups retrieves county-wide ACS block-group rows in one Census request, then persists only the configured Pittsburgh block groups.
- POST /v1/ingestion/acs/{geography_id} retrieves one tract or block group on demand.
- ACS estimates retain their published margins of error in context metadata.
- GET /v1/map/geographies?level=block_group&metric=... joins persisted observations to geometry and returns coverage metadata.
- The map renders tract context at broad scale, block-group statistical context at closer zoom, official county street centerlines and labels at zoom 13+, and individual county parcel polygons at zoom 15+.
- GET /v1/streets/geojson?bbox=west,south,east,north queries official street centerlines for the current viewport.
- GET /v1/parcels/geojson?bbox=west,south,east,north queries only the current viewport, with a 1,000-feature response cap.
- GET /v1/parcels/{16-character alphanumeric-id} calls the WPRDC Property API and stores an immutable raw response snapshot; GET /v1/parcels/{16-character alphanumeric-id}/history lists prior retrievals.
- The investor view includes an explicitly assumption-driven gross-rent / illustrative NOI calculator; it is not a forecast or valuation.
- Resident, planner, and researcher views explain what the current evidence does and does not support.
- Forecast endpoint reads only live time-series indicator observations. It deliberately excludes ACS 5-year context estimates because adjacent five-year releases overlap and should not be treated as independent annual observations.

## Data sources and limitations

### ACS

Current configured release: 2024 ACS 5-Year Estimates. As of December 29, 2026, the Census Bureau has scheduled the 2021–2025 ACS 5-year release for January 21, 2027. The 2024 release is therefore the latest available 5-year product at this point in time.

- https://www.census.gov/data/developers/data-sets/acs-5year.html
- https://www.census.gov/newsroom/press-releases/2026/acs-5-year-release-date.html

ACS is pooled over five years. It is useful for small-area context, but not a parcel measurement, a current-month reading, or an independent annual observation. Margins of error are retained and should be surfaced when comparing small geographies.

### Parcel geometry and property records

- https://gisdata.alleghenycounty.us/arcgis/rest/services/OPENDATA/Parcels/MapServer/0
- https://gisdata.alleghenycounty.us/arcgis/rest/services/ACWebsite/RE_MapTab/MapServer/12
- https://github.com/WPRDC/property-api
- https://www.pittsburghpa.gov/News-articles/Homepage/MEDIA-ADVISORY-MAYOR-ED-GAINEY-AND-WESTERN-PA-REGIONAL-DATA-CENTER-HOST-LAUNCH-OF-%E2%80%9CPARCELS-N%E2%80%99AT%E2%80%9D-%E2%80%93-A-NEW-TOOL-FOR-PROPERTY-DATA-IN-ALLEGHENY-COUNTY

Parcel boundaries are spatial geometry, not property valuations. The county parcel layer exposes PIN, map-block-lot, and calculated acreage. Property API records may include assessments, sales, liens, appeals, foreclosure-related records, and other datasets depending on parcel availability. No automated appraisal or investment return is inferred.

## Forecasting integrity

- Forecast requests require at least five distinct annual live indicator observations in the indicator-observation table.
- ACS pooled context estimates are excluded from forecast training.
- The existing model is a naive-drift experimental baseline, not a validated predictive model.
- No neighborhood or parcel is labeled as appreciating, transitioning, or at displacement risk solely from one cross-sectional estimate.
- Monte Carlo remains a user-assumption scenario simulator, not a probability-of-profit model.
- Historical backtesting, geographic holdouts, temporal leakage controls, calibration, and model approval remain required before predictive claims.

## Database migrations

SQLite local development creates SQLAlchemy tables at backend startup. For PostgreSQL, apply all migrations in order:

1. backend/db/migrations/001_initial.sql
2. backend/db/migrations/002_context_observations.sql
3. backend/db/migrations/003_parcel_snapshots.sql

The ACS batch adapter uses the configured CENSUS_ACS_YEAR. When the Census Bureau publishes a new five-year vintage, update that environment setting; the map API exposes the expected vintage and the frontend refreshes stored block-group context when the configured vintage changes. This is release-aware refresh, not automatic discovery of future Census releases.

## Run locally

Backend:
~~~bash
cd Real_EsFate-v21.0/backend
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
~~~

Frontend:
~~~bash
cd Real_EsFate-v21.0/frontend
npm install
npm run dev
~~~

Set NEXT_PUBLIC_API_URL and NEXT_PUBLIC_MAPBOX_TOKEN in frontend/.env.local. Keep your existing local Mapbox token; do not commit it.

Useful endpoints:
- GET /health
- GET /v1/geographies?level=tract
- GET /v1/geographies?level=block_group
- POST /v1/ingestion/acs-batch/block-groups
- GET /v1/map/geographies?level=block_group&metric=median_gross_rent
- GET /v1/streets/geojson?bbox=-80.02,40.42,-79.98,40.46
- GET /v1/parcels/geojson?bbox=-80.02,40.42,-79.98,40.46
- GET /v1/parcels/{16-character alphanumeric-parcel-id}
- GET /v1/parcels/{16-character alphanumeric-parcel-id}/history
- GET /docs

## Checks

Backend unit tests:
~~~bash
cd Real_EsFate-v21.0/backend
pytest -q
~~~

Frontend production build:
~~~bash
cd Real_EsFate-v21.0/frontend
npm install
npm run build
~~~

A GitHub Actions workflow runs both checks on pushes to the v21.3 branch. These checks do not replace live Census, parcel-provider, database migration, or browser acceptance tests.

## Verification status

This commit is verified as written to the GitHub branch only. It has not been run in the user's Codespaces runtime. In particular, live Census batch retrieval, live parcel queries, map interaction, frontend production build, database persistence across restart, and browser rendering must still be tested in Codespaces. Do not interpret a successful GitHub commit as a successful runtime deployment.
