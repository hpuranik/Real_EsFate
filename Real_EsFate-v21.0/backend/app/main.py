from __future__ import annotations
import json,secrets,time,uuid
from collections import defaultdict,deque
from pathlib import Path
from datetime import datetime,timezone
from fastapi import FastAPI,Depends,Header,HTTPException,Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .config import settings
from .db import Base,engine,get_db,check_database
from . import models
from .schemas import SimulationRequest,ForecastRequest,ScenarioRequest,ValidationRequest
from .analytics import assess,simulate,stable_seed,forecast,evaluate
from .sources import SOURCE_CATALOG,fetch_acs_tract
Base.metadata.create_all(bind=engine)
app=FastAPI(title="Urban Intelligence API",version="21.1.0",description="Evidence-first Pittsburgh neighborhood intelligence.")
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
def valid_geo(g):
    if not g.isdigit() or len(g)!=11 or not g.startswith("42003"):raise HTTPException(404,"Expected an 11-digit Allegheny County, PA census tract GEOID")
    return g
def geojson():
    root=Path(__file__).resolve().parents[3]
    candidates=[root/"Real_EsFate-v19.1/backend/data/pittsburgh-tracts.json",root/"Real_EsFate-v19.1/frontend/data/pittsburgh-tracts.json"]
    for p in candidates:
        if p.exists():return json.loads(p.read_text())
    return {"type":"FeatureCollection","features":[]}
def require_known_geo(geography_id):
    valid_geo(geography_id)
    if not any(str(f.get("properties",{}).get("tract_id"))==geography_id for f in geojson().get("features",[])):
        raise HTTPException(404,"Tract is not in the configured Pittsburgh boundary dataset")
    return geography_id
@app.get("/")
def root():return {"service":"Urban Intelligence API","version":"21.1.0","docs":"/docs"}
@app.get("/health")
def health():return {"status":"healthy","version":"21.1.0","data_mode":settings.data_mode,"database_connected":check_database()}
@app.get("/v1/geographies")
def geographies():return geojson()
@app.get("/v1/geographies/{geography_id}")
def geography(geography_id:str):
    require_known_geo(geography_id)
    for f in geojson().get("features",[]):
        if str(f.get("properties",{}).get("tract_id"))==geography_id:return f
    raise HTTPException(404,"Geography not found")
@app.get("/v1/data-sources")
def sources():return {"sources":SOURCE_CATALOG,"note":"Live status is assigned to an individual observation only after a successful provider response."}
def serialize_context(row):
    return {"indicator":row.indicator,"value":row.value,"unit":row.unit,"source":row.source,"source_status":row.source_status,"reference_period":row.reference_period,"retrieved_at":row.retrieved_at.isoformat() if row.retrieved_at else None}
@app.get("/v1/context/{geography_id}")
def context(geography_id:str,db:Session=Depends(get_db)):
    require_known_geo(geography_id)
    rows=db.query(models.ContextObservation).filter_by(geography_id=geography_id).order_by(models.ContextObservation.indicator).all()
    return {"geography_id":geography_id,"observations":[serialize_context(x) for x in rows],"count":len(rows),"status":"loaded" if rows else "not_ingested"}
@app.get("/v1/assessments/{geography_id}")
def assessment(geography_id:str,db:Session=Depends(get_db)):
    require_known_geo(geography_id); rows=db.query(models.Observation).filter_by(geography_id=geography_id).all()
    obs=[{"indicator":x.indicator,"construct":x.construct,"value":x.value,"normalized_value":x.normalized_value,"unit":x.unit,"source":x.source,"source_status":x.source_status,"source_measurement_id":x.source_measurement_id,"reference_period":x.reference_period,"retrieved_at":x.retrieved_at.isoformat()} for x in rows]
    result=assess(obs,geography_id,settings.data_mode)
    result["context_observation_count"]=db.query(models.ContextObservation).filter_by(geography_id=geography_id).count()
    return result
@app.post("/v1/forecasts")
def create_forecast(r:ForecastRequest):
    require_known_geo(r.geography_id)
    return forecast([],r.target,r.geography_id,r.horizon_years)
@app.post("/v1/simulations")
def create_simulation(r:SimulationRequest,db:Session=Depends(get_db)):
    require_known_geo(r.geography_id); cfg=r.model_dump(exclude={"seed"}); seed=r.seed if r.seed is not None else stable_seed(cfg); result=simulate(cfg,seed); rid=uuid.uuid4().hex
    db.add(models.SimulationRun(id=rid,geography_id=r.geography_id,seed=seed,config_json=cfg,result_json=result)); db.commit()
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
    delta=sum(float(v) for v in r.assumptions.values()); cfg={"starting_value":100.,"annual_growth_mean":max(-.5,min(1.,r.baseline_growth+delta)),"annual_volatility":r.volatility,"years":r.years,"draws":10000}
    seed=r.seed if r.seed is not None else stable_seed({"name":r.name,**r.model_dump()})
    return {"name":r.name,"assumptions":r.assumptions,"assumption_status":"illustrative_user_supplied","scenario":simulate(cfg,seed),"comparison_note":"Conditional model output; not a causal policy estimate."}
@app.post("/v1/validation/evaluate")
def validation(r:ValidationRequest):return evaluate([x.model_dump() for x in r.rows],r.target,r.horizon_years)
@app.post("/v1/ingestion/acs/{geography_id}")
async def ingest_acs(geography_id:str,db:Session=Depends(get_db)):
    require_known_geo(geography_id)
    try:payload=await fetch_acs_tract(geography_id)
    except ValueError as e:raise HTTPException(422,str(e))
    except Exception as e:raise HTTPException(502,f"Census ACS request failed: {type(e).__name__}")
    period=payload["reference_period"]; retrieved=datetime.fromisoformat(payload["retrieved_at"])
    inserted=0; updated=0
    for indicator,measure in payload["measures"].items():
        value=measure["value"]
        if value is None:continue
        row=db.query(models.ContextObservation).filter_by(geography_id=geography_id,indicator=indicator,reference_period=period,source=payload["source"]).one_or_none()
        if row is None:
            row=models.ContextObservation(geography_id=geography_id,indicator=indicator,value=value,unit=measure["unit"],source=payload["source"],source_status="live",reference_period=period,retrieved_at=retrieved,metadata_json={"name":payload["name"],"provider_url":payload["provider_url"]})
            db.add(row); inserted+=1
        else:
            row.value=value;row.unit=measure["unit"];row.source_status="live";row.retrieved_at=retrieved;row.metadata_json={"name":payload["name"],"provider_url":payload["provider_url"]};updated+=1
    try:db.commit()
    except Exception:
        db.rollback();raise HTTPException(500,"ACS observations could not be committed to the database")
    return {"geography_id":geography_id,"name":payload["name"],"source":payload["source"],"source_status":"live","reference_period":period,"inserted":inserted,"updated":updated,"measures":payload["measures"],"limitations":payload["limitations"]}
@app.get("/v1/admin/data-status",dependencies=[Depends(admin)])
def admin_status(db:Session=Depends(get_db)):
    return {"indicator_observations_stored":db.query(models.Observation).count(),"context_observations_stored":db.query(models.ContextObservation).count(),"database_connected":check_database(),"sources":SOURCE_CATALOG}
@app.get("/v1/admin/audit-events",dependencies=[Depends(admin)])
def audit(db:Session=Depends(get_db)):
    return [{"actor":r.actor,"action":r.action,"resource":r.resource,"detail":r.detail,"created_at":r.created_at.isoformat()} for r in db.query(models.AuditEvent).order_by(models.AuditEvent.created_at.desc()).limit(200).all()]
