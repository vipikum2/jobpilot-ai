from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from app.core.database import Base
from app.models.entities import User, Job, UserJobAction


def test_user_job_actions_are_scoped_and_unique_per_user_job():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    user1 = User(email="one@example.test", password_hash="x")
    user2 = User(email="two@example.test", password_hash="x")
    job = Job(source="test", source_job_id="1", title="QA Engineer", company="Acme",
              location="Remote", remote_type="remote", description="QA role", url="https://example.test/job")
    db.add_all([user1, user2, job]); db.commit()
    db.add(UserJobAction(user_id=user1.id, job_id=job.id, is_shortlisted=True))
    db.commit()
    assert db.query(UserJobAction).filter_by(user_id=user1.id, is_shortlisted=True).count() == 1
    assert db.query(UserJobAction).filter_by(user_id=user2.id).count() == 0
    db.add(UserJobAction(user_id=user1.id, job_id=job.id, is_dismissed=True))
    try:
        db.commit()
        assert False, "duplicate user/job action should violate the unique constraint"
    except IntegrityError:
        db.rollback()
    db.close()
