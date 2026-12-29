# Changelog

## v21.2 — Spatial foundation and data integrity

- Added explicit tract and block-group geography levels.
- Added a county-wide ACS block-group batch adapter and persisted ACS margins of error.
- Added a map-data endpoint joining observations to configured block-group polygons with coverage metadata.
- Added zoom-dependent map hierarchy: tract context, block groups, and viewport-loaded Allegheny County parcel boundaries.
- Added official county parcel polygon query, street-centerline overlay, and WPRDC parcel property lookup adapters.
- Persisted immutable raw parcel-provider snapshots and exposed retrieval history.
- Rebuilt the frontend into a professional map-centered workspace with investor, resident, planner, and researcher views.
- Added transparent rent / illustrative NOI arithmetic, with assumptions and limitations.
- Prevented ACS pooled five-year estimates from entering the forecast time series.
- Added data coverage, provenance, and missing-data behavior. No synthetic values or scores are drawn onto the map.
- Runtime integrations and production build remain unverified in Codespaces.

## v21.1 — Census context ingestion

- Added ACS context observation persistence and on-demand ingestion.
- Kept descriptive context separate from scoreable indicators.
- Added source provenance and ingestion documentation.
