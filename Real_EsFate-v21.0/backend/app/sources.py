from datetime import datetime,timezone
import httpx
from .config import settings
SOURCE_CATALOG=[{"id":"census_acs5","name":"U.S. Census ACS 5-Year","status":"adapter_implemented_unverified","coverage":"U.S.; tract level where published","reference_period":f"ACS {settings.census_acs_year} 5-year","retrieval":"On-demand request","fallback":"Provider errors are returned; no silent mock fallback"},{"id":"hmda","name":"CFPB HMDA","status":"not_verified_in_v21","coverage":"U.S. mortgage disclosures","retrieval":"Not called in v21"},{"id":"pittsburgh_permits","name":"Pittsburgh/WPRDC permits","status":"not_verified_in_v21","coverage":"Provider dataset dependent","retrieval":"Not called in v21"}]
async def fetch_acs_tract(geoid):
    if len(geoid)!=11 or not geoid.startswith("42003"):raise ValueError("ACS adapter currently supports 11-digit Allegheny County, PA tract GEOIDs.")
    state,county,tract=geoid[:2],geoid[2:5],geoid[5:]
    params={"get":"NAME,B19013_001E,B25064_001E","for":f"tract:{tract}","in":f"state:{state} county:{county}"}
    if settings.census_api_key:params["key"]=settings.census_api_key
    url=f"https://api.census.gov/data/{settings.census_acs_year}/acs/acs5"
    async with httpx.AsyncClient(timeout=15) as client:
        response=await client.get(url,params=params); response.raise_for_status(); payload=response.json()
    if not isinstance(payload,list) or len(payload)<2:raise ValueError("Unexpected Census response")
    data=dict(zip(payload[0],payload[1]))
    def num(k):
        try:return float(data[k]) if data.get(k) not in (None,"","-") else None
        except (ValueError,TypeError):return None
    return {"geography_id":geoid,"source":"U.S. Census ACS 5-Year","source_status":"live","reference_period":f"ACS {settings.census_acs_year} 5-year","retrieved_at":datetime.now(timezone.utc).isoformat(),"name":data.get("NAME"),"median_household_income_usd":num("B19013_001E"),"median_gross_rent_usd":num("B25064_001E"),"url":str(response.url)}
