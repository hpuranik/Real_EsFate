from app.analytics import assess,stable_seed,simulate,forecast,evaluate
def test_construct_separation_and_mock_disclosure():
    o=[{"indicator":"rent_growth","construct":"transition","normalized_value":70,"value":5,"source":"fixture","source_status":"mock","source_measurement_id":"x","reference_period":"2024"}]
    r=assess(o,"42003090100")
    assert r["assessment"]["transition"]["score"]==70
    assert r["assessment"]["appreciation"]["status"]=="insufficient_data"
    assert r["assessment"]["transition"]["status"]=="illustrative_mock"
def test_duplicate_measurement_not_double_counted():
    x={"indicator":"rent_growth","construct":"transition","normalized_value":80,"value":4,"source":"fixture","source_status":"live","source_measurement_id":"same","reference_period":"2024"}
    r=assess([x,dict(x,indicator="permit_activity")],"42003090100")
    assert r["assessment"]["transition"]["score"]==80
    assert len(r["assessment"]["transition"]["signals_skipped"])==1
def test_seed_and_simulation_reproducible():
    cfg={"starting_value":100000,"annual_growth_mean":.03,"annual_volatility":.12,"years":5,"draws":1000}
    assert stable_seed(cfg)==stable_seed(cfg)
    assert simulate(cfg,123)["distribution"]==simulate(cfg,123)["distribution"]
def test_forecast_refuses_short_history():
    assert forecast([{"year":2022,"value":100}],"rent","42003090100",3)["status"]=="insufficient_data"
def test_forecast_accepts_minimum_ordered_history_as_experimental():
    rows=[{"year":y,"value":100+y} for y in range(2019,2024)]
    assert forecast(rows,"rent","42003090100",1)["status"]=="experimental_not_validated"
def test_underfit_flag_compares_naive_baseline():
    rows=[{"geography_id":f"4200309{i:04d}","period":str(2018+i),"split":s,"actual":float(i),"predicted":float(i+10),"baseline_predicted":float(i)} for i,s in enumerate(["train","train","validation","validation","test","test"])]
    assert evaluate(rows,"rent",1)["underfitting_flag"] is True
