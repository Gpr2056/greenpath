from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="developer")  # admin, team_lead, developer
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    created_at = Column(DateTime, default=utc_now)

    team = relationship("Team", back_populates="members")

class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, index=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now)

    members = relationship("User", back_populates="team")
    services = relationship("Service", back_populates="team")
    carbon_budgets = relationship("CarbonBudget", back_populates="team", cascade="all, delete-orphan")
    water_budgets = relationship("WaterBudget", back_populates="team", cascade="all, delete-orphan")

class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    repo_url = Column(String(255), nullable=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    tier = Column(String(20), default="standard")  # critical, standard, batch
    deadline_hours = Column(Float, default=4.0)
    flexibility_pct = Column(Float, default=50.0)
    expected_duration_seconds = Column(Float, default=300.0)
    deferrable = Column("is_deferrable", Boolean, default=True, nullable=False)
    carbon_cap_gco2e = Column(Float, default=500.0)
    water_cap_liters = Column(Float, nullable=True)
    preferred_region = Column(String(50), default="us-east-1")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    team = relationship("Team", back_populates="services")
    pipeline_runs = relationship("PipelineRun", back_populates="service", cascade="all, delete-orphan")

    @property
    def team_name(self):
        return self.team.name if self.team else None

class CarbonBudget(Base):
    __tablename__ = "carbon_budgets"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    period = Column(String(20), default="monthly")  # monthly, quarterly
    allocated_gco2e = Column(Float, nullable=False)
    consumed_gco2e = Column(Float, default=0.0)
    slo_burn_threshold = Column(Float, default=0.85)  # Alert when 85% reached
    status = Column(String(20), default="OK")  # OK, WARNING, BREACHED
    start_date = Column(DateTime, default=utc_now)
    end_date = Column(DateTime, nullable=True)

    team = relationship("Team", back_populates="carbon_budgets")

class WaterBudget(Base):
    __tablename__ = "water_budgets"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    period = Column(String(20), default="monthly")
    allocated_liters = Column(Float, nullable=False)
    consumed_liters = Column(Float, default=0.0)
    slo_burn_threshold = Column(Float, default=0.85)
    status = Column(String(20), default="OK")
    start_date = Column(DateTime, default=utc_now)
    end_date = Column(DateTime, nullable=True)

    team = relationship("Team", back_populates="water_budgets")

class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(100), unique=True, index=True, nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    team_name = Column(String(50), index=True, nullable=False)
    branch = Column(String(50), default="main")
    commit_sha = Column(String(64), nullable=True)
    status = Column(String(30), default="SUCCESS")  # SUCCESS, DEFERRED, FAILED, RUNNING
    decision = Column(String(30), default="NOT_EVALUATED")  # RUN_NOW, DEFER, DENY, NOT_EVALUATED, NOT_APPLICABLE

    duration_seconds = Column(Float, default=0.0)
    cpu_utilization_pct = Column(Float, default=45.0)
    energy_it_kwh = Column(Float, default=0.0)
    energy_total_kwh = Column(Float, default=0.0)

    # Execution region
    baseline_region = Column(String(50), default="us-east-1")
    execution_region = Column(String(50), default="us-east-1")
    instance_type = Column(String(50), default="t3.medium")

    # Carbon Metrics
    carbon_intensity_gco2e_per_kwh = Column(Float, default=0.0)
    carbon_consumed_gco2e = Column(Float, default=0.0)
    baseline_carbon_gco2e = Column(Float, default=0.0)
    carbon_saved_gco2e = Column(Float, default=0.0)
    carbon_savings_pct = Column(Float, default=0.0)

    # Water Metrics
    water_site_liters = Column(Float, default=0.0)
    water_source_liters = Column(Float, default=0.0)
    water_total_liters = Column(Float, default=0.0)
    baseline_water_liters = Column(Float, default=0.0)
    water_saved_liters = Column(Float, default=0.0)
    water_savings_pct = Column(Float, default=0.0)
    water_scarcity_impact_liters = Column(Float, default=0.0)
    wue_source_l_per_kwh = Column(Float, default=0.0)

    # Additive raw metadata JSON
    carbon_metrics = Column(JSON, default=dict)
    water_metrics = Column(JSON, default=dict)

    created_at = Column(DateTime, default=utc_now)
    completed_at = Column(DateTime, nullable=True)

    service = relationship("Service", back_populates="pipeline_runs")

class DeferralRecord(Base):
    __tablename__ = "deferral_records"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(100), index=True, nullable=False)
    service_name = Column(String(100), nullable=False)
    defer_reason = Column(String(255), nullable=False)
    original_arrival_time = Column(DateTime, default=utc_now)
    scheduled_execution_time = Column(DateTime, nullable=False)
    deadline_at = Column(DateTime, nullable=True)
    expected_duration_seconds = Column(Float, default=300.0, nullable=False)
    execution_region = Column(String(50), default="unknown")
    commit_sha = Column(String(64), nullable=True)
    delay_hours = Column(Float, default=0.0)
    predicted_carbon_saving_pct = Column(Float, default=0.0)
    predicted_water_saving_pct = Column(Float, default=0.0)
    status = Column(String(20), default="SCHEDULED")  # SCHEDULED, DISPATCHED, COMPLETED, FAILED, EXPIRED

class ForecastLog(Base):
    __tablename__ = "forecast_logs"

    id = Column(Integer, primary_key=True, index=True)
    region = Column(String(50), index=True, nullable=False)
    timestamp = Column(DateTime, default=utc_now)
    forecast_carbon_intensity = Column(Float, nullable=False)
    actual_carbon_intensity = Column(Float, nullable=True)
    forecast_water_intensity = Column(Float, nullable=False)
    actual_water_intensity = Column(Float, nullable=True)
    error_carbon_pct = Column(Float, nullable=True)
