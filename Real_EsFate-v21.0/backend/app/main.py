from __future__ import annotations
import json,secrets,time,uuid,re
from collections import defaultdict,deque
from pathlib import Path
from datetime import datetime,timezone
from fastapi import FastAPI,Depends,Header,HTTPException,Request,Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .config import settings
from .db import Base,engine,get_db,check_database
from . import models
from .schemas import SimulationRequest,ForecastRequest,ScenarioRequest,ValidationRequest
from .analytics import assess,simulate,stable_seed,forecast,evaluate
from .sources import SOURCE_CATALOG,fetch_acs_tract,fetch_acs_block_groups,fetch_parcel,fetch_parcel_geometries,normalize_parcel_id,fetch_street_geometries,ACS_VARIABLES
Base.metadata.create_all(bind=engine)
app=FastAPI(title="Urban Intelligence API",version="21.3.0",description="Evidence-first parcel-level property exploration with block-group and tract statistical context.")
app.add_middleware(CORSMiddleware,allow_origins=settings.allowed_origins,allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["Authorization","Content-Type"])
_requests=defaultdict(deque)
@app.middleware("http")
async def rate_limit(request:Request,call_next):
 key=request.client.host if request.client else "unknown"; now=time.monotonic(); q=_requests[key]
 while q and now-q[0]>60:q.popleft()
 if len(q)>=settings.rate_limit_per_minute:return JSONResponse({"detail":"Rate limit exceeded"},status_code=429)
 q.append(now); return await call_next(request)
def admin(authorization:str|None=Header(default=None)):
 token=settings.admin_api_token
 if not token or not authorization or not authorization.startswith("Bearer "):raise HTTPException(401,"Administrative authorization required")
 if not secrets.compare_digest(authorization[7:],token):raise HTTPException(403,"Invalid administrative credential")
def data_root():
 return Path(__file__).resolve().parents[3]/"Real_EsFate-v19.1"/"backend"/"data"
def geojson(level="tract"):
 if level=="tract": name="pittsburgh-tracts.json"
 elif level=="block_group": name="pittsburgh-block-groups.json"
 else: raise HTTPException(422,"level must be 'tract' or 'block_group'")
 p=data_root()/name
 if not p.exists():raise HTTPException(503,f"Configured {level} boundary file is missing: {name}")
 return json.loads(p.read_text())
def valid_geo(g):
 if not g.isdigit() or len(g) not in (11,12) or not g.startswith("42003"):raise HTTPException(404,"Expected an Allegheny County tract (11 digits) or block-group GEOID (12 digits)")
 return g
def require_known_geo(g):
 valid_geo(g); level="block_group" if len(g)==12 else "tract"
 if not any(str(f.get("properties",{}).get("tract_id"))==g for f in geojson(level).get("features",[])):
  raise HTTPException(404,"Geography is not in the configured Pittsburgh boundary dataset")
 return g
def serialize_context(row):
 meta=row.metadata_json or {}
 return {"indicator":row.indicator,"value":row.value,"unit":row.unit,"source":row.source,"source_status":row.source_status,"reference_period":row.reference_period,"retrieved_at":row.retrieved_at.isoformat() if row.retrieved_at else None,"margin_of_error":meta.get("margin_of_error"),"name":meta.get("name")}
def upsert_context(db,geoid,payload):
 inserted=updated=0
 for indicator,measure in payload["measures"].items():
  value=measure.get("value")
  if value is None:continue
  row=db.query(models.ContextObservation).filter_by(geography_id=geoid,indicator=indicator,reference_period=payload["reference_period"],source=payload["source"]).one_or_none()
  metadata={"name":payload.get("name"),"provider_url":payload.get("provider_url"),"margin_of_error":measure.get("margin_of_error"),"limitations":payload.get("limitations",[])}
  if row is None:
   row=models.ContextObservation(geography_id=geoid,indicator=indicator,value=value,unit=measure["unit"],source=payload["source"],source_status="live",reference_period=payload["reference_period"],retrieved_at=datetime.fromisoformat(payload["retrieved_at"]),metadata_json=metadata);db.add(row);inserted+=1
  else:
   row.value=value;row.unit=measure["unit"];row.source_status="live";row.retrieved_at=datetime.fromisoformat(payload["retrieved_at"]);row.metadata_json=metadata;updated+=1
 return inserted,updated
@app.get("/")
def root():return {"service":"Urban Intelligence API","version":"21.3.0","docs":"/docs"}
@app.get("/health")
def health():return {"status":"healthy","version":"21.3.0","data_mode":settings.data_mode,"database_connected":check_database()}
@app.get("/v1/geographies")
def geographies(level:str=Query(default="tract",pattern="^(tract|block_group)$")):return geojson(level)
@app.get("/v1/geographies/{geography_id}")
def geography(geography_id:str):
 require_known_geo(geography_id); level="block_group" if len(geography_id)==12 else "tract"
 for f in geojson(level).get("features",[]):
  if str(f.get("properties",{}).get("tract_id"))==geography_id:return f
 raise HTTPException(404,"Geography not found")
@app.get("/v1/data-sources")
def sources():return {"sources":SOURCE_CATALOG,"note":"A source is marked live for an observation only after a successful provider response."}
@app.get("/v1/context/{geography_id}")
def context(geography_id:str,db:Session=Depends(get_db)):
 require_known_geo(geography_id);rows=db.query(models.ContextObservation).filter_by(geography_id=geography_id).order_by(models.ContextObservation.indicator,models.ContextObservation.reference_period.desc(),models.ContextObservation.retrieved_at.desc()).all()
 latest={}
 for row in rows:latest.setdefault(row.indicator,row)
 observations=[serialize_context(row) for row in latest.values()]
 return {"geography_id":geography_id,"observations":observations,"count":len(observations),"history_count":len(rows),"status":"loaded" if observations else "not_ingested"}
@app.get("/v1/map/geographies")
def map_geographies(level:str=Query(default="block_group",pattern="^(tract|block_group)$"),metric:str=Query(default="median_gross_rent"),db:Session=Depends(get_db)):
 if metric not in ACS_VARIABLES:raise HTTPException(422,f"Unsupported map metric. Choose one of: {', '.join(ACS_VARIABLES)}")
 features=geojson(level);ids={str(f.get("properties",{}).get("tract_id")) for f in features.get("features",[])}
 rows=db.query(models.ContextObservation).filter(models.ContextObservation.geography_id.in_(ids),models.ContextObservation.indicator==metric).order_by(models.ContextObservation.reference_period.desc(),models.ContextObservation.retrieved_at.desc()).all()
 by_id={}
 for row in rows:by_id.setdefault(row.geography_id,row)
 observed=0
 for feature in features.get("features",[]):
  gid=str(feature.get("properties",{}).get("tract_id"));row=by_id.get(gid);props=feature.setdefault("properties",{})
  props["metric_value"]=row.value if row else None;props["data_status"]="observed" if row else "no_data";props["reference_period"]=row.reference_period if row else None
  props["margin_of_error"]=(row.metadata_json or {}).get("margin_of_error") if row else None
  if row:observed+=1
 stored_period=max((row.reference_period for row in by_id.values()),default=None)
 expected_period=f"ACS {settings.census_acs_year} 5-year"
 return {"geojson":features,"summary":{"level":level,"metric":metric,"geographies":len(ids),"observed":observed,"missing":len(ids)-observed,"coverage":round(observed/len(ids),3) if ids else 0,"stored_reference_period":stored_period,"expected_reference_period":expected_period,"refresh_required":stored_period!=expected_period}}
@app.get("/v1/assessments/{geography_id}")
def assessment(geography_id:str,db:Session=Depends(get_db)):
 require_known_geo(geography_id);rows=db.query(models.Observation).filter_by(geography_id=geography_id).all()
 obs=[{"indicator":x.indicator,"construct":x.construct,"value":x.value,"normalized_value":x.normalized_value,"unit":x.unit,"source":x.source,"source_status":x.source_status,"source_measurement_id":x.source_measurement_id,"reference_period":x.reference_period,"retrieved_at":x.retrieved_at.isoformat()} for x in rows]
 result=assess(obs,geography_id,settings.data_mode);result["context_observation_count"]=db.query(models.ContextObservation).filter_by(geography_id=geography_id).count()
 return result
@app.post("/v1/ingestion/acs/{geography_id}")
async def ingest_acs(geography_id:str,db:Session=Depends(get_db)):
 require_known_geo(geography_id)
 try:payload=await fetch_acs_tract(geography_id)
 except ValueError as e:raise HTTPException(422,str(e))
 except Exception as e:raise HTTPException(502,{"message":"Census ACS request failed","exception_type":type(e).__name__,"detail":str(e)[:300]})
 inserted,updated=upsert_context(db,geography_id,payload)
 try:db.commit()
 except Exception:db.rollback();raise HTTPException(500,"ACS observations could not be committed to the database")
 return {"geography_id":geography_id,"name":payload["name"],"source":payload["source"],"source_status":"live","reference_period":payload["reference_period"],"inserted":inserted,"updated":updated,"measures":payload["measures"],"limitations":payload["limitations"]}
@app.post("/v1/ingestion/acs-batch/block-groups")
async def ingest_block_groups(db:Session=Depends(get_db)):
 features=geojson("block_group").get("features",[]);geoids=[str(f.get("properties",{}).get("tract_id")) for f in features]
 try:batch=await fetch_acs_block_groups(geoids)
 except Exception as e:raise HTTPException(502,{"message":"Census county-wide block-group request failed","exception_type":type(e).__name__,"detail":str(e)[:300]})
 inserted=updated=0;missing=[]
 for geoid in geoids:
  payload=batch["records"].get(geoid)
  if not payload:missing.append(geoid);continue
  a,b=upsert_context(db,geoid,payload);inserted+=a;updated+=b
 try:db.commit()
 except Exception:db.rollback();raise HTTPException(500,"Small-area ACS observations could not be committed")
 return {"source":"U.S. Census ACS 5-Year","reference_period":f"ACS {settings.census_acs_year} 5-year","requested":len(geoids),"returned":batch["returned"],"missing_geographies":missing,"inserted":inserted,"updated":updated,"provider_url":batch["provider_url"],"limitations":["Block-group estimates are still five-year pooled estimates.","A block-group estimate is not parcel-specific.","Missing estimates remain missing; no values are interpolated or fabricated."]}


@app.get("/v1/streets/geojson")
async def street_geometries(bbox:str=Query(...,description="west,south,east,north in WGS84")):
 try:return await fetch_street_geometries(bbox.split(","))
 except ValueError as e:raise HTTPException(422,str(e))
 except Exception as e:raise HTTPException(502,{"message":"County street-centerline request failed","exception_type":type(e).__name__,"detail":str(e)[:300]})
@app.get("/v1/parcels/geojson")
async def parcel_geometries(bbox:str=Query(...,description="west,south,east,north in WGS84")):
 try:
  result=await fetch_parcel_geometries(bbox.split(","))
  return result
 except ValueError as e:raise HTTPException(422,str(e))
 except Exception as e:raise HTTPException(502,{"message":"County parcel geometry request failed","exception_type":type(e).__name__,"detail":str(e)[:300]})
@app.get("/v1/parcels/{parcel_id}/history")
def parcel_history(parcel_id:str,db:Session=Depends(get_db)):
 try:parcel_id=normalize_parcel_id(parcel_id)
 except ValueError as e:raise HTTPException(422,str(e))
 rows=db.query(models.ParcelSnapshot).filter_by(parcel_id=parcel_id).order_by(models.ParcelSnapshot.retrieved_at.desc()).limit(20).all()
 return {"parcel_id":parcel_id,"snapshots":[{"id":x.id,"source":x.source,"source_status":x.source_status,"retrieved_at":x.retrieved_at.isoformat()} for x in rows],"count":len(rows)}
@app.get("/v1/parcels/{parcel_id}")
async def parcel(parcel_id:str,db:Session=Depends(get_db)):
 try:
  result=await fetch_parcel(parcel_id)
  snapshot_id=uuid.uuid4().hex
  db.add(models.ParcelSnapshot(id=snapshot_id,parcel_id=parcel_id,source=result["source"],source_status=result["source_status"],retrieved_at=datetime.fromisoformat(result["retrieved_at"]),payload_json=result["provider_response"]))
  db.commit()
  result["snapshot_id"]=snapshot_id
  result["persistence"]="stored"
  return result
 except ValueError as e:raise HTTPException(422,str(e))
 except Exception as e:
  db.rollback()
  raise HTTPException(502,{"message":"WPRDC parcel lookup or persistence failed","exception_type":type(e).__name__,"detail":str(e)[:300]})
@app.post("/v1/forecasts")
def create_forecast(r:ForecastRequest,db:Session=Depends(get_db)):
 require_known_geo(r.geography_id)
 # Forecasts consume validated time-series indicator observations only.
 # ACS 5-year context estimates are deliberately excluded: adjacent releases
 # overlap in collection windows and are not independent annual observations.
 rows=db.query(models.Observation).filter_by(geography_id=r.geography_id,indicator=r.target,source_status="live").all()
 history=[]
 for row in rows:
  match=re.search(r"(20\\d{2})",row.reference_period or "")
  if match:history.append({"year":int(match.group(1)),"value":row.value})
 by_year={}
 for item in history:by_year[item["year"]]=item["value"]
 return forecast([{"year":y,"value":v} for y,v in sorted(by_year.items())],r.target,r.geography_id,r.horizon_years)
@app.post("/v1/simulations")
def create_simulation(r:SimulationRequest,db:Session=Depends(get_db)):
 require_known_geo(r.geography_id);cfg=r.model_dump(exclude={"seed"});seed=r.seed if r.seed is not None else stable_seed(cfg);result=simulate(cfg,seed);rid=uuid.uuid4().hex
 db.add(models.SimulationRun(id=rid,geography_id=r.geography_id,seed=seed,config_json=cfg,result_json=result));db.commit()
 return {"simulation_id":rid,**result}
@app.get("/v1/simulations/{simulation_id}")
def get_simulation(simulation_id:str,db:Session=Depends(get_db)):
 row=db.get(models.SimulationRun,simulation_id)
 if not row:raise HTTPException(404,"Simulation not found")
 return {"simulation_id":row.id,"geography_id":row.geography_id,"seed":row.seed,"config":row.config_json,"result":row.result_json}
@app.post("/v1/scenarios")
def scenario(r:ScenarioRequest):
 require_known_geo(r.geography_id)
 if any(not k.strip() for k in r.assumptions):raise HTTPException(422,"Scenario assumption names cannot be blank")
 delta=sum(float(v) for v in r.assumptions.values());cfg={"starting_value":100.,"annual_growth_mean":max(-.5,min(1.,r.baseline_growth+delta)),"annual_volatility":r.volatility,"years":r.years,"draws":10000}
 seed=r.seed if r.seed is not None else stable_seed({"name":r.name,**r.model_dump()})
 return {"name":r.name,"assumptions":r.assumptions,"assumption_status":"illustrative_user_supplied","scenario":simulate(cfg,seed),"comparison_note":"Conditional model output; not a causal policy estimate."}
@app.post("/v1/validation/evaluate")
def validation(r:ValidationRequest):return evaluate([x.model_dump() for x in r.rows],r.target,r.horizon_years)
@app.get("/v1/admin/data-status",dependencies=[Depends(admin)])
def admin_status(db:Session=Depends(get_db)):
 return {"indicator_observations_stored":db.query(models.Observation).count(),"context_observations_stored":db.query(models.ContextObservation).count(),"parcel_snapshots_stored":db.query(models.ParcelSnapshot).count(),"database_connected":check_database(),"sources":SOURCE_CATALOG}
@app.get("/v1/admin/audit-events",dependencies=[Depends(admin)])
def audit(db:Session=Depends(get_db)):
 return [{"actor":r.actor,"action":r.action,"resource":r.resource,"detail":r.detail,"created_at":r.created_at.isoformat()} for r in db.query(models.AuditEvent).order_by(models.AuditEvent.created_at.desc()).limit(200).all()]
