from datetime import datetime, timezone
import httpx
from .config import settings

ACS_BASE=f"https://api.census.gov/data/{settings.census_acs_year}/acs/acs5"
ACS_VARIABLES={
 "population_total":("B01003_001E","B01003_001M","persons"),
 "median_household_income":("B19013_001E","B19013_001M","USD/year"),
 "median_gross_rent":("B25064_001E","B25064_001M","USD/month"),
 "median_home_value":("B25077_001E","B25077_001M","USD"),
 "owner_occupied_units":("B25003_002E","B25003_002M","housing_units"),
 "renter_occupied_units":("B25003_003E","B25003_003M","housing_units")
}
SOURCE_CATALOG=[
 {"id":"census_acs5","name":"U.S. Census ACS 5-Year","status":"live_adapter_not_runtime_verified","coverage":"U.S.; tract and block-group estimates where published","reference_period":f"ACS {settings.census_acs_year} 5-year","retrieval":"On-demand block-group batch or selected tract","variables":[v[0] for v in ACS_VARIABLES.values()],"limitations":["Five-year pooled estimates, not annual point observations","Margins of error retained with each observation"]},
 {"id":"allegheny_parcel_boundaries","name":"Allegheny County EGIS Web Parcels","status":"viewport_adapter_not_runtime_verified","coverage":"Allegheny County parcel polygons","retrieval":"Viewport bounding-box query at close map zoom","attributes":["PIN","MAPBLOCKLOT","CALCACREAGE"],"limitations":["Map viewport query is capped at 1,000 features","Parcel geometry is not a valuation or parcel score"]},
 {"id":"allegheny_street_centerlines","name":"Allegheny County Addressing Street Centerlines","status":"viewport_adapter_not_runtime_verified","coverage":"Allegheny County street centerlines and names","retrieval":"Viewport bounding-box query at zoom 13+","attributes":["FULL_NAME","ST_NAME","ST_TYPE","SPEED","ONEWAY"],"limitations":["Street centerlines are infrastructure geometry, not traffic or pedestrian safety measurements"]},
 {"id":"wprdc_property_api","name":"WPRDC / Allegheny County parcel property API","status":"adapter_documented_not_runtime_verified","coverage":"Allegheny County parcel records","retrieval":"On-demand by 16-digit parcel identifier; raw responses are snapshotted","limitations":["Provider datasets vary by parcel","No parcel-level forecast is inferred from tract-level data"]},
 {"id":"hmda","name":"CFPB HMDA","status":"not_implemented","coverage":"U.S. mortgage disclosures"},
 {"id":"pittsburgh_permits","name":"Pittsburgh/WPRDC permits","status":"not_implemented","coverage":"Provider dataset dependent"}
]

def _number(value):
 try:
  if value in (None,"","-"): return None
  n=float(value)
  return n if abs(n)<100000000 else None
 except (TypeError,ValueError): return None

def _measure_payload(row):
 out={}
 for name,(estimate,moe,unit) in ACS_VARIABLES.items():
  out[name]={"value":_number(row.get(estimate)),"margin_of_error":_number(row.get(moe)),"unit":unit}
 return out

async def fetch_acs_tract(geoid):
 if not geoid.isdigit() or len(geoid) not in (11,12) or not geoid.startswith("42003"):
  raise ValueError("Expected an 11-digit tract or 12-digit block-group GEOID in Allegheny County, PA.")
 state,county,tract=geoid[:2],geoid[2:5],geoid[5:11]
 variables=["NAME"]+[x for pair in ACS_VARIABLES.values() for x in pair[:2]]
 params={"get":",".join(variables)}
 if len(geoid)==11:
  params.update({"for":f"tract:{tract}","in":f"state:{state} county:{county}"})
 else:
  params.update({"for":f"block group:{geoid[11]}","in":f"state:{state} county:{county} tract:{tract}"})
 if settings.census_api_key: params["key"]=settings.census_api_key
 async with httpx.AsyncClient(timeout=35) as client:
  response=await client.get(ACS_BASE,params=params)
  response.raise_for_status()
  payload=response.json()
 if not isinstance(payload,list) or len(payload)<2:
  raise ValueError("Census returned no estimate rows for this geography.")
 row=dict(zip(payload[0],payload[1]))
 if len(geoid)==12 and row.get("block group")!=geoid[11]:
  raise ValueError("Census returned a different block group than requested.")
 return {"geography_id":geoid,"name":row.get("NAME"),"source":"U.S. Census ACS 5-Year","source_status":"live","reference_period":f"ACS {settings.census_acs_year} 5-year","retrieved_at":datetime.now(timezone.utc).isoformat(),"measures":_measure_payload(row),"provider_url":str(response.url),"limitations":["ACS 5-year estimates pool multiple years and are not annual point observations.","Margins of error are provided by Census and retained with each measure.","Descriptive levels are not automatically converted into growth rates or scores."]}

async def fetch_acs_block_groups(geoids):
 """One county-wide ACS request; retain only configured Pittsburgh block groups."""
 variables=["NAME"]+[x for pair in ACS_VARIABLES.values() for x in pair[:2]]
 params={"get":",".join(variables),"for":"block group:*","in":"state:42 county:003 tract:*"}
 if settings.census_api_key: params["key"]=settings.census_api_key
 async with httpx.AsyncClient(timeout=60) as client:
  response=await client.get(ACS_BASE,params=params)
  response.raise_for_status()
  payload=response.json()
 if not isinstance(payload,list) or len(payload)<2:
  raise ValueError("Census returned no county block-group rows.")
 wanted=set(geoids); found={}
 for values in payload[1:]:
  row=dict(zip(payload[0],values))
  geoid=row.get("state","")+row.get("county","")+row.get("tract","")+row.get("block group","")
  if geoid in wanted:
   found[geoid]={"geography_id":geoid,"name":row.get("NAME"),"source":"U.S. Census ACS 5-Year","source_status":"live","reference_period":f"ACS {settings.census_acs_year} 5-year","retrieved_at":datetime.now(timezone.utc).isoformat(),"measures":_measure_payload(row),"provider_url":str(response.url),"limitations":["ACS 5-year estimates pool multiple years and are not annual point observations.","Margins of error are provided by Census and retained with each measure.","Descriptive levels are not automatically converted into growth rates or scores."]}
 return {"records":found,"requested":len(wanted),"returned":len(found),"provider_url":str(response.url)}

def normalize_parcel_id(parcel_id):
 if not isinstance(parcel_id,str) or not parcel_id.isascii() or not parcel_id.isalnum() or len(parcel_id)!=16:
  raise ValueError("Parcel identifier must contain exactly 16 alphanumeric characters.")
 return parcel_id.upper()

async def fetch_parcel(parcel_id):
 parcel_id=normalize_parcel_id(parcel_id)
 url=f"https://tools.wprdc.org/property-api/v0/parcels/{parcel_id}"
 async with httpx.AsyncClient(timeout=25) as client:
  response=await client.get(url)
  response.raise_for_status()
  payload=response.json()
 if not isinstance(payload,dict):
  raise ValueError("Parcel provider returned an unexpected response.")
 if payload.get("success") is False:
  raise ValueError(str(payload.get("help") or "The parcel provider could not retrieve this identifier."))
 return {"parcel_id":parcel_id,"source":"WPRDC Property API / Allegheny County","source_status":"live","retrieved_at":datetime.now(timezone.utc).isoformat(),"provider_url":str(response.url),"provider_response":payload,"limitations":["Provider fields vary by parcel and contributing dataset.","Parcel geometry is returned only if present in the provider response.","This endpoint does not calculate a parcel appraisal or investment return."]}

async def fetch_parcel_geometries(bbox):
 """Query the official Allegheny County parcel polygon service for the visible map extent."""
 if len(bbox)!=4: raise ValueError("bbox must contain west,south,east,north.")
 west,south,east,north=[float(x) for x in bbox]
 if not (-81<west<east<-79 and 39<south<north<42):
  raise ValueError("Map extent is outside the supported Allegheny County area.")
 url="https://gisdata.alleghenycounty.us/arcgis/rest/services/EGIS/Web_Parcels/MapServer/0/query"
 params={"where":"1=1","geometry":f"{west},{south},{east},{north}","geometryType":"esriGeometryEnvelope","inSR":"4326","spatialRel":"esriSpatialRelIntersects","outFields":"PIN,MAPBLOCKLOT,CALCACREAGE","returnGeometry":"true","outSR":"4326","resultRecordCount":"1000","f":"geojson"}
 async with httpx.AsyncClient(timeout=35) as client:
  response=await client.get(url,params=params)
  response.raise_for_status()
  payload=response.json()
 if payload.get("type")!="FeatureCollection":
  raise ValueError("County parcel service returned an unexpected geometry format.")
 return {"type":"FeatureCollection","features":payload.get("features",[]),"metadata":{"source":"Allegheny County EGIS Web Parcels","provider_url":str(response.url),"returned":len(payload.get("features",[])),"truncated":bool(payload.get("exceededTransferLimit")),"retrieved_at":datetime.now(timezone.utc).isoformat()}}

async def fetch_street_geometries(bbox):
 """Query official Allegheny County addressing street centerlines for the visible map extent."""
 if len(bbox)!=4: raise ValueError("bbox must contain west,south,east,north.")
 west,south,east,north=[float(x) for x in bbox]
 if not (-81<west<east<-79 and 39<south<north<42):
  raise ValueError("Map extent is outside the supported Allegheny County area.")
 url="https://gisdata.alleghenycounty.us/arcgis/rest/services/Addressing/Addressing_Centerlines/MapServer/0/query"
 params={"where":"1=1","geometry":f"{west},{south},{east},{north}","geometryType":"esriGeometryEnvelope","inSR":"4326","spatialRel":"esriSpatialRelIntersects","outFields":"OBJECTID,FULL_NAME,ST_NAME,ST_TYPE,ST_PREFIX,ST_SUFFIX,SPEED,ONEWAY","returnGeometry":"true","outSR":"4326","resultRecordCount":"1000","f":"geojson"}
 async with httpx.AsyncClient(timeout=35) as client:
  response=await client.get(url,params=params)
  response.raise_for_status()
  payload=response.json()
 if payload.get("type")!="FeatureCollection":
  raise ValueError("County street-centerline service returned an unexpected geometry format.")
 return {"type":"FeatureCollection","features":payload.get("features",[]),"metadata":{"source":"Allegheny County Addressing Street Centerlines","provider_url":str(response.url),"returned":len(payload.get("features",[])),"truncated":bool(payload.get("exceededTransferLimit")),"retrieved_at":datetime.now(timezone.utc).isoformat()}}
