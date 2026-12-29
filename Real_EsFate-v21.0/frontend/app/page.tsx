'use client';
import {useCallback,useEffect,useMemo,useRef,useState} from "react";
import mapboxgl from "mapbox-gl";
type View="investor"|"resident"|"researcher"|"city";
type Metric="median_gross_rent"|"median_household_income"|"median_home_value"|"population_total";
type ContextRow={indicator:string;value:number;unit:string;source:string;source_status:string;reference_period:string;margin_of_error?:number|null;name?:string};
const API=process.env.NEXT_PUBLIC_API_URL||"http://localhost:8000";
const METRICS:Record<Metric,{label:string;unit:string;thresholds:number[];format:(n:number)=>string}>={
 median_gross_rent:{label:"Median gross rent",unit:"$/month",thresholds:[500,800,1100,1400,1800],format:n=>"$"+Math.round(n).toLocaleString("en-US")},
 median_household_income:{label:"Median household income",unit:"$/year",thresholds:[25000,40000,55000,75000,100000],format:n=>"$"+Math.round(n).toLocaleString("en-US")},
 median_home_value:{label:"Median home value",unit:"USD",thresholds:[50000,100000,175000,275000,400000],format:n=>"$"+Math.round(n).toLocaleString("en-US")},
 population_total:{label:"Population",unit:"people",thresholds:[500,1000,2000,3500,5000],format:n=>Math.round(n).toLocaleString("en-US")}
};
const LABELS:Record<string,string>={population_total:"Population",median_household_income:"Median household income",median_gross_rent:"Median gross rent",median_home_value:"Median home value",owner_occupied_units:"Owner-occupied homes",renter_occupied_units:"Renter-occupied homes"};
function colorExpression(metric:Metric):any{return ["case",["==",["get","metric_value"],null],"#465263",["step",["get","metric_value"],"#276b67",METRICS[metric].thresholds[0],"#648d72",METRICS[metric].thresholds[1],"#b6a15d",METRICS[metric].thresholds[2],"#c77d55",METRICS[metric].thresholds[3],"#b95d55",METRICS[metric].thresholds[4],"#873f49"]];}
export default function Home(){
 const mapNode=useRef<HTMLDivElement>(null),mapRef=useRef<mapboxgl.Map|null>(null);
 const [view,setView]=useState<View>("investor"),[metric,setMetric]=useState<Metric>("median_gross_rent"),[geo,setGeo]=useState(""),[context,setContext]=useState<ContextRow[]>([]),[assessment,setAssessment]=useState<any>(null),[mapSummary,setMapSummary]=useState<any>(null),[sources,setSources]=useState<any[]>([]),[forecast,setForecast]=useState<any>(null),[loading,setLoading]=useState(false),[error,setError]=useState(""),[ingestion,setIngestion]=useState("Preparing Pittsburgh block-group data…"),[parcelId,setParcelId]=useState(""),[parcel,setParcel]=useState<any>(null),[parcelCoverage,setParcelCoverage]=useState<any>(null),[streetCoverage,setStreetCoverage]=useState<any>(null);const metricRef=useRef<Metric>(metric);
 const [monthlyRent,setMonthlyRent]=useState("1500"),[rentGrowth,setRentGrowth]=useState("3"),[expenseRatio,setExpenseRatio]=useState("35");
 useEffect(()=>{metricRef.current=metric;},[metric]);
 const loadMapData=useCallback(async(m:mapboxgl.Map)=>{
  const activeMetric=metricRef.current;
  const r=await fetch(API+`/v1/map/geographies?level=block_group&metric=${activeMetric}`);if(!r.ok)throw new Error("Could not load block-group map data");const d=await r.json();setMapSummary(d.summary);
  const source=m.getSource("blockgroups") as mapboxgl.GeoJSONSource|undefined;if(source)source.setData(d.geojson);else m.addSource("blockgroups",{type:"geojson",data:d.geojson});
  if(!m.getLayer("blockgroup-fill")){m.addLayer({id:"blockgroup-fill",type:"fill",source:"blockgroups",minzoom:11.2,paint:{"fill-color":colorExpression(activeMetric),"fill-opacity":0.62}});m.addLayer({id:"blockgroup-line",type:"line",source:"blockgroups",minzoom:11.2,paint:{"line-color":"#d3dfeb","line-width":0.8,"line-opacity":0.58}});}
  else m.setPaintProperty("blockgroup-fill","fill-color",colorExpression(activeMetric));
 },[]);
 useEffect(()=>{fetch(API+"/v1/data-sources").then(r=>r.json()).then(x=>setSources(x.sources||[])).catch(()=>setError("The API is unavailable. Check that the backend is running."));},[]);
 useEffect(()=>{
  const token=process.env.NEXT_PUBLIC_MAPBOX_TOKEN;if(!mapNode.current||!token||mapRef.current)return;
  mapboxgl.accessToken=token;let parcelRequestId=0,streetRequestId=0;const m=new mapboxgl.Map({container:mapNode.current,style:"mapbox://styles/mapbox/dark-v11",center:[-80.0,40.445],zoom:10.7, minZoom:9,maxZoom:19,attributionControl:true});mapRef.current=m;
  m.addControl(new mapboxgl.NavigationControl({visualizePitch:true}),"top-right");m.addControl(new mapboxgl.ScaleControl({unit:"imperial"}),"bottom-left");
  m.on("load",async()=>{
   try{
    const tr=await fetch(API+"/v1/geographies?level=tract");if(!tr.ok)throw new Error("Pittsburgh tract boundaries unavailable");const td=await tr.json();
    m.addSource("tracts",{type:"geojson",data:td});m.addLayer({id:"tract-fill",type:"fill",source:"tracts",maxzoom:11.2,paint:{"fill-color":"#53657a","fill-opacity":0.18}});m.addLayer({id:"tract-line",type:"line",source:"tracts",maxzoom:11.2,paint:{"line-color":"#a9bacb","line-width":1.1,"line-opacity":0.65}});
    const refreshStreets=async()=>{
    const requestId=++streetRequestId;
    if(m.getZoom()<13){streetRequestId++;if(m.getLayer("street-lines"))m.setLayoutProperty("street-lines","visibility","none");if(m.getLayer("street-labels"))m.setLayoutProperty("street-labels","visibility","none");return;}
    const b=m.getBounds(),bbox=[b.getWest(),b.getSouth(),b.getEast(),b.getNorth()].map(v=>v.toFixed(6)).join(",");
    const sr=await fetch(API+"/v1/streets/geojson?bbox="+encodeURIComponent(bbox));const sd=await sr.json();if(requestId!==streetRequestId)return;if(!sr.ok)throw new Error(sd.detail?.detail||sd.detail?.message||"Street centerline request failed");
    setStreetCoverage(sd.metadata);
    const ss=m.getSource("streets") as mapboxgl.GeoJSONSource|undefined;if(ss)ss.setData(sd);else{m.addSource("streets",{type:"geojson",data:sd});m.addLayer({id:"street-lines",type:"line",source:"streets",minzoom:13,paint:{"line-color":"#8da7b4","line-width":1.15,"line-opacity":0.62}});m.addLayer({id:"street-labels",type:"symbol",source:"streets",minzoom:14,layout:{"symbol-placement":"line","text-field":["coalesce",["get","FULL_NAME"],["get","ST_NAME"]],"text-size":9,"text-font":["Open Sans Regular","Arial Unicode MS Regular"],"text-max-angle":35},paint:{"text-color":"#d3e0e5","text-halo-color":"#101a23","text-halo-width":1.2}});}
    if(m.getLayer("street-lines"))m.setLayoutProperty("street-lines","visibility","visible");if(m.getLayer("street-labels"))m.setLayoutProperty("street-labels","visibility","visible");
   };
    const refreshParcels=async()=>{
    const requestId=++parcelRequestId;
    if(m.getZoom()<15){parcelRequestId++;if(m.getLayer("parcel-fill"))m.setLayoutProperty("parcel-fill","visibility","none");if(m.getLayer("parcel-line"))m.setLayoutProperty("parcel-line","visibility","none");return;}
    const b=m.getBounds(),bbox=[b.getWest(),b.getSouth(),b.getEast(),b.getNorth()].map(v=>v.toFixed(6)).join(",");
    const pr=await fetch(API+"/v1/parcels/geojson?bbox="+encodeURIComponent(bbox));const pd=await pr.json();if(requestId!==parcelRequestId)return;if(!pr.ok)throw new Error(pd.detail?.detail||pd.detail?.message||"Parcel boundary request failed");
    setParcelCoverage(pd.metadata);
    const ps=m.getSource("parcels") as mapboxgl.GeoJSONSource|undefined;if(ps)ps.setData(pd);else{m.addSource("parcels",{type:"geojson",data:pd});m.addLayer({id:"parcel-fill",type:"fill",source:"parcels",minzoom:15,paint:{"fill-color":"#93bdb0","fill-opacity":0.035}});m.addLayer({id:"parcel-line",type:"line",source:"parcels",minzoom:15,paint:{"line-color":"#a9c6bd","line-width":0.65,"line-opacity":0.72}});}
    if(m.getLayer("parcel-fill"))m.setLayoutProperty("parcel-fill","visibility","visible");if(m.getLayer("parcel-line"))m.setLayoutProperty("parcel-line","visibility","visible");
   };
   m.on("moveend",()=>{refreshStreets().catch(e=>setError(e.message));refreshParcels().catch(e=>setError(e.message));});
   const handleMapClick=(e:any)=>{
    const layers=["parcel-fill","blockgroup-fill","tract-fill"].filter(id=>m.getLayer(id)&&m.getLayoutProperty(id,"visibility")!=="none");
    const hits=m.queryRenderedFeatures(e.point,{layers});
    const parcelFeature:any=hits.find(x=>x.layer?.id==="parcel-fill");
    if(parcelFeature){const pin=String(parcelFeature.properties?.PIN||"");if(pin){setParcelId(pin.toUpperCase());if(pin.length===16){fetch(API+"/v1/parcels/"+pin).then(r=>r.json()).then(d=>{if(d.provider_response)setParcel(d);else setError(d.detail?.message||"Parcel detail lookup failed");}).catch(err=>setError(err.message));}}return;}
    const f:any=hits.find(x=>x.layer?.id==="blockgroup-fill")||hits.find(x=>x.layer?.id==="tract-fill");const id=String(f?.properties?.tract_id||"");if(id)setGeo(id);
   };
   m.on("click",handleMapClick);
   m.on("mouseenter","tract-fill",()=>m.getCanvas().style.cursor="pointer");m.on("mouseleave","tract-fill",()=>m.getCanvas().style.cursor="");
   await loadMapData(m);
   m.on("mouseenter","blockgroup-fill",()=>m.getCanvas().style.cursor="pointer");m.on("mouseleave","blockgroup-fill",()=>m.getCanvas().style.cursor="");
   const s=await fetch(API+`/v1/map/geographies?level=block_group&metric=${metricRef.current}`);const sd=await s.json();
   if((sd.summary?.observed||0)===0||sd.summary?.refresh_required){setIngestion("Loading current official ACS estimates for Pittsburgh block groups…");const ing=await fetch(API+"/v1/ingestion/acs-batch/block-groups",{method:"POST"});const result=await ing.json();if(!ing.ok)throw new Error(result.detail?.detail||result.detail?.message||"Census block-group ingestion failed");setIngestion(`Loaded ${result.returned} of ${result.requested} block groups from ${result.reference_period}.`);await loadMapData(m);}
   else setIngestion(`${sd.summary.observed} block groups have stored observations for this layer.`);
   }catch(e:any){setIngestion("Map data is incomplete; geography boundaries remain available.");setError(e.message);}
  });
  return()=>{parcelRequestId++;streetRequestId++;m.remove();mapRef.current=null;};
 },[loadMapData]);
 useEffect(()=>{const m=mapRef.current;if(m?.isStyleLoaded())loadMapData(m).catch(e=>setError(e.message));},[metric,loadMapData]);
 useEffect(()=>{if(!geo)return;let cancelled=false;setLoading(true);setError("");setContext([]);setAssessment(null);setForecast(null);(async()=>{
  try{
   const [cr,ar]=await Promise.all([fetch(API+"/v1/context/"+geo),fetch(API+"/v1/assessments/"+geo)]);if(!cr.ok||!ar.ok)throw new Error("Could not retrieve selected geography records");
   const [cd,ad]=await Promise.all([cr.json(),ar.json()]);if(cancelled)return;let rows=cd.observations||[];
   if(!rows.length){const ir=await fetch(API+"/v1/ingestion/acs/"+geo,{method:"POST"});const id=await ir.json();if(!ir.ok)throw new Error(id.detail?.detail||id.detail?.message||"Census retrieval failed");const rr=await fetch(API+"/v1/context/"+geo);const rd=await rr.json();rows=rd.observations||[];}
   if(!cancelled){setContext(rows);setAssessment(ad);setIngestion(`Loaded ${rows.length} descriptive measures for ${geo}.`);}
  }catch(e:any){if(!cancelled)setError(e.message);}finally{if(!cancelled)setLoading(false);}
 })();return()=>{cancelled=true;};},[geo]);
 const selectedName=context.find(x=>x.indicator==="population_total")?.name||geo;
 const calc=useMemo(()=>{const rent=Math.max(0,Number(monthlyRent)||0),growth=(Number(rentGrowth)||0)/100,expense=Math.min(1,Math.max(0,(Number(expenseRatio)||0)/100)),annual=rent*12,projected=annual*Math.pow(1+growth,5);return {annual,projected,noi:annual*(1-expense),projectedNoi:projected*(1-expense)};},[monthlyRent,rentGrowth,expenseRatio]);
 async function requestForecast(){if(!geo)return;setLoading(true);setError("");try{const r=await fetch(API+"/v1/forecasts",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({geography_id:geo,target:"median_gross_rent",horizon_years:1})});const d=await r.json();if(!r.ok)throw new Error(d.detail?.message||"Forecast request failed");setForecast(d);}catch(e:any){setError(e.message);}finally{setLoading(false);}}
 async function lookupParcel(){setParcel(null);setError("");try{const r=await fetch(API+"/v1/parcels/"+parcelId);const d=await r.json();if(!r.ok)throw new Error(d.detail?.message||d.detail||"Parcel lookup failed");setParcel(d);}catch(e:any){setError(e.message);}}
 const score=assessment?.assessment?.appreciation;
 return <main className="app-shell">
  <header className="topbar"><div className="brandmark">U<span>I</span></div><div className="brandcopy"><div className="brandname">URBAN INTELLIGENCE</div><div className="brandmeta">PITTSBURGH · LAND & NEIGHBORHOOD RESEARCH</div></div><div className="top-status"><i/> Evidence-first · {ingestion}</div></header>
  <section className="workspace"><div className="map-wrap"><div ref={mapNode} className="map-canvas"/>{!process.env.NEXT_PUBLIC_MAPBOX_TOKEN&&<div className="map-overlay"><h2>Mapbox token required</h2><p>Add NEXT_PUBLIC_MAPBOX_TOKEN to frontend/.env.local.</p></div>}
   <div className="map-controls"><label htmlFor="metric">MAP LAYER</label><select id="metric" value={metric} onChange={e=>setMetric(e.target.value as Metric)}>{Object.entries(METRICS).map(([k,v])=><option key={k} value={k}>{v.label}</option>)}</select><div className="legend"><span>LOW</span><i className="swatch s1"/><i className="swatch s2"/><i className="swatch s3"/><i className="swatch s4"/><i className="swatch s5"/><span>HIGH</span><i className="swatch missing"/><span>NO DATA</span></div><div className="map-hint">Zoom in to explore block groups, street names, building outlines, and individual parcel boundaries. Higher values are not automatically better.</div></div>
   <div className="map-footer"><span>{mapSummary?mapSummary.observed+" / "+mapSummary.geographies+" block groups with data":"Loading map coverage"}</span><span>{streetCoverage?`${streetCoverage.returned} street segments`:"Zoom to street scale for street data"} · {parcelCoverage?`${parcelCoverage.returned} parcels${parcelCoverage.truncated?" · capped":""}`:"zoom closer for parcel boundaries"} · {metric.replaceAll("_"," ")}</span></div>
  </div>
  <aside className="sidepanel"><div className="panel-head"><div className="eyebrow">LAND INTELLIGENCE</div><h1>Understand the ground beneath the numbers.</h1><p>Explore properties, blocks, streets, and neighborhood change through traceable public evidence.</p></div>
   <nav className="view-tabs">{(["investor","resident","city","researcher"] as View[]).map(v=><button key={v} className={view===v?"active":""} onClick={()=>setView(v)}>{v==="city"?"Planner":v[0].toUpperCase()+v.slice(1)}</button>)}</nav>
   <section className="selected-card"><div className="eyebrow">SELECTED GEOGRAPHY</div><div className="selected-title">{geo?selectedName:"Choose an area on the map"}</div><div className="geo-meta">{geo?(geo.length===12?"Census block group · "+geo:"Census tract · "+geo):"Zoom in and select a block group for finer detail."}</div>{loading&&<div className="loading-line">Retrieving verified observations…</div>}</section>
   {geo&&assessment&&<section className="section"><div className="section-title">Opportunity assessment</div><div className="score-note"><strong>{score?.score!=null?score.score+"/100":"Not enough verified indicators"}</strong><p>{score?.interpretation||"The system will not calculate an opportunity score until the required historical and local indicators are available and validated."}</p><small>{score?.status||"insufficient_data"} · no fabricated score</small></div></section>}
   {geo&&<section className="section"><div className="section-title">Observed neighborhood context</div>{context.length?context.map(row=><div className="measure" key={row.indicator}><div><strong>{LABELS[row.indicator]||row.indicator}</strong><small>{row.reference_period} · {row.source_status}</small></div><div className="measure-value">{METRICS[row.indicator as Metric]?.format(row.value)||Math.round(row.value).toLocaleString("en-US")}</div>{row.margin_of_error!=null&&<small className="moe">Margin of error: ±{Math.round(row.margin_of_error).toLocaleString("en-US")}</small>}</div>):<p className="muted">No source observations are available for this geography yet.</p>}</section>}
   {view==="investor"&&<section className="section"><div className="section-title">Rental income scenario calculator</div><p className="muted">Change the assumptions to see the arithmetic. This is a property-level scenario, not a neighborhood forecast or a guaranteed return.</p><label className="field">Current monthly rent ($)<input value={monthlyRent} onChange={e=>setMonthlyRent(e.target.value)} inputMode="decimal"/></label><label className="field">Assumed annual rent growth (%)<input value={rentGrowth} onChange={e=>setRentGrowth(e.target.value)} inputMode="decimal"/></label><label className="field">Operating expenses (% of rent)<input value={expenseRatio} onChange={e=>setExpenseRatio(e.target.value)} inputMode="decimal"/></label><div className="calc-grid"><div><small>Current annual gross rent</small><strong>{calc.annual.toLocaleString("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0})}</strong></div><div><small>Current illustrative NOI</small><strong>{calc.noi.toLocaleString("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0})}</strong></div><div><small>Year-5 gross rent scenario</small><strong>{calc.projected.toLocaleString("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0})}</strong></div><div><small>Year-5 illustrative NOI</small><strong>{calc.projectedNoi.toLocaleString("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0})}</strong></div></div><p className="fineprint">NOI estimate excludes financing, taxes, capital expenditures, vacancy assumptions, and transaction costs unless included in your expense ratio. No property valuation or dividend is implied.</p></section>}
   {view==="city"&&<section className="section"><div className="section-title">Planning interpretation</div><p className="plain">Use these measurements to understand current neighborhood conditions—not to assume why they happened.</p><div className="insight"><strong>What the evidence can tell us</strong><p>Current population, income, rent, housing value, and tenure estimates, at the geographic level where Census publishes them.</p></div><div className="insight"><strong>What planners still need</strong><p>Longitudinal rent-to-income changes, permits, affordable-unit supply, eviction filings, code violations, infrastructure access, and community input.</p></div><div className="insight"><strong>Potential planning questions</strong><p>Where is housing cost burden elevated? Where is supply constrained? Which blocks need safer access, infrastructure investment, or preservation attention?</p></div></section>}
   {view==="resident"&&<section className="section"><div className="section-title">What this means locally</div><p className="plain">These estimates describe an area, not any individual household. They can help start questions about housing costs, neighborhood investment, services, and displacement risk.</p><div className="insight"><strong>Look for both benefits and pressures</strong><p>New investment can improve buildings and services while also increasing housing pressure. We will not label a neighborhood as improving without showing who benefits and who may be burdened.</p></div></section>}
   {view==="researcher"&&<section className="section"><div className="section-title">Method and provenance</div><p className="plain">Each observation retains source, reference period, retrieval time, status, and Census margin of error when available.</p>{sources.map(s=><div className="source-row" key={s.id}><strong>{s.name}</strong><small>{s.status} · {s.coverage}</small></div>)}</section>}
   {geo&&<section className="section"><div className="section-title">Forecast readiness</div><p className="muted">Forecasts are only produced when enough historical observations exist. One ACS five-year estimate is a level, not a time series.</p><button className="secondary-btn" onClick={requestForecast} disabled={loading}>Check 1-year rent forecast readiness</button>{forecast&&<div className="forecast-result"><strong>{forecast.status==="insufficient_data"?"Not enough historical data":"Forecast result"}</strong><p>{forecast.status==="insufficient_data"?`The system has ${forecast.observations_available} annual observations; it requires at least ${forecast.observations_required}. No forecast was invented.`:JSON.stringify(forecast)}</p></div>}</section>}
   {parcel&&<section className="section"><div className="section-title">Selected parcel</div><p className="plain">Parcel {parcelId} · County property records retrieved from WPRDC.</p><small className="muted">Available data groups: {Object.keys(parcel.provider_response?.results?.[0]?.data||{}).join(", ")||"Provider returned no dataset groups."}</small></section>}
   <section className="section parcel-section"><div className="section-title">Individual parcel lookup</div><p className="muted">Look up a 16-character Allegheny County parcel identifier. Parcel outlines load at street-level zoom; parcel-specific analytical scores are still under development.</p><div className="parcel-search"><input value={parcelId} onChange={e=>setParcelId(e.target.value.toUpperCase().replace(/[^A-Z0-9]/g,"").slice(0,16))} placeholder="16-character parcel ID" inputMode="numeric"/><button onClick={lookupParcel} disabled={parcelId.length!==16}>Find</button></div>{parcel&&<pre className="parcel-result">{JSON.stringify(parcel.provider_response?.results?.[0]||parcel.provider_response,null,2)}</pre>}</section>
   <footer className="panel-footer"><span>{ingestion}</span><span>Data coverage is not the same as analytical confidence. Missing values are never filled with fabricated scores.</span></footer>
   {error&&<div className="error-banner">{error}</div>}
  </aside></section>
 </main>;
}
