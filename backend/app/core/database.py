from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema_compatibility():
    """Add newly introduced nullable/defaulted Job fields to existing dev DBs.

    create_all() creates new tables but does not alter existing ones. This small
    compatibility migration keeps existing local PostgreSQL volumes usable.
    """
    from sqlalchemy import inspect, text
    inspector = inspect(engine)
    if "jobs" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("jobs")}
    additions = {
        "eligibility_text": "VARCHAR(500) NOT NULL DEFAULT 'Not verified'",
        "eligibility_status": "VARCHAR(40) NOT NULL DEFAULT 'unknown'",
        "visa_sponsorship": "VARCHAR(40) NOT NULL DEFAULT 'unknown'",
    }
    # Existing local development databases need additive columns for the
    # application-review package. New tables are created by metadata.create_all.
    if "application_drafts" in inspector.get_table_names():
        draft_columns = {column["name"] for column in inspector.get_columns("application_drafts")}
        draft_additions = {
            "tailored_resume": "TEXT NOT NULL DEFAULT ''",
            "application_checklist": "JSON NOT NULL DEFAULT '{}'",
        }
    else:
        draft_columns, draft_additions = set(), {}
    with engine.begin() as connection:
        for name, definition in additions.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE jobs ADD COLUMN {name} {definition}"))
        for name, definition in draft_additions.items():
            if name not in draft_columns:
                connection.execute(text(f"ALTER TABLE application_drafts ADD COLUMN {name} {definition}"))
