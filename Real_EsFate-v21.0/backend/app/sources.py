from datetime import datetime,timezone
import httpx
from .config import settings

SOURCE_CATALOG=[
 {"id":"census_acs5","name":"U.S. Census ACS 5-Year","status":"on_demand_adapter","coverage":"U.S.; tract level where published","reference_period":f"ACS {settings.census_acs_year} 5-year","retrieval":"On-demand per selected Allegheny County tract","fallback":"Provider errors are surfaced; no silent mock fallback","variables":["B01003_001E population","B19013_001E median household income","B25064_001E median gross rent","B25077_001E median home value","B25003_002E owner-occupied units","B25003_003E renter-occupied units"]},
 {"id":"hmda","name":"CFPB HMDA","status":"not_implemented","coverage":"U.S. mortgage disclosures","retrieval":"Not called in v21"},
 {"id":"pittsburgh_permits","name":"Pittsburgh/WPRDC permits","status":"not_implemented","coverage":"Provider dataset dependent","retrieval":"Not called in v21"}
]

async def fetch_acs_tract(geoid):
    if len(geoid)!=11 or not geoid.startswith("42003") or not geoid.isdigit():
        raise ValueError("ACS adapter supports 11-digit Allegheny County, PA tract GEOIDs only.")
    state,county,tract=geoid[:2],geoid[2:5],geoid[5:]
    variables=["NAME","B01003_001E","B19013_001E","B25064_001E","B25077_001E","B25003_002E","B25003_003E"]
    params={"get":",".join(variables),"for":f"tract:{tract}","in":f"state:{state} county:{county}"}
    if settings.census_api_key: params["key"]=settings.census_api_key
    url=f"https://api.census.gov/data/{settings.census_acs_year}/acs/acs5"
    async with httpx.AsyncClient(timeout=20) as client:
        response=await client.get(url,params=params)
        response.raise_for_status()
        payload=response.json()
    if not isinstance(payload,list) or len(payload)<2:
        raise ValueError("Unexpected Census API response; no tract estimate returned.")
    data=dict(zip(payload[0],payload[1]))
    if data.get("GEO_ID") and not str(data["GEO_ID"]).endswith(geoid):
        raise ValueError("Census returned a different geography than requested.")
    def num(key):
        try:
            value=data.get(key)
            return float(value) if value not in (None,"","-") and abs(float(value)) < 100000000 else None
        except (ValueError,TypeError):
            return None
    measures={
      "population_total":(num("B01003_001E"),"persons"),
      "median_household_income":(num("B19013_001E"),"USD/year"),
      "median_gross_rent":(num("B25064_001E"),"USD/month"),
      "median_home_value":(num("B25077_001E"),"USD"),
      "owner_occupied_units":(num("B25003_002E"),"housing_units"),
      "renter_occupied_units":(num("B25003_003E"),"housing_units")
    }
    return {
      "geography_id":geoid,"name":data.get("NAME"),
      "source":"U.S. Census ACS 5-Year","source_status":"live",
      "reference_period":f"ACS {settings.census_acs_year} 5-year",
      "retrieved_at":datetime.now(timezone.utc).isoformat(),
      "measures":{k:{"value":v,"unit":u} for k,(v,u) in measures.items()},
      "provider_url":str(response.url),
      "limitations":["ACS 5-year estimates are multi-year pooled estimates, not annual point-in-time observations.","These descriptive levels are not converted into growth rates or opportunity scores.","Margins of error are not currently retrieved; treat estimates with appropriate uncertainty."]
    }
