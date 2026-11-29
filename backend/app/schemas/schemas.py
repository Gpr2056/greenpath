from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

# --- Auth Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str

class LoginRequest(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    role: str = "developer"
    team_name: Optional[str] = None

class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str
    team_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True

# --- Service Catalog Schemas ---
class ServiceCreate(BaseModel):
    name: str
    team_name: str
    repo_url: Optional[str] = None
    tier: str = Field(default="standard", description="critical | standard | batch")
    deadline_hours: float = Field(default=4.0, ge=0)
    flexibility_pct: float = Field(default=50.0, ge=0, le=100)
    expected_duration_seconds: float = Field(default=300.0, gt=0)
    deferrable: bool = True
    carbon_cap_gco2e: float = 500.0
    water_cap_liters: Optional[float] = None
    preferred_region: str = "us-east-1"

class ServiceOut(BaseModel):
    id: int
    name: str
    team_id: int
    team_name: Optional[str] = None
    tier: str
    deadline_hours: float
    flexibility_pct: float
    expected_duration_seconds: float
    deferrable: bool
    carbon_cap_gco2e: float
    water_cap_liters: Optional[float]
    preferred_region: str
    created_at: datetime

    class Config:
        from_attributes = True

# --- Carbon & Water Gate Request/Response ---
class GateCheckRequest(BaseModel):
    service_name: str
    team_name: Optional[str] = None
    run_id: Optional[str] = None
    branch: str = "main"
    commit_sha: Optional[str] = None
    tier: Optional[str] = None
    preferred_region: Optional[str] = None
    deadline_hours: Optional[float] = Field(default=None, ge=0)
    flexibility_pct: Optional[float] = Field(default=None, ge=0, le=100)
    estimated_duration_seconds: Optional[float] = Field(default=None, gt=0)
    deferrable: Optional[bool] = None

class GateCheckResponse(BaseModel):
    decision: str  # RUN_NOW | DEFER | DENY
    reason: str
    recommended_region: str
    current_carbon_intensity: float
    current_water_intensity: float
    scheduled_time: Optional[datetime] = None
    delay_hours: float = 0.0
    estimated_carbon_savings_pct: float = 0.0
    estimated_water_savings_pct: float = 0.0
    deferral_id: Optional[int] = None

# --- Telemetry Ingestion ---
class RunTelemetryRequest(BaseModel):
    run_id: str
    service_name: str
    team_name: str
    branch: str = "main"
    commit_sha: Optional[str] = None
    status: str = "SUCCESS"
    decision: str = "NOT_EVALUATED"
    duration_seconds: float = Field(gt=0)
    cpu_utilization_pct: float = Field(ge=0, le=100)
    cpu_count: Optional[int] = Field(default=None, gt=0)
    execution_region: str = "unknown"
    baseline_region: str = "unknown"
    instance_type: str = "unknown"
    workload_type: str = "unknown"
    measurement_source: str = "unspecified"
    pipeline_wall_duration_seconds: Optional[float] = Field(default=None, gt=0)
    deployment_completed: bool = False
    container_metrics: Optional[Dict[str, Any]] = None

# --- Budget & SLO Schemas ---
class TeamBudgetOut(BaseModel):
    team_name: str
    # Carbon Budget
    carbon_allocated_gco2e: float
    carbon_consumed_gco2e: float
    carbon_remaining_pct: float
    carbon_burn_rate_status: str  # OK, WARNING, BREACHED
    # Water Budget
    water_allocated_liters: Optional[float]
    water_consumed_liters: Optional[float]
    water_remaining_pct: Optional[float]
    water_burn_rate_status: Optional[str]

# --- DORA + Sustainability Summary ---
class DoraMetricsSummary(BaseModel):
    deployment_frequency_per_day: float
    lead_time_for_changes_hours: float
    change_failure_rate_pct: float
    mean_time_to_recovery_hours: float
    total_deploys: int
    total_carbon_consumed_kg: float
    total_carbon_saved_kg: float
    total_water_consumed_liters: float
    total_water_saved_liters: float
    total_water_site_liters: float = 0.0
    total_water_source_liters: float = 0.0
    avg_carbon_per_deploy_g: float
    avg_water_per_deploy_l: float
    data_mode: str = "UNKNOWN"
    carbon_data_status: str = "UNKNOWN"
    water_data_status: str = "UNKNOWN"
