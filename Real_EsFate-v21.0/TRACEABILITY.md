# Requirements traceability — v21.2

| Requirement | Implementation | Status |
|---|---|---|
| Data provenance | ACS source, reference period, retrieval timestamp, provider URL, status | Implemented in code; runtime verification pending |
| ACS uncertainty | Published margins of error retained in context metadata and returned by API | Implemented in code |
| Block-group geography | Configured 12-digit block-group GeoJSON; API supports tract and block group | Implemented in code; geographic completeness limited to configured 214 features |
| Dynamic choropleth | Map endpoint joins observed metric values to block-group geometries; missing values remain neutral | Implemented in code; browser test pending |
| Parcel geometry | County EGIS viewport query, 1,000-feature cap, visible at zoom 15+ | Implemented in code; live provider test pending |
| Parcel property records | WPRDC Property API lookup by 16-character alphanumeric parcel identifier with immutable raw response snapshots and history endpoint | Implemented in code; live response and DB persistence test pending |
| Street centerlines | Official Allegheny County addressing centerlines queried by viewport and displayed with labels at zoom 13+ | Implemented in code; live provider and browser tests pending |
| Building context | Mapbox basemap at close zoom | Visual context only; authoritative building footprints/attributes pending |
| Block-level polygons | No block polygon layer yet | Not implemented |
| Parcel-level analytics | Parcel boundaries and source lookup exist; no validated parcel-level opportunity or risk score | Not implemented |
| ACS batch ingestion | Single county-wide block-group request filtered to configured Pittsburgh block groups | Implemented in code; live Census contract test pending |
| Forecast data integrity | Forecast uses only live indicator observations; excludes pooled ACS context | Implemented in code |
| Forecast model | Naive-drift experimental baseline with five-observation minimum | Experimental; not analytically validated |
| Investor interpretation | User-assumption rent / illustrative NOI calculator | Implemented in frontend; UX testing pending |
| Resident/planner/researcher views | Separate plain-language explanations and provenance | Implemented in frontend; user testing pending |
| Overfitting / underfitting | Existing evaluation endpoint reports diagnostics and baseline comparison | Evaluation utility only; not model approval |
| Monte Carlo | Seeded conditional scenario simulator | Existing implementation; not a probability-of-profit model |
| Production readiness | Security, monitoring, backups, provider SLAs, complete spatial coverage, fair-housing review | Not production ready |

## Geographic resolution rules

1. A parcel-level observation must be linked by parcel identifier or a verified spatial join.
2. A block-group estimate must never be displayed as though it were a parcel-specific value.
3. Tract estimates must not be copied into block groups or parcels.
4. Aggregation upward is permitted only with a documented statistical method and appropriate denominators.
5. Missing observations remain missing; map color must not imply an inferred value.
6. ACS five-year estimates are pooled and overlapping. They are context, not independent annual time-series samples.

## Acceptance tests still required in Codespaces

- Verify GET /health reports the expected API version and database connection.
- Verify the configured block-group GeoJSON returns 214 features and all GEOIDs are unique 12-digit IDs.
- Run backend unit tests, including ACS estimate/MOE parsing.
- Run ACS batch ingestion and inspect provider response, returned count, missing GEOIDs, and MOEs.
- Confirm context rows persist after backend restart.
- Confirm map coverage counts match the persisted metric observations.
- Zoom to 15+ and verify county parcel polygons load only in the viewport.
- Click a parcel, confirm PIN handling, test WPRDC property lookup, and verify a parcel snapshot persists and appears in retrieval history.
- Verify forecast returns insufficient history until five distinct annual live indicator observations exist.
- Run frontend production build and test all four views at desktop and mobile sizes.
