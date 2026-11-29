from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

# Handle SQLite connection args
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate_deferral_record_columns(bind=engine):
    """Additive migration for deferral metadata on existing SQLite installs."""
    inspector = inspect(bind)
    if "deferral_records" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("deferral_records")}
    additions = {
        "deadline_at": "DATETIME",
        "execution_region": "VARCHAR(50) NOT NULL DEFAULT 'unknown'",
        "commit_sha": "VARCHAR(64)",
        "expected_duration_seconds": "FLOAT NOT NULL DEFAULT 300.0",
    }
    with bind.begin() as connection:
        for name, declaration in additions.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE deferral_records ADD COLUMN {name} {declaration}"))


def migrate_service_workload_columns(bind=engine):
    """Add workload duration and deferrable fields to existing service catalogs."""
    inspector = inspect(bind)
    if "services" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("services")}
    with bind.begin() as connection:
        if "expected_duration_seconds" not in existing:
            connection.execute(text(
                "ALTER TABLE services ADD COLUMN expected_duration_seconds FLOAT NOT NULL DEFAULT 300.0"
            ))
        if "is_deferrable" not in existing:
            connection.execute(text(
                "ALTER TABLE services ADD COLUMN is_deferrable BOOLEAN NOT NULL DEFAULT TRUE"
            ))
            connection.execute(text(
                "UPDATE services SET is_deferrable = FALSE WHERE LOWER(tier) = 'critical'"
            ))
