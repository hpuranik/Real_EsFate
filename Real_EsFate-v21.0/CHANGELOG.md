# Changelog

## v21.3 — Parcel-first multiscale geography

- Formalized the analytical geography decision: individual tax parcels are the finest property-level objects; Census block groups are the primary small-area statistical context; tracts provide broader and longitudinal context.
- Clarified that Census blocks are not the universal unit for urban analysis and are intentionally not required for the current MVP.
- Documented the research tradeoff between local detail, data availability, MAUP, ecological fallacy, and boundary sensitivity.
- Updated map and product language to distinguish parcel-specific evidence from surrounding block-group statistics.
- Corrected the parcel source catalog name to the official Allegheny County Open Data Parcel Polygons layer.
- Preserved existing parcel geometry, street centerline, ACS ingestion, forecast safeguards, and data provenance behavior.
- No parcel-level opportunity score or new live data integration is claimed by this release.
- Runtime integrations and browser behavior still require Codespaces verification.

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
