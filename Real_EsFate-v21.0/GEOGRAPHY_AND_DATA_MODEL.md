# Geography and data model

## Decision: parcel-first, multiscale analysis

The platform does not use a Census block as its universal "individual area." There is no single optimal spatial unit for every urban process. The unit must match the phenomenon, source resolution, and intended decision.

**Primary property unit: county tax parcel. Primary small-area statistical unit: Census block group.** Census tracts provide longitudinal and citywide context. Streets and buildings describe the physical fabric. These are complementary layers, not interchangeable units.

This design follows research on neighborhood measurement: block-by-block change can be hidden by tract averages, but smaller geographies also have thinner, less complete data. The modifiable areal unit problem (MAUP) means measured patterns can change with the scale and boundaries chosen. The platform therefore preserves source geography and makes every aggregation explicit rather than pretending that one polygon is the "true" neighborhood.

## Analytical geography roles

| Unit | Platform role | Appropriate evidence | Important limitation |
|---|---|---|---|
| Tax parcel / PIN | Finest property-level object and primary land-investment lookup | Parcel boundary, parcel identifier, assessment, sales, permits, zoning, land use, building attributes when sourced | A parcel polygon is not a valuation, household, or investment score |
| Building / address | Structure-level object, when authoritative address/footprint data is integrated | Building footprint, use, age, permits, occupancy when available | Mapbox basemap is visual context, not a verified building inventory |
| Street segment | Physical network and local activity corridor | Centerline, street name, network connectivity, sourced traffic/pedestrian/retail signals | Centerline geometry alone says nothing about safety, foot traffic, or commercial vitality |
| Census block | Optional fine-grained decennial population/housing context | Decennial Census block counts and other genuinely block-level sources | Not the default unit for socioeconomic indices; many detailed measures are unavailable |
| Census block group | Primary small-area statistical context for area-level indicators | ACS population, income, rent, home value, tenure and published margins of error | Aggregates describe the block group, never an individual parcel or household |
| Census tract | Larger neighborhood-scale and longitudinal benchmark | ACS and other tract-level indicators; comparisons across surrounding areas | Can conceal variation within the tract |
| Neighborhood / custom study area | Human-readable reporting and planning geography | Explicitly defined neighborhood boundaries and transparent rollups | Neighborhood boundaries vary by source and community; do not imply universal boundaries |
| City / county / region | Market and policy benchmark | City/county totals and comparative indicators | Too coarse for property-level decisions |

## Geometry and source coverage

- **Parcel polygons:** Allegheny County Open Data Parcels Feature Layer, loaded by viewport rather than as a citywide GeoJSON dump.
- **Parcel attributes:** WPRDC Property API, queried by the county parcel identifier. Provider fields vary by parcel.
- **Tract and block-group polygons:** configured GeoJSON in the legacy v19.1 data directory, retained for compatibility.
- **Block-group ACS:** 2024 ACS 5-Year estimates; estimates and margins of error are retained as contextual observations.
- **Street centerlines:** Allegheny County Addressing Street Centerlines service, loaded by viewport at close zoom.
- **Building visual context:** Mapbox basemap. Dedicated authoritative building footprints and address points are not yet ingested.
- **Census blocks:** deliberately not a required MVP geometry layer. Add only when a concrete use case and reliable decennial block dataset justify the added maintenance.

## Map scale behavior

- City / broad neighborhood view: Census tract context.
- Intermediate view: block-group choropleth with actual observed ACS values and explicit coverage.
- Close street view: official street centerlines and labels.
- Parcel view: individual county parcel boundaries, PIN selection, and property-record lookup.
- Missing observations remain neutral and missing. A parcel does not inherit a block-group color as though it were its own measured value.

The current parcel and street endpoints are viewport queries with a 1,000-feature response cap. The UI must disclose truncation and encourage a closer zoom rather than silently implying complete coverage.

## Observation and aggregation contract

Every observation should preserve:

- stable source identifier and geography type (parcel PIN, block-group GEOID, tract GEOID, etc.);
- indicator name, numeric value, unit, and native geographic resolution;
- source, source dataset/resource, provider URL, and source status;
- observation/reference period and retrieval timestamp;
- uncertainty or margin of error where supplied;
- transformation, normalization, spatial-join, and aggregation lineage;
- source license and update cadence when known.

### No false precision / no downscaling

1. ACS block-group rent, income, and home-value estimates describe a block group.
2. A parcel may display surrounding block-group context only with an explicit label naming the context geography and reference period.
3. Do not copy a block-group or tract value onto every parcel and then treat those copies as independent parcel observations.
4. Parcel-level observations require a verified PIN match or documented spatial join to the parcel.
5. Aggregation upward is permitted only with a documented method, appropriate denominators, and uncertainty treatment. Do not average medians or percentages naively.
6. Preserve source-native geography alongside any derived geography. Where possible, test whether findings change under alternate scales or neighborhood boundary definitions.
7. Do not infer an individual's characteristics from area-level statistics (ecological fallacy).

## Time-series and forecasting rules

ACS five-year estimates pool five years of survey responses. Consecutive releases have overlapping collection windows; do not treat them as independent annual samples for a simple time-series forecast. Forecast inputs should use appropriately timed observations and temporal/geographic validation. Keep descriptive contextual tables separate from forecast-ready indicator observations.

## Parcel-level analytical caution

A parcel boundary is not a parcel score. Before parcel scoring, the system needs verified parcel identifiers, sales/assessment histories, permits, zoning, building characteristics, land use, hazard/infrastructure context, and robust spatial joins. Parcel opportunity and displacement effects should include uncertainty, fair-housing safeguards, and an auditable explanation of which evidence actually pertains to that parcel.

## Research basis

- HHS/Administration for Children and Families, *Understanding and Combating Gentrification*: discusses block- and tract-level measurement, data availability, and the need for multiple time points and qualitative context.
- Systematic review, *“Clear action requires clear thinking”: A systematic review of gentrification and health research in the United States*: explains how tract averages can conceal block-by-block unevenness and why scale matters.
- *Bigger Isn’t Better: Why Small Area Geographies Are Best for Actionable Index Development* (2024): explains why scale should follow the purpose of the index and the risks of arbitrary aggregation.
- Urban Institute, *Strengthening Communities with Neighborhood Data*: describes MAUP and the sensitivity of area-based results to scale and boundary choices.

The research does not establish a universal optimal parcel/block size. This platform's parcel + block-group + tract design is a methodological choice matched to property decisions and available public data, not a claim that the literature has proven one perfect geography.
