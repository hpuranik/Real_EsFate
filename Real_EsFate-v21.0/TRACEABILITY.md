# Requirements traceability — v21.3

| Requirement | Implementation | Status |
|---|---|---|
| Parcel-first property exploration | County parcel polygons, PIN selection, property-record lookup and snapshots | Implemented in code; live provider/browser verification pending |
| Small-area statistical context | Census block-group GeoJSON and ACS context measures/MOEs | Implemented in code; configured coverage is 214 features, completeness must be verified |
| Tract-level context | Configured tract geometry and on-demand ACS retrieval | Implemented in code; runtime verification pending |
| Native geography preservation | Separate parcel snapshots and block-group/tract ContextObservation records | Implemented in code; no automatic downscaling |
| Dynamic small-area choropleth | Map endpoint joins actual observations to block-group polygons; missing values remain neutral | Implemented in code; browser test pending |
| Parcel geometry | Official County Open Data viewport query, 1,000-feature cap, visible at zoom 15+ | Implemented in code; live provider test pending |
| Parcel property records | WPRDC Property API lookup by 16-character alphanumeric parcel identifier with immutable raw response snapshots and history endpoint | Implemented in code; live response and DB persistence test pending |
| Street centerlines | Official Allegheny County addressing centerlines queried by viewport and displayed with labels at zoom 13+ | Implemented in code; live provider and browser tests pending |
| Building context | Mapbox basemap at close zoom | Visual context only; authoritative building footprints/attributes pending |
| Census block geometry | Not required for current property-first MVP | Intentionally not implemented |
| Parcel-level opportunity/risk analytics | Parcel boundaries and source lookup exist; no validated parcel score | Not implemented |
| ACS batch ingestion | County-wide block-group request filtered to configured Pittsburgh block groups | Implemented in code; live Census contract test pending |
| MAUP / ecological fallacy safeguards | Source geography and no-downscaling rules documented; area-level context not presented as parcel facts | Contract documented; analytical tests still needed |
| Forecast data integrity | Forecast uses only live indicator observations; excludes pooled ACS context | Implemented in code |
| Forecast model | Naive-drift experimental baseline with five-observation minimum | Experimental; not analytically validated |
| Investor interpretation | User-assumption rent / illustrative NOI calculator | Implemented in frontend; UX testing pending |
| Resident/planner/researcher views | Separate plain-language explanations and provenance | Implemented in frontend; user testing pending |
| Overfitting / underfitting | Existing evaluation endpoint reports diagnostics and baseline comparison | Evaluation utility only; not model approval |
| Monte Carlo | Seeded conditional scenario simulator | Existing implementation; not a probability-of-profit model |
| Production readiness | Security, monitoring, backups, provider SLAs, complete spatial coverage, fair-housing review | Not production ready |

## Geographic resolution rules

1. Parcel-specific facts must be tied to a verified parcel identifier or documented spatial join.
2. Block-group estimates are contextual area statistics, not parcel or household facts.
3. Tract estimates must not be copied into block groups or parcels.
4. Aggregation upward requires a documented statistical method, appropriate denominators, and uncertainty treatment.
5. Preserve source-native geography and reference period; missing observations remain missing.
6. Test sensitivity to scale/boundary choices where results drive decisions; avoid treating census boundaries as natural neighborhood borders.
7. ACS five-year estimates are pooled and overlapping. They are context, not independent annual time-series samples.

## Acceptance tests still required in Codespaces

- Verify GET /health reports expected API version and database connection.
- Verify configured block-group GeoJSON returns 214 features and unique 12-digit GEOIDs.
- Run backend unit tests, including ACS estimate/MOE parsing.
- Run ACS batch ingestion and inspect provider response, returned count, missing GEOIDs, and MOEs.
- Confirm context rows persist after backend restart.
- Confirm map coverage counts match persisted metric observations.
- Zoom to 15+ and verify county parcel polygons load only in the viewport.
- Click a parcel, confirm PIN handling, test WPRDC property lookup, and verify a parcel snapshot persists and appears in retrieval history.
- Confirm block-group choropleth values are never represented as parcel-specific values.
- Verify forecast returns insufficient history until five distinct annual live indicator observations exist.
- Run frontend production build and test all four views at desktop and mobile sizes.
