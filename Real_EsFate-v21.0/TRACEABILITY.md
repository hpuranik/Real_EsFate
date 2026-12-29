# Requirements traceability — v21.1

| Requirement | Implementation | Evidence | Status |
|---|---|---|---|
| E1 provenance | Source catalog; ACS reference period, provider URL, retrieval timestamp, status | Code present; live provider contract test not run | Partial |
| E1 persistence | Dedicated context_observations table; source-period-indicator upsert | Code and migration present; DB integration test pending | Implemented in code |
| E1 context display | Frontend displays six ACS measures with source and period | Code present; browser test pending | Implemented in code |
| E1 fallback | Provider failures surfaced; no silent mock substitution | Code present; outage test pending | Partial |
| E2 constructs | Separate transition/appreciation/displacement scoring | Unit tests authored in v21.0 | Implemented/tested for unit cases |
| E2 data separation | Descriptive ACS context never used as scored indicator | Separate table and API | Implemented in code |
| E3 ACS | On-demand tract ACS 5-year adapter for configured Allegheny County tracts | Adapter present; live request not verified here | Integration unverified |
| E3 HMDA/permits | Explicitly not implemented | Source catalog | Not implemented |
| V stakeholder views | Construct-specific presentation and shared context panel | Browser test pending | Partial |
| F forecasting | Naive drift with minimum five annual points; API currently supplies no history | Short-history unit test | Partial |
| M simulation/scenarios | Seeded Monte Carlo and user-supplied assumptions | Reproducibility test authored | Partial |
| Q validation | Train/validation/test metrics and naive baseline flags | Unit test authored; no historical evidence | Partial |
| PL persistence | SQLAlchemy runtime models and PostGIS schema | Live DB integration pending | Partial |
| PL security | CORS allow-list, admin bearer token, basic per-IP rate limit | Security suite pending | Partial |
| L land | Not exposed; no parcel appraisal invented | N/A | Not implemented |
| K catalysts | No retrieval integration | N/A | Not implemented |
| G geography | 11-digit GEOID validation and configured tract membership check | API test pending | Partial |

## Acceptance distinctions
- Implemented in code: see table above.
- Successfully tested: previously authored analytics unit tests have not been executed in this delivery environment.
- Live external data: ACS requests are implemented; no live response has been verified in this delivery. When the app successfully ingests a response, individual records are marked live.
- Analytically validated: none. No historical or independent out-of-sample predictive validation has been performed.
- Production ready: no. Security, operations, data coverage, monitoring, backups, legal/fair-housing review, and model validation remain outstanding.

## Important interpretation
A successfully loaded ACS context panel is not evidence that the opportunity scores are ready. A single ACS 5-year estimate is a pooled descriptive level; it does not establish annual change, causality, or a forecast. The application deliberately keeps those values separate from scored indicators.
