from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
from app.services.demo_jobs import seed_demo_jobs


def test_seed_demo_jobs_is_idempotent():
    engine = create_engine("sqlite:///:memory:")
    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(engine)
    db = TestingSession()
    try:
        first = seed_demo_jobs(db)
        second = seed_demo_jobs(db)
        assert first == {"inserted": 6, "skipped": 0, "total_demo_jobs": 6}
        assert second == {"inserted": 0, "skipped": 6, "total_demo_jobs": 6}
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()
