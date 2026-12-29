from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, DateTime, JSON, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base

class Observation(Base):
    __tablename__="indicator_observations"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    geography_id: Mapped[str]=mapped_column(String(12),index=True)
    indicator: Mapped[str]=mapped_column(String(100),index=True)
    construct: Mapped[str]=mapped_column(String(30),index=True)
    value: Mapped[float]=mapped_column(Float)
    normalized_value: Mapped[float|None]=mapped_column(Float,nullable=True)
    unit: Mapped[str]=mapped_column(String(40),default="index")
    source: Mapped[str]=mapped_column(String(160))
    source_status: Mapped[str]=mapped_column(String(30),default="mock")
    source_measurement_id: Mapped[str]=mapped_column(String(180),index=True)
    reference_period: Mapped[str]=mapped_column(String(30))
    retrieved_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
    metadata_json: Mapped[dict]=mapped_column("metadata",JSON,default=dict)

class ContextObservation(Base):
    """Descriptive source values; deliberately excluded from scored constructs."""
    __tablename__="context_observations"
    __table_args__=(UniqueConstraint("geography_id","indicator","reference_period","source",name="uq_context_geo_indicator_period_source"),)
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    geography_id: Mapped[str]=mapped_column(String(12),index=True)
    indicator: Mapped[str]=mapped_column(String(100),index=True)
    value: Mapped[float]=mapped_column(Float)
    unit: Mapped[str]=mapped_column(String(40))
    source: Mapped[str]=mapped_column(String(160))
    source_status: Mapped[str]=mapped_column(String(30),default="live")
    reference_period: Mapped[str]=mapped_column(String(30))
    retrieved_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
    metadata_json: Mapped[dict]=mapped_column("metadata",JSON,default=dict)

class SimulationRun(Base):
    __tablename__="simulation_runs"
    id: Mapped[str]=mapped_column(String(64),primary_key=True)
    geography_id: Mapped[str]=mapped_column(String(12),index=True)
    seed: Mapped[int]=mapped_column(Integer)
    config_json: Mapped[dict]=mapped_column(JSON)
    result_json: Mapped[dict]=mapped_column(JSON)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))

class AuditEvent(Base):
    __tablename__="audit_events"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    actor: Mapped[str]=mapped_column(String(120))
    action: Mapped[str]=mapped_column(String(120))
    resource: Mapped[str]=mapped_column(String(180))
    detail: Mapped[str]=mapped_column(Text,default="")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))

class ParcelSnapshot(Base):
    """Immutable raw parcel-provider response snapshot for provenance/history."""
    __tablename__="parcel_snapshots"
    id: Mapped[str]=mapped_column(String(64),primary_key=True)
    parcel_id: Mapped[str]=mapped_column(String(20),index=True)
    source: Mapped[str]=mapped_column(String(160))
    source_status: Mapped[str]=mapped_column(String(30),default="live")
    retrieved_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),index=True)
    payload_json: Mapped[dict]=mapped_column("payload",JSON)
