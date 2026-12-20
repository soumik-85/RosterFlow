from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.seed as seed_module
from app.database import Base
from app.models import Brand, Employee, Process, EmployeeAssignment, Pod


def test_seed_creates_assessment_distribution_and_is_idempotent(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(seed_module, "engine", engine)
    monkeypatch.setattr(seed_module, "SessionLocal", TestSession)

    seed_module.seed_database()
    seed_module.seed_database()

    db = TestSession()
    try:
        assert db.query(Employee).filter(Employee.employee_code.like("RF%" )).count() == 36
        assert db.query(Brand).count() == 30
        assert db.query(Process).filter_by(is_active=True).count() == 90
        active_pods = db.query(Pod).filter_by(is_active=True).all()
        assert len(active_pods) == 4
        for pod in active_pods:
            lead = db.get(Employee, pod.lead_employee_id)
            assert lead is not None and lead.pod_id == pod.id
        counts = [
            db.query(EmployeeAssignment.employee_id)
            .filter(EmployeeAssignment.brand_id == brand.id)
            .distinct().count()
            for brand in db.query(Brand).all()
        ]
        assert counts.count(1) == 24
        assert counts.count(2) == 2
        assert counts.count(3) == 4
        assert db.query(EmployeeAssignment).count() == 96
    finally:
        db.close()
        engine.dispose()


def test_seed_preserves_existing_custom_pod_lead_membership(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(seed_module, "engine", engine)
    monkeypatch.setattr(seed_module, "SessionLocal", TestSession)
    seed_module.seed_database()

    db = TestSession()
    try:
        lead = db.query(Employee).filter_by(employee_code="RF001").one()
        custom = Pod(name="Customer Support Pod", description="Existing manager-created pod", lead_employee_id=lead.id)
        db.add(custom); db.flush(); lead.pod_id = custom.id; db.commit()
    finally:
        db.close()

    seed_module.seed_database()
    db = TestSession()
    try:
        active_pods = db.query(Pod).filter_by(is_active=True).all()
        lead_ids = [pod.lead_employee_id for pod in active_pods]
        assert len(lead_ids) == len(set(lead_ids))
        for pod in active_pods:
            lead = db.get(Employee, pod.lead_employee_id)
            assert lead is not None and lead.pod_id == pod.id
        assert db.query(Pod).filter_by(name="Customer Support Pod").one().lead_employee_id == db.query(Employee).filter_by(employee_code="RF001").one().id
    finally:
        db.close(); engine.dispose()
