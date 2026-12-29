# Geography and data model

## Core principle

Use the finest authoritative geography available for each observation. Do not create false precision by copying aggregate values into smaller places.

## Spatial hierarchy

Parcel PIN → building/address point → street segment → Census block → Census block group → Census tract → neighborhood → city/region.

The platform should preserve the native geography and only aggregate or spatially join through explicit, testable crosswalks. Census block groups are the smallest Census geography for ACS estimates; parcels are a separate property-record geography. The block-group level is not interchangeable with a parcel or Census block.

## Geometry sources

- Parcel polygons: Allegheny County Open Data Parcels Feature Layer. Load by viewport, not as a citywide GeoJSON dump.
- Parcel attributes: WPRDC Property API, queried by the county parcel identifier.
- Tract and block-group polygons: configured GeoJSON in the legacy v19.1 data directory, retained for compatibility in this additive branch.
- Street centerlines: Allegheny County Addressing Street Centerlines service, loaded by viewport at close zoom; Mapbox basemap supplies additional street/building visual context. Centerline geometry is not a traffic or pedestrian-safety metric.
- Building visual context: Mapbox basemap. Dedicated authoritative building footprints and address points remain future integrations.
- Census blocks: not yet configured as a geometry layer.

## Observation contract

Every observation should preserve:

- stable geography identifier and geography type;
- indicator name, numeric value, unit, and native geographic resolution;
- source, source dataset/resource, and provider URL;
- observation/reference period and retrieval timestamp;
- live/mock/estimated status;
- uncertainty or margin of error where supplied;
- transformation, normalization, and aggregation lineage;
- source license and update cadence when known.

## No downscaling by assumption

ACS block-group rent, income, and home-value estimates describe a block group. They must not be presented as parcel-level facts. A parcel may inherit block-group context only when the UI labels it as surrounding-area context and identifies the source geography. Parcel-specific property records must be independently retrieved or joined.

## Time-series and forecast rules

ACS five-year estimates pool five years of survey responses. Consecutive releases have overlapping collection windows; do not treat them as independent annual samples for a simple time-series forecast. Forecast inputs should use appropriately timed, non-overlapping or otherwise statistically modeled observations, with temporal and geographic validation. Keep descriptive context tables separate from forecast-ready indicator observations.

## Map behavior

- City/neighborhood scale: tract context and neighborhood boundaries.
- Intermediate zoom: block-group polygons with data-coverage-aware choropleth.
- Street scale: street names, road geometry, building context, and parcel outlines.
- Parcel scale: parcel selection, county PIN/map-block-lot, parcel record sources, and eventually parcel-specific signals.
- Missing data is a distinct visual state, never a low score or a fabricated estimate.

## Parcel-level analytical caution

A parcel boundary is not a parcel score. Before parcel scoring, the system needs verified parcel identifiers, sales/assessment histories, permits, zoning, building characteristics, land use, hazard/infrastructure context, and robust spatial joins. Parcel opportunity and displacement effects should include uncertainty and fair-housing safeguards.
