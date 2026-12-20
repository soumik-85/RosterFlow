from datetime import date, time

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Employee, Brand, Process, EmployeeAssignment, OperatingRule, RosterEntry, LeaveRequest
from app.services.scheduler import generate_monthly_roster


@pytest.fixture
def db(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def setup_process(db, brand_name="Brand A", process_name="Customer Support", minimum=1, days=None, start=time(9), end=time(17), daily=None):
    brand = Brand(name=brand_name, description="Test brand", is_active=True)
    db.add(brand); db.flush()
    process = Process(brand_id=brand.id, name=process_name, is_active=True)
    db.add(process); db.flush()
    rule = OperatingRule(process_id=process.id, operating_days=days or [1,2,3,4,5,6,7], minimum_staff=minimum, daily_minimum_staff=daily or {}, shift_start=start, shift_end=end, allow_public_holidays=True)
    db.add(rule); db.flush()
    return brand, process, rule


def add_employee(db, code, name, weekly_offs=None):
    employee = Employee(employee_code=code, full_name=name, is_active=True, weekly_off_days=weekly_offs or [])
    db.add(employee); db.flush()
    return employee


def assign(db, employee, brand, process, preferred=None):
    item = EmployeeAssignment(employee_id=employee.id, brand_id=brand.id, process_id=process.id, is_primary=True, preferred_weekly_offs=preferred or [])
    db.add(item); db.flush()
    return item


def test_single_resource_unavailability_creates_explained_gap(db):
    brand, process, _ = setup_process(db)
    employee = add_employee(db, "T001", "Solo Resource", weekly_offs=[])
    assign(db, employee, brand, process)
    result = generate_monthly_roster(db, 2027, 1, excluded_employee_ids={employee.id}, excluded_date=date(2027, 1, 4))
    gap = next(c for c in result["conflicts"] if c["date"] == "2027-01-04" and c["process_id"] == process.id)
    assert gap["type"] == "coverage_gap"
    assert gap["shortage"] == 1
    assert "impact preview" in gap["message"].lower()


def test_multi_resource_backup_keeps_coverage_when_one_is_unavailable(db):
    brand, process, _ = setup_process(db)
    first = add_employee(db, "T001", "Primary", weekly_offs=[])
    backup = add_employee(db, "T002", "Backup", weekly_offs=[])
    assign(db, first, brand, process)
    assign(db, backup, brand, process)
    result = generate_monthly_roster(db, 2027, 1, excluded_employee_ids={first.id}, excluded_date=date(2027, 1, 4))
    assert not any(c["type"] == "coverage_gap" and c["date"] == "2027-01-04" and c["process_id"] == process.id for c in result["conflicts"])
    assert any(r["employee_id"] == backup.id and r["date"] == "2027-01-04" for r in result["roster"])


def test_shared_process_minimum_two_flags_gap_when_one_resource_missing(db):
    brand, process, _ = setup_process(db, minimum=2)
    first = add_employee(db, "T001", "Primary", weekly_offs=[])
    backup = add_employee(db, "T002", "Backup", weekly_offs=[])
    assign(db, first, brand, process)
    assign(db, backup, brand, process)
    result = generate_monthly_roster(db, 2027, 1, excluded_employee_ids={first.id}, excluded_date=date(2027, 1, 4))
    gap = next(c for c in result["conflicts"] if c["type"] == "coverage_gap" and c["date"] == "2027-01-04" and c["process_id"] == process.id)
    assert gap["required_staff"] == 2 and gap["assigned_staff"] == 1 and gap["shortage"] == 1


def test_preferred_weekly_off_is_soft_and_reported_when_overridden(db):
    brand, process, _ = setup_process(db)
    employee = add_employee(db, "T001", "Preference Holder", weekly_offs=[])
    assign(db, employee, brand, process, preferred=[4])
    result = generate_monthly_roster(db, 2027, 1)
    warning = next(c for c in result["conflicts"] if c["type"] == "preference_violation" and c["date"] == "2027-01-07")
    assert warning["severity"] == "warning"
    assert warning["constraint"] == "preference"
    assert not any(c["type"] == "coverage_gap" and c["date"] == "2027-01-07" for c in result["conflicts"])


def test_weekday_specific_minimum_staffing_is_enforced(db):
    brand, process, _ = setup_process(db, minimum=1, daily={"6": 2})
    first = add_employee(db, "T001", "One", weekly_offs=[])
    assign(db, first, brand, process)
    result = generate_monthly_roster(db, 2027, 1)
    # 2027-01-02 is Saturday (ISO weekday 6), so the override requires two.
    gap = next(c for c in result["conflicts"] if c["type"] == "coverage_gap" and c["date"] == "2027-01-02")
    assert gap["required_staff"] == 2 and gap["shortage"] == 1


def test_cross_brand_overlapping_shifts_are_not_double_booked(db):
    brand_a, process_a, _ = setup_process(db, "Brand A", "Support A")
    brand_b, process_b, _ = setup_process(db, "Brand B", "Support B")
    employee = add_employee(db, "T001", "Shared Resource", weekly_offs=[])
    assign(db, employee, brand_a, process_a)
    assign(db, employee, brand_b, process_b)
    result = generate_monthly_roster(db, 2027, 1)
    day_rows = [r for r in result["roster"] if r["date"] == "2027-01-04" and r["employee_id"] == employee.id]
    assert len(day_rows) == 1
    gaps = [c for c in result["conflicts"] if c["type"] == "coverage_gap" and c["date"] == "2027-01-04"]
    assert len(gaps) == 1


def test_manual_shift_edit_rejects_overlapping_employee_assignment(db):
    from fastapi import HTTPException
    from app.routers.rosters import update_roster_shift, RosterShiftUpdateRequest

    brand, process, _ = setup_process(db)
    employee = add_employee(db, "T001", "Manual Editor", weekly_offs=[])
    assign(db, employee, brand, process)
    other_brand, other_process, _ = setup_process(db, "Brand B", "Returns", start=time(13), end=time(17))
    assign(db, employee, other_brand, other_process)
    first = RosterEntry(employee_id=employee.id, brand_id=brand.id, process_id=process.id, roster_date=date(2027, 1, 4), shift_start=time(9), shift_end=time(12), source="generated")
    second = RosterEntry(employee_id=employee.id, brand_id=other_brand.id, process_id=other_process.id, roster_date=date(2027, 1, 4), shift_start=time(13), shift_end=time(17), source="generated")
    db.add_all([first, second]); db.commit()

    with pytest.raises(HTTPException) as error:
        update_roster_shift(first.id, RosterShiftUpdateRequest(shift_start=time(12), shift_end=time(14)), db)
    assert error.value.status_code == 409

    result = update_roster_shift(first.id, RosterShiftUpdateRequest(shift_start=time(8), shift_end=time(11)), db)
    assert result["entry"]["source"] == "manual"
    assert result["entry"]["shift_start"] == "08:00:00"


def test_saved_manual_shift_on_weekly_off_is_reported(db):
    brand, process, _ = setup_process(db)
    employee = add_employee(db, "T001", "Manual Off-Day", weekly_offs=[1])
    assign(db, employee, brand, process)
    db.add(RosterEntry(employee_id=employee.id, brand_id=brand.id, process_id=process.id, roster_date=date(2027, 1, 4), shift_start=time(9), shift_end=time(17), source="manual"))
    db.commit()
    result = generate_monthly_roster(db, 2027, 1)
    assert any(c["type"] == "manual_weekly_off_conflict" and c["employee_id"] == employee.id for c in result["conflicts"])


def test_impact_preview_endpoint_does_not_mutate_saved_entries(db):
    from app.routers.rosters import preview_employee_unavailability
    brand, process, _ = setup_process(db)
    employee = add_employee(db, "T001", "Unavailable Person", weekly_offs=[])
    assign(db, employee, brand, process)
    before = db.query(RosterEntry).count()
    result = preview_employee_unavailability(2027, 1, employee.id, date(2027, 1, 4), db)
    after = db.query(RosterEntry).count()
    assert before == after == 0
    assert result["employee_id"] == employee.id
    assert any(c["type"] == "coverage_gap" for c in result["conflicts"])


def test_pod_lead_is_added_to_pod_membership(db):
    from app.routers.pods import create_pod
    from app.schemas import PodCreate
    employee = add_employee(db, "T001", "Pod Lead", weekly_offs=[])
    pod = create_pod(PodCreate(name="Support Pod", lead_employee_id=employee.id), db)
    db.refresh(employee)
    assert employee.pod_id == pod.id
    assert pod.lead_employee_id == employee.id
