# Changelog — v21.1.0

## Fixed
- Persist successful ACS results rather than only returning them from the ingestion endpoint.
- Added a separate context-observation table so descriptive Census values cannot accidentally enter scored constructs.
- Added an API endpoint to retrieve persisted context values.
- Frontend now automatically retrieves ACS values for a selected tract when no context records are stored and displays the returned measures with source and reference period.
- Repeated ingestion updates existing source-period records instead of duplicating them.
- Corrected geography validation to require 11-digit Allegheny County tract GEOIDs and require membership in the configured Pittsburgh boundary dataset.
- Improved boundary-loading errors and Census unavailable-value handling.

## Still not implemented
- ACS-derived trend features with correct uncertainty and time comparability.
- HMDA and Pittsburgh permits integrations, scheduled ingestion, catalysts, parcel intelligence, and historical panels.
- Full authentication, observability, backups, legal/fair-housing review, and validated forecasting.
