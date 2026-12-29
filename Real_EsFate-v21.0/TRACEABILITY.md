# Requirements traceability — v21.0

| Requirement | Implementation | Test/evidence | Status |
|---|---|---|---|
| E1 provenance | Observation model, source catalog, ACS response metadata | Unit labeling tests only | Partial |
| E1 fallback | Provider errors returned; no silent mock fallback | Live outage test pending | Partial |
| E2 constructs | Separate transition/appreciation/displacement scoring | Unit tests | Implemented/tested for unit cases |
| E2 duplicate/missing | Measurement ID dedupe and missing exclusion | Unit tests | Implemented/tested |
| E3 ACS | On-demand ACS5 adapter | No live contract test | Code implemented, integration unverified |
| E3 HMDA/permits | Explicitly marked unverified | Source catalog | Not implemented in v21 |
| V stakeholder views | Same data, construct-specific presentation | Browser test pending | Partial |
| F forecasting | Naive drift with minimum five annual points; otherwise unavailable | Short-history unit test | Partial |
| M simulation/scenarios | Seeded Monte Carlo and user-supplied assumptions | Reproducibility test | Partial |
| Q validation | Train/validation/test metrics and naive baseline flags | Unit test | Partial; no historical evidence |
| PL persistence | SQLAlchemy runtime models and PostGIS migration | DB integration pending | Partial |
| PL security | CORS allow-list, admin bearer token, basic rate limit | Security suite pending | Partial |
| L land | Not exposed; no parcel appraisal invented | N/A | Not implemented |
| K catalysts | No retrieval integration | N/A | Not implemented |
| G geography | Pittsburgh GEOID validation | API test pending | Partial |

## Acceptance distinctions
- Implemented in code: as above.
- Successfully tested: only unit tests executed in the delivery environment; see handoff.
- Live external data: none confirmed by a live contract test in this delivery. ACS adapter is implemented but unverified.
- Analytically validated: none. The legacy two-tract sanity check is not independent predictive validation.
- Production ready: no. Security, operations, data coverage, monitoring, backups, legal/fair-housing review, and model validation remain outstanding.
