from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from app.api import routes_gate, routes_services
from app.core.database import Base, migrate_deferral_record_columns, migrate_service_workload_columns
from app.models.models import Service, Team
from app.schemas.schemas import GateCheckRequest, ServiceCreate, ServiceOut
import app.services.gate_service as gate_service_module


@pytest.mark.asyncio
async def test_service_configuration_can_be_created_edited_retrieved_and_used_by_gate(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    db.add_all([Team(name="catalog-team"), Team(name="other-team")])
    db.commit()

    created = routes_services.create_service(
        ServiceCreate(
            name="catalog-workload",
            team_name="catalog-team",
            tier="standard",
            preferred_region="ap-southeast-2",
            expected_duration_seconds=900,
            deadline_hours=3,
            flexibility_pct=60,
            deferrable=True,
        ),
        db,
    )
    created_out = ServiceOut.model_validate(created)
    assert created_out.team_name == "catalog-team"
    assert created_out.expected_duration_seconds == 900
    assert created_out.deferrable is True

    updated = routes_services.create_service(
        ServiceCreate(
            name="catalog-workload",
            team_name="other-team",
            tier="batch",
            preferred_region="eu-north-1",
            expected_duration_seconds=1800,
            deadline_hours=8,
            flexibility_pct=80,
            deferrable=True,
        ),
        db,
    )
    retrieved = ServiceOut.model_validate(routes_services.list_services(db)[0])
    assert updated.id == created.id
    assert retrieved.name == "catalog-workload"
    assert retrieved.team_name == "other-team"
    assert retrieved.tier == "batch"
    assert retrieved.preferred_region == "eu-north-1"
    assert retrieved.expected_duration_seconds == 1800
    assert retrieved.deadline_hours == 8
    assert retrieved.flexibility_pct == 80
    assert retrieved.deferrable is True

    scheduler_inputs = {}

    async def evaluate_from_catalog(**kwargs):
        scheduler_inputs.update(kwargs)
        return {
            "baseline": {"carbon_intensity": 100.0, "wue_source": 1.0},
            "recommended": {
                "region": kwargs["current_region"],
                "scheduled_time": datetime.now(timezone.utc),
                "delay_hours": 0.0,
                "is_deferred": False,
                "carbon_saving_pct": 0.0,
                "water_saving_pct": 0.0,
            },
        }

    monkeypatch.setattr(gate_service_module.scheduler, "evaluate_scheduling_options", evaluate_from_catalog)
    gate_result = await routes_gate.check_gate(
        GateCheckRequest(
            service_name="catalog-workload",
            team_name="wrong-team",
            branch="config-test",
            tier="critical",
            preferred_region="us-east-1",
            deadline_hours=0.1,
            flexibility_pct=0,
            estimated_duration_seconds=10,
            deferrable=False,
        ),
        db,
    )
    assert gate_result.recommended_region == "eu-north-1"
    assert scheduler_inputs == {"current_region": "eu-north-1", "deadline_hours": 6.0}

    db.close()
    engine.dispose()


def test_critical_service_is_saved_as_nondeferrable():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    db.add(Team(name="catalog-team"))
    db.commit()
    service = routes_services.create_service(
        ServiceCreate(name="critical-workload", team_name="catalog-team", tier="critical"),
        db,
    )
    assert service.deferrable is False
    db.close()
    engine.dispose()


def test_service_migration_preserves_existing_policy_values():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE services (id INTEGER PRIMARY KEY, name VARCHAR(100), tier VARCHAR(20), preferred_region VARCHAR(50), deadline_hours FLOAT, flexibility_pct FLOAT)"))
        connection.execute(text("INSERT INTO services VALUES (1, 'critical-old', 'critical', 'us-east-1', 1.0, 0.0)"))
        connection.execute(text("INSERT INTO services VALUES (2, 'standard-old', 'standard', 'ap-southeast-2', 4.0, 50.0)"))

    migrate_service_workload_columns(engine)
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT tier, preferred_region, deadline_hours, flexibility_pct, expected_duration_seconds, is_deferrable FROM services ORDER BY id")).all()
    assert rows == [
        ("critical", "us-east-1", 1.0, 0.0, 300.0, 0),
        ("standard", "ap-southeast-2", 4.0, 50.0, 300.0, 1),
    ]
    engine.dispose()


def test_deferral_migration_adds_expected_duration_to_existing_records():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE deferral_records (id INTEGER PRIMARY KEY, run_id VARCHAR(100), service_name VARCHAR(100), defer_reason VARCHAR(255), scheduled_execution_time DATETIME, status VARCHAR(20))"))
        connection.execute(text("INSERT INTO deferral_records VALUES (1, 'existing-run', 'workload', 'reason', '2026-01-01 00:00:00', 'SCHEDULED')"))

    migrate_deferral_record_columns(engine)
    columns = {column["name"] for column in inspect(engine).get_columns("deferral_records")}
    assert "expected_duration_seconds" in columns
    with engine.connect() as connection:
        duration = connection.execute(text("SELECT expected_duration_seconds FROM deferral_records WHERE id = 1")).scalar_one()
    assert duration == 300.0
    engine.dispose()


def test_github_workflow_sends_service_identity_and_leaves_policy_to_catalog():
    workflow_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "greenpath.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    payload_line = next(line for line in workflow.splitlines() if "PAYLOAD=$(python3 -c" in line)

    assert 'os.environ["GATE_SERVICE_NAME"]' in payload_line
    assert 'os.environ["GATE_TEAM_NAME"]' in payload_line
    assert "GATE_SERVICE_NAME=$(awk" in workflow
    assert "GATE_TEAM_NAME=$(awk" in workflow
    for policy_field in (
        "tier",
        "preferred_region",
        "deadline_hours",
        "flexibility_pct",
        "estimated_duration_seconds",
        "deferrable",
    ):
        assert f'"{policy_field}"' not in payload_line
