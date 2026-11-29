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


def migrate_deferral_record_columns():
    """Additive migration for deferral metadata on existing SQLite installs."""
    inspector = inspect(engine)
    if "deferral_records" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("deferral_records")}
    additions = {
        "deadline_at": "DATETIME",
        "execution_region": "VARCHAR(50) NOT NULL DEFAULT 'unknown'",
        "commit_sha": "VARCHAR(64)",
    }
    with engine.begin() as connection:
        for name, declaration in additions.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE deferral_records ADD COLUMN {name} {declaration}"))
