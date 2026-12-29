from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Literal
class SimulationRequest(BaseModel):
    geography_id:str=Field(pattern=r"^\d{11,12}$")
    starting_value:float=Field(gt=0,le=100_000_000)
    annual_growth_mean:float=Field(ge=-.5,le=1)
    annual_volatility:float=Field(ge=0,le=1.5)
    years:int=Field(default=5,ge=1,le=5)
    draws:int=Field(default=10000,ge=1000,le=100000)
    seed:int|None=Field(default=None,ge=0,le=2**32-1)
class ForecastRequest(BaseModel):
    geography_id:str=Field(pattern=r"^\d{11,12}$")
    target:str=Field(min_length=2,max_length=80)
    horizon_years:Literal[1,3,5]
class ScenarioRequest(BaseModel):
    geography_id:str=Field(pattern=r"^\d{11,12}$")
    name:str=Field(min_length=2,max_length=100)
    assumptions:dict[str,float]
    baseline_growth:float=Field(ge=-.5,le=1)
    volatility:float=Field(ge=0,le=1.5)
    years:int=Field(default=5,ge=1,le=5)
    seed:int|None=None
class ValidationRow(BaseModel):
    geography_id:str=Field(pattern=r"^\d{11,12}$")
    period:str
    split:Literal["train","validation","test"]
    actual:float
    predicted:float
    baseline_predicted:float
class ValidationRequest(BaseModel):
    target:str
    horizon_years:Literal[1,3,5]
    rows:list[ValidationRow]=Field(min_length=6,max_length=10000)
