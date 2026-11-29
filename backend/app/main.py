from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import random
from datetime import datetime, timezone, timedelta

from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.core.security import get_password_hash
from app.models.models import User, Team, Service, CarbonBudget, WaterBudget, PipelineRun
from app.api import routes_auth, routes_gate, routes_services, routes_budgets, routes_runs, routes_metrics

def seed_initial_demo_data():
    """Seeds rich initial services, teams, budgets, and runs so the platform has real data on launch."""
    db = SessionLocal()
    try:
        if db.query(Team).count() == 0:
            print("🌱 Seeding GreenPath demo data...")

            # 1. Teams
            teams_data = [
                ("platform-core", "Core Infrastructure & Platform Team"),
                ("payments-svc", "Global Payments & Settlement"),
                ("analytics-ml", "Big Data & Machine Learning")
            ]
            teams = {}
            for t_name, t_desc in teams_data:
                team = Team(name=t_name, description=t_desc)
                db.add(team)
                db.commit()
                db.refresh(team)
                teams[t_name] = team

            # 2. Users
            admin_user = User(
                username="admin",
                email="admin@greenpath.local",
                hashed_password=get_password_hash("greenpath2026"),
                role="admin",
                team_id=teams["platform-core"].id
            )
            dev_user = User(
                username="developer",
                email="dev@greenpath.local",
                hashed_password=get_password_hash("developer123"),
                role="developer",
                team_id=teams["payments-svc"].id
            )
            db.add_all([admin_user, dev_user])

            # 3. Budgets (Carbon + Water)
            is_live = (settings.APP_MODE.upper() == "LIVE")
            for t_name, team in teams.items():
                c_alloc = 80000.0 if t_name == "analytics-ml" else 40000.0
                c_cons = 0.0 if is_live else random.uniform(8000.0, 22000.0)
                w_alloc = 1500.0 if t_name == "analytics-ml" else 800.0
                w_cons = 0.0 if is_live else random.uniform(150.0, 480.0)

                db.add(CarbonBudget(
                    team_id=team.id,
                    allocated_gco2e=c_alloc,
                    consumed_gco2e=round(c_cons, 2),
                    status="OK" if (c_cons / c_alloc) < 0.85 else "WARNING"
                ))
                db.add(WaterBudget(
                    team_id=team.id,
                    allocated_liters=w_alloc,
                    consumed_liters=round(w_cons, 2),
                    status="OK" if (w_cons / w_alloc) < 0.85 else "WARNING"
                ))

            # 4. Services
            services_data = [
                ("checkout-api", "payments-svc", "critical", 1.0, 10.0, 300.0, 25.0, "us-east-1"),
                ("fraud-detector", "payments-svc", "standard", 4.0, 50.0, 600.0, 50.0, "us-east-1"),
                ("report-generator", "analytics-ml", "batch", 12.0, 80.0, 1500.0, 120.0, "eu-north-1"),
                ("auth-gateway", "platform-core", "critical", 0.5, 5.0, 250.0, 20.0, "us-west-2")
            ]
            svc_map = {}
            for s_name, t_name, tier, deadline, flex, c_cap, w_cap, pref_reg in services_data:
                svc = Service(
                    name=s_name,
                    team_id=teams[t_name].id,
                    tier=tier,
                    deadline_hours=deadline,
                    flexibility_pct=flex,
                    carbon_cap_gco2e=c_cap,
                    water_cap_liters=w_cap,
                    preferred_region=pref_reg
                )
                db.add(svc)
                db.commit()
                db.refresh(svc)
                svc_map[s_name] = svc

            # 5. Pipeline Runs: In LIVE mode, runs only come from actual CI/CD executions!
            if not is_live:
                now = datetime.now(timezone.utc)
                for i in range(25):
                    svc_name = random.choice(list(svc_map.keys()))
                    svc = svc_map[svc_name]
                    is_deferred = (svc.tier != "critical" and random.random() > 0.45)
                    duration = random.uniform(90.0, 480.0)
                    cpu_u = random.uniform(35.0, 75.0)
                    energy_kwh = round((duration / 3600.0) * (5.0 + 20.0 * (cpu_u / 100.0)) / 1000.0, 6)

                    reg = svc.preferred_region
                    c_saved = round(random.uniform(5.0, 45.0), 2) if is_deferred else 0.0
                    c_saved_pct = round(random.uniform(15.0, 42.0), 1) if is_deferred else 0.0
                    w_saved = round(random.uniform(0.1, 1.8), 3) if is_deferred else 0.0
                    w_saved_pct = round(random.uniform(20.0, 60.0), 1) if is_deferred else 0.0

                    c_consumed = round(random.uniform(12.0, 85.0), 2)
                    w_consumed = round(random.uniform(0.08, 0.95), 3)

                    run = PipelineRun(
                        run_id=f"run_hist_{1000 + i}",
                        service_id=svc.id,
                        team_name=svc.team.name,
                        branch="main" if random.random() > 0.3 else "feature/green-opt",
                        commit_sha=f"{random.randint(1000000, 9999999):x}",
                        status="SUCCESS" if random.random() > 0.08 else "FAILED",
                        decision="DEFER" if is_deferred else "RUN_NOW",
                        duration_seconds=round(duration, 1),
                        cpu_utilization_pct=round(cpu_u, 1),
                        energy_it_kwh=energy_kwh,
                        energy_total_kwh=round(energy_kwh * 1.135, 6),
                        baseline_region="us-east-1",
                        execution_region=reg,
                        carbon_intensity_gco2e_per_kwh=320.0,
                        carbon_consumed_gco2e=c_consumed,
                        baseline_carbon_gco2e=c_consumed + c_saved,
                        carbon_saved_gco2e=c_saved,
                        carbon_savings_pct=c_saved_pct,
                        water_total_liters=w_consumed,
                        baseline_water_liters=w_consumed + w_saved,
                        water_saved_liters=w_saved,
                        water_savings_pct=w_saved_pct,
                        created_at=now - timedelta(hours=random.uniform(1, 72))
                    )
                    db.add(run)

                db.commit()
                print("✓ Seeded demo teams, services, budgets, and 25 pipeline runs successfully.")
            else:
                print("✓ LIVE MODE: Clean teams, services, and zero-baseline SLO budgets initialized. Awaiting live pipeline runs.")
    finally:
        db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create DB tables
    Base.metadata.create_all(bind=engine)
    seed_initial_demo_data()
    yield

app = FastAPI(
    title="GreenPath IDP API",
    description="Carbon- and Water-Aware Internal Developer Platform on AWS",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(routes_auth.router, prefix="/api")
app.include_router(routes_gate.router, prefix="/api")
app.include_router(routes_services.router, prefix="/api")
app.include_router(routes_budgets.router, prefix="/api")
app.include_router(routes_runs.router, prefix="/api")
app.include_router(routes_metrics.router, prefix="/api")

@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "mode": settings.APP_MODE,
        "version": settings.APP_VERSION
    }
