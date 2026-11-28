from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import Service, Team
from app.schemas.schemas import ServiceCreate, ServiceOut

router = APIRouter(prefix="/services", tags=["Service Catalog"])

@router.get("", response_model=List[ServiceOut])
def list_services(db: Session = Depends(get_db)):
    return db.query(Service).all()

@router.post("", response_model=ServiceOut)
def create_service(payload: ServiceCreate, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.name == payload.team_name).first()
    if not team:
        team = Team(name=payload.team_name, description=f"Team for {payload.team_name}")
        db.add(team)
        db.commit()
        db.refresh(team)

    existing = db.query(Service).filter(Service.name == payload.name).first()
    if existing:
        # Update existing
        existing.tier = payload.tier
        existing.deadline_hours = payload.deadline_hours
        existing.flexibility_pct = payload.flexibility_pct
        existing.carbon_cap_gco2e = payload.carbon_cap_gco2e
        existing.water_cap_liters = payload.water_cap_liters
        existing.preferred_region = payload.preferred_region
        db.commit()
        db.refresh(existing)
        return existing

    new_svc = Service(
        name=payload.name,
        team_id=team.id,
        repo_url=payload.repo_url,
        tier=payload.tier,
        deadline_hours=payload.deadline_hours,
        flexibility_pct=payload.flexibility_pct,
        carbon_cap_gco2e=payload.carbon_cap_gco2e,
        water_cap_liters=payload.water_cap_liters,
        preferred_region=payload.preferred_region
    )
    db.add(new_svc)
    db.commit()
    db.refresh(new_svc)
    return new_svc
