import hashlib,json,math
import numpy as np
WEIGHTS={"transition":{"rent_growth":.2,"permit_activity":.2,"income_change":.2,"business_activity":.15,"lending_activity":.15,"population_change":.1},"appreciation":{"rent_growth":.2,"sale_price_growth":.25,"permit_activity":.15,"lending_activity":.15,"income_change":.15,"business_activity":.1},"displacement":{"rent_burden":.25,"rent_growth":.2,"eviction_rate":.2,"affordable_supply_loss":.2,"income_rent_gap":.15}}
def assess(observations,geography_id,data_mode="mock"):
    out={}
    for construct,weights in WEIGHTS.items():
        seen=set(); used=[]; skipped=[]; total=0.; denom=0.
        for o in observations:
            if o.get("construct")!=construct: continue
            key=o.get("source_measurement_id") or f'{o.get("source")}:{o.get("indicator")}:{o.get("reference_period")}'
            if key in seen:
                skipped.append({"indicator":o.get("indicator"),"reason":"duplicate underlying measurement"}); continue
            seen.add(key); v=o.get("normalized_value"); w=weights.get(o.get("indicator"))
            if v is None or not math.isfinite(float(v)) or not 0<=float(v)<=100 or w is None:
                skipped.append({"indicator":o.get("indicator"),"reason":"missing, invalid, or unapproved indicator"}); continue
            total+=float(v)*w; denom+=w
            used.append({k:o.get(k) for k in ("indicator","value","unit","source","source_status","reference_period","retrieved_at")})
        if not denom: out[construct]={"status":"insufficient_data","score":None,"coverage":0,"signals_used":[],"signals_skipped":skipped}; continue
        mock=any(x.get("source_status")!="live" for x in used)
        out[construct]={"status":"illustrative_mock" if mock else ("provisional_low_coverage" if denom<.5 else "provisional"),"score":round(total/denom,1),"coverage":round(denom/sum(weights.values()),3),"weights_used":round(denom,3),"signals_used":used,"signals_skipped":skipped,"interpretation":"Discovery heuristic only; not a validated forecast or investment recommendation."}
    return {"geography_id":geography_id,"model_version":"heuristic-0.1.0","assessment":out,"data_quality":{"observations_available":len(observations),"live_observations":sum(o.get("source_status")=="live" for o in observations),"mock_observations":sum(o.get("source_status")!="live" for o in observations)},"disclosure":"Transition, appreciation, and displacement are distinct constructs; scores are provisional and not causal claims."}
def stable_seed(payload):
    return int(hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()[:8],16)
def simulate(config,seed):
    rng=np.random.default_rng(seed); n=int(config["draws"]); years=int(config["years"])
    start=float(config["starting_value"]); mu=float(config["annual_growth_mean"]); sigma=float(config["annual_volatility"])
    annual=rng.normal(mu,sigma,size=(n,years)); terminal=np.maximum(start*np.prod(1+annual,axis=1),0)
    p10,p50,p90=np.percentile(terminal,[10,50,90])
    return {"seed":seed,"iterations":n,"years":years,"starting_value":start,"distribution":{"mean":round(float(np.mean(terminal)),2),"median":round(float(p50),2),"std_dev":round(float(np.std(terminal)),2),"p10":round(float(p10),2),"p50":round(float(p50),2),"p90":round(float(p90),2)},"assumptions":config,"status":"conditional_assumption_simulation","disclosure":"Conditional on user assumptions; not a forecast, appraisal, guarantee, or probability of profit."}
def forecast(history,target,geography_id,horizon):
    rows=sorted((x for x in history if x.get("value") is not None),key=lambda x:x["year"])
    if len(rows)<5:return {"status":"insufficient_data","target":target,"geography_id":geography_id,"horizon_years":horizon,"observations_required":5,"observations_available":len(rows),"forecast":None}
    years=np.array([int(x["year"]) for x in rows]); vals=np.array([float(x["value"]) for x in rows])
    if len(set(years))!=len(years) or not np.all(np.diff(years)>0):return {"status":"invalid_history","forecast":None}
    changes=np.diff(vals)/np.diff(years); drift=float(np.mean(changes)); sd=float(np.std(changes-drift,ddof=1)) if len(changes)>1 else 0.
    point=float(vals[-1]+drift*horizon); spread=1.645*sd*math.sqrt(horizon)
    return {"status":"experimental_not_validated","target":target,"geography_id":geography_id,"horizon_years":horizon,"reference_year":int(years[-1]),"model_version":"naive-drift-0.1.0","training_period":[int(years[0]),int(years[-1])],"forecast":round(point,3),"illustrative_interval_90":[round(point-spread,3),round(point+spread,3)],"validation":{"status":"not_yet_validated"},"disclosure":"Experimental baseline; not a reliable prediction."}
def evaluate(rows,target,horizon):
    def metrics(rs,k):
        if not rs:return None
        e=np.array([r[k]-r["actual"] for r in rs]); return {"n":len(rs),"mae":float(np.mean(np.abs(e))),"rmse":float(np.sqrt(np.mean(e**2)))}
    tr=[r for r in rows if r["split"]=="train"]; va=[r for r in rows if r["split"]=="validation"]; te=[r for r in rows if r["split"]=="test"]
    if not tr or not va or not te:return {"status":"rejected","reason":"Train, validation, and test splits are required."}
    tm=metrics(te,"predicted"); base=metrics(te,"baseline_predicted"); train=metrics(tr,"predicted")
    gap=tm["mae"]-train["mae"]
    return {"status":"evaluation_only_not_model_approval","target":target,"horizon_years":horizon,"training":train,"validation":metrics(va,"predicted"),"test":tm,"naive_test_baseline":base,"train_test_mae_gap":round(gap,4),"overfitting_flag":gap>max(0,train["mae"]*.5),"underfitting_flag":tm["mae"]>=base["mae"],"geographic_test_groups":sorted({r["geography_id"] for r in te}),"limitations":["Chronological splits and leakage controls must be independently enforced.","Distinct IDs alone do not prove geographic holdout.","No model is approved or called predictive by this endpoint."]}
