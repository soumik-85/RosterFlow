
from datetime import date, time, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    RosterEntry,
    Employee,
    EmployeeAssignment,
    LeaveRequest,
    Holiday,
    Process,
    OperatingRule,
)
from app.services.scheduler import generate_monthly_roster

router = APIRouter(
    prefix="/rosters",
    tags=["Rosters"],
)


class RosterReassignRequest(BaseModel):
    employee_id: int = Field(gt=0)


class RosterShiftUpdateRequest(BaseModel):
    shift_start: time
    shift_end: time


class RosterGenerateRequest(BaseModel):
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    brand_id: int | None = None
    process_id: int | None = None


def get_month_bounds(year: int, month: int):
    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    return start_date, end_date


def serialize_roster_entry(entry):
    return {
        "id": entry.id,
        "date": entry.roster_date.isoformat(),
        "employee_id": entry.employee_id,
        "employee_name": entry.employee.full_name,
        "pod_id": entry.employee.pod_id,
        "pod_name": entry.employee.pod.name if entry.employee.pod else None,
        "brand_id": entry.brand_id,
        "brand_name": entry.brand.name,
        "process_id": entry.process_id,
        "process_name": entry.process.name,
        "shift_start": entry.shift_start.isoformat(),
        "shift_end": entry.shift_end.isoformat(),
        "source": entry.source,
        "status": "assigned",
    }


@router.get("/")
def get_saved_roster(
    year: int | None = None,
    month: int | None = None,
    brand_id: int | None = None,
    process_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(RosterEntry)

    if (year is None) != (month is None):
        raise HTTPException(
            status_code=422,
            detail="Provide both year and month, or neither.",
        )

    if year is not None and month is not None:
        if not 2000 <= year <= 2100 or not 1 <= month <= 12:
            raise HTTPException(
                status_code=422,
                detail="Invalid year or month.",
            )

        start_date, end_date = get_month_bounds(year, month)

        query = query.filter(
            RosterEntry.roster_date >= start_date,
            RosterEntry.roster_date < end_date,
        )

    if brand_id is not None:
        query = query.filter(
            RosterEntry.brand_id == brand_id
        )

    if process_id is not None:
        query = query.filter(
            RosterEntry.process_id == process_id
        )

    entries = query.order_by(
        RosterEntry.roster_date,
        RosterEntry.process_id,
        RosterEntry.employee_id,
    ).all()

    return [
        serialize_roster_entry(entry)
        for entry in entries
    ]


@router.get("/day-status")
def get_employee_day_status(
    year: int,
    month: int,
    employee_id: int | None = None,
    pod_id: int | None = None,
    db: Session = Depends(get_db),
):
    """Return an employee-day view including working, weekly-off and leave states."""
    if not 2000 <= year <= 2100 or not 1 <= month <= 12:
        raise HTTPException(422, "Invalid year or month.")
    start_date, end_exclusive = get_month_bounds(year, month)
    end_date = end_exclusive - timedelta(days=1)

    employee_query = db.query(Employee).filter(Employee.is_active.is_(True))
    if employee_id is not None:
        employee_query = employee_query.filter(Employee.id == employee_id)
    if pod_id is not None:
        employee_query = employee_query.filter(Employee.pod_id == pod_id)
    employees = employee_query.order_by(Employee.full_name).all()

    entries = db.query(RosterEntry).filter(
        RosterEntry.roster_date >= start_date,
        RosterEntry.roster_date < end_exclusive,
    ).all()
    entry_map = {}
    for entry in entries:
        entry_map.setdefault((entry.employee_id, entry.roster_date), []).append(entry)

    leaves = db.query(LeaveRequest).filter(
        LeaveRequest.status == "approved",
        LeaveRequest.start_date <= end_date,
        LeaveRequest.end_date >= start_date,
    ).all()
    leave_map = {}
    for leave in leaves:
        current = max(start_date, leave.start_date)
        last = min(end_date, leave.end_date)
        while current <= last:
            leave_map[(leave.employee_id, current)] = leave.leave_type
            current += timedelta(days=1)

    holidays = {
        item.holiday_date: item.name
        for item in db.query(Holiday).filter(
            Holiday.holiday_date >= start_date,
            Holiday.holiday_date <= end_date,
            Holiday.is_public_holiday.is_(True),
        ).all()
    }

    result = []
    for employee in employees:
        current = start_date
        while current <= end_date:
            assigned = entry_map.get((employee.id, current), [])
            leave_type = leave_map.get((employee.id, current))
            if assigned and (leave_type or current.isoweekday() in (employee.weekly_off_days or [])):
                status = "conflict"
            elif assigned:
                status = "working"
            elif leave_type:
                status = "comp_off" if leave_type == "comp_off" else "leave"
            elif current.isoweekday() in (employee.weekly_off_days or []):
                status = "weekly_off"
            elif current in holidays:
                status = "public_holiday"
            else:
                status = "not_scheduled"

            result.append({
                "date": current.isoformat(),
                "employee_id": employee.id,
                "employee_name": employee.full_name,
                "employee_code": employee.employee_code,
                "pod_id": employee.pod_id,
                "pod_name": employee.pod.name if employee.pod else None,
                "status": status,
                "holiday_name": holidays.get(current),
                "assignments": [
                    {
                        "brand_id": entry.brand_id,
                        "brand_name": entry.brand.name,
                        "process_id": entry.process_id,
                        "process_name": entry.process.name,
                        "shift_start": entry.shift_start.isoformat(),
                        "shift_end": entry.shift_end.isoformat(),
                    }
                    for entry in assigned
                ],
            })
            current += timedelta(days=1)
    return result


@router.get("/validate")
def validate_saved_roster(
    year: int,
    month: int,
    db: Session = Depends(get_db),
):
    """Re-evaluate the month against current rules and preserved manual edits."""
    if not 2000 <= year <= 2100 or not 1 <= month <= 12:
        raise HTTPException(422, "Invalid year or month.")
    result = generate_monthly_roster(db=db, year=year, month=month)
    return {
        "year": year, "month": month,
        "total_assignments": result["total_assignments"],
        "total_conflicts": result["total_conflicts"],
        "critical_conflicts": result["critical_conflicts"],
        "warnings": result["warnings"],
        "conflicts": result["conflicts"],
        "coverage": result["coverage"],
        "message": "Validation completed without modifying saved roster entries.",
    }


@router.get("/impact-preview")
def preview_employee_unavailability(
    year: int,
    month: int,
    employee_id: int,
    unavailable_date: date,
    db: Session = Depends(get_db),
):
    """Simulate one employee becoming unavailable on one date without saving changes."""
    if not 2000 <= year <= 2100 or not 1 <= month <= 12:
        raise HTTPException(422, "Invalid year or month.")
    employee = db.get(Employee, employee_id)
    if not employee or not employee.is_active:
        raise HTTPException(404, "Active employee not found.")
    start_date, end_date = get_month_bounds(year, month)
    if unavailable_date < start_date or unavailable_date >= end_date:
        raise HTTPException(422, "Unavailable date must be inside the selected month.")
    result = generate_monthly_roster(
        db=db, year=year, month=month,
        excluded_employee_ids={employee_id}, excluded_date=unavailable_date,
    )
    return {
        "message": f"Impact preview: {employee.full_name} is unavailable on {unavailable_date.isoformat()}. No database records were changed.",
        "employee_id": employee_id,
        "employee_name": employee.full_name,
        "unavailable_date": unavailable_date.isoformat(),
        "total_conflicts": result["total_conflicts"],
        "critical_conflicts": result["critical_conflicts"],
        "warnings": result["warnings"],
        "conflicts": [item for item in result["conflicts"] if item["date"] == unavailable_date.isoformat()],
        "coverage": [item for item in result["coverage"] if item["date"] == unavailable_date.isoformat()],
    }


@router.patch("/{entry_id}/employee")
def reassign_roster_employee(
    entry_id: int,
    payload: RosterReassignRequest,
    db: Session = Depends(get_db),
):
    try:
        entry = db.get(RosterEntry, entry_id)

        if not entry:
            raise HTTPException(
                status_code=404,
                detail="Roster entry not found.",
            )

        employee = db.get(Employee, payload.employee_id)

        if not employee or not employee.is_active:
            raise HTTPException(
                status_code=404,
                detail="Active employee not found.",
            )

        if employee.id == entry.employee_id:
            raise HTTPException(
                status_code=400,
                detail="This employee is already assigned.",
            )

        assignment = db.query(EmployeeAssignment).filter(
            EmployeeAssignment.employee_id == employee.id,
            EmployeeAssignment.brand_id == entry.brand_id,
            EmployeeAssignment.process_id == entry.process_id,
        ).first()

        if not assignment:
            raise HTTPException(
                status_code=409,
                detail="Employee is not assigned to this brand and process.",
            )

        if (
            assignment.available_from
            and entry.roster_date < assignment.available_from
        ):
            raise HTTPException(
                status_code=409,
                detail="Employee is not available on this date.",
            )

        if (
            assignment.available_until
            and entry.roster_date > assignment.available_until
        ):
            raise HTTPException(
                status_code=409,
                detail="Employee is not available on this date.",
            )

        leave = db.query(LeaveRequest).filter(
            LeaveRequest.employee_id == employee.id,
            LeaveRequest.status == "approved",
            LeaveRequest.start_date <= entry.roster_date,
            LeaveRequest.end_date >= entry.roster_date,
        ).first()

        if leave:
            raise HTTPException(
                status_code=409,
                detail="Employee has approved leave or comp-off on this date.",
            )

        if entry.roster_date.isoweekday() in (employee.weekly_off_days or []):
            raise HTTPException(
                status_code=409,
                detail="The selected employee has a fixed weekly off on this date.",
            )

        rule = db.query(OperatingRule).filter(OperatingRule.process_id == entry.process_id).first()
        if rule and entry.roster_date.isoweekday() not in (rule.operating_days or []):
            raise HTTPException(409, "The process is not operating on this date.")
        holiday = db.query(Holiday).filter(Holiday.holiday_date == entry.roster_date, Holiday.is_public_holiday.is_(True)).first()
        if holiday and rule and not rule.allow_public_holidays:
            raise HTTPException(409, f"The process is closed for {holiday.name}.")

        overlapping = db.query(RosterEntry).filter(
            RosterEntry.employee_id == employee.id,
            RosterEntry.roster_date == entry.roster_date,
            RosterEntry.id != entry.id,
            RosterEntry.shift_start < entry.shift_end,
            RosterEntry.shift_end > entry.shift_start,
        ).first()

        if overlapping:
            raise HTTPException(
                status_code=409,
                detail="Employee already has an overlapping shift.",
            )

        old_employee_id = entry.employee_id

        entry.employee_id = employee.id
        entry.source = "manual"

        db.commit()
        db.refresh(entry)

        return {
            "message": "Roster assignment updated successfully.",
            "roster_entry_id": entry.id,
            "previous_employee_id": old_employee_id,
            "employee_id": entry.employee_id,
            "employee_name": employee.full_name,
            "date": entry.roster_date.isoformat(),
            "source": entry.source,
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to reassign roster entry. Check server logs.",
        ) from error


@router.patch("/{entry_id}")
def update_roster_shift(
    entry_id: int,
    payload: RosterShiftUpdateRequest,
    db: Session = Depends(get_db),
):
    """Manually change shift times while enforcing hard scheduling constraints."""
    entry = db.get(RosterEntry, entry_id)
    if not entry:
        raise HTTPException(404, "Roster entry not found.")
    if payload.shift_end <= payload.shift_start:
        raise HTTPException(422, "Shift end must be later than shift start.")
    employee = db.get(Employee, entry.employee_id)
    if not employee or not employee.is_active:
        raise HTTPException(409, "The assigned employee is not active.")
    if entry.roster_date.isoweekday() in (employee.weekly_off_days or []):
        raise HTTPException(409, "Cannot schedule an employee on their fixed weekly off.")
    leave = db.query(LeaveRequest).filter(
        LeaveRequest.employee_id == employee.id,
        LeaveRequest.status == "approved",
        LeaveRequest.start_date <= entry.roster_date,
        LeaveRequest.end_date >= entry.roster_date,
    ).first()
    if leave:
        raise HTTPException(409, "Cannot schedule an employee during approved leave or comp-off.")
    assignment = db.query(EmployeeAssignment).filter(
        EmployeeAssignment.employee_id == employee.id,
        EmployeeAssignment.brand_id == entry.brand_id,
        EmployeeAssignment.process_id == entry.process_id,
    ).first()
    if not assignment:
        raise HTTPException(409, "Employee is no longer assigned to this process.")
    if (assignment.available_from and entry.roster_date < assignment.available_from) or (assignment.available_until and entry.roster_date > assignment.available_until):
        raise HTTPException(409, "Employee is outside the assignment availability window.")
    rule = db.query(OperatingRule).filter(OperatingRule.process_id == entry.process_id).first()
    if rule and entry.roster_date.isoweekday() not in (rule.operating_days or []):
        raise HTTPException(409, "The process is not operating on this date.")
    holiday = db.query(Holiday).filter(Holiday.holiday_date == entry.roster_date, Holiday.is_public_holiday.is_(True)).first()
    if holiday and rule and not rule.allow_public_holidays:
        raise HTTPException(409, f"The process is closed for {holiday.name}.")
    overlapping = db.query(RosterEntry).filter(
        RosterEntry.employee_id == employee.id,
        RosterEntry.roster_date == entry.roster_date,
        RosterEntry.id != entry.id,
        RosterEntry.shift_start < payload.shift_end,
        RosterEntry.shift_end > payload.shift_start,
    ).first()
    if overlapping:
        raise HTTPException(409, "The edited shift overlaps another assignment for this employee.")
    entry.shift_start = payload.shift_start
    entry.shift_end = payload.shift_end
    entry.source = "manual"
    db.commit()
    db.refresh(entry)
    return {"message": "Shift updated and saved as a manual change.", "entry": serialize_roster_entry(entry)}


@router.post("/generate")
def generate_roster(
    request: RosterGenerateRequest,
    db: Session = Depends(get_db),
):
    try:
        if request.process_id is not None:
            selected_process = db.get(Process, request.process_id)
            if not selected_process:
                raise HTTPException(status_code=404, detail="Process not found.")
            if request.brand_id is not None and selected_process.brand_id != request.brand_id:
                raise HTTPException(status_code=422, detail="Selected process does not belong to the selected brand.")

        result = generate_monthly_roster(
            db=db,
            year=request.year,
            month=request.month,
            brand_id=request.brand_id,
            process_id=request.process_id,
        )

        start_date, end_date = get_month_bounds(
            request.year,
            request.month,
        )

        # Delete ONLY automatically generated records.
        # Manually edited assignments remain untouched.
        existing_query = db.query(RosterEntry).filter(
            RosterEntry.roster_date >= start_date,
            RosterEntry.roster_date < end_date,
            RosterEntry.source == "generated",
        )

        if request.brand_id is not None:
            existing_query = existing_query.filter(
                RosterEntry.brand_id == request.brand_id
            )

        if request.process_id is not None:
            existing_query = existing_query.filter(
                RosterEntry.process_id == request.process_id
            )

        existing_query.delete(synchronize_session=False)

        # Save newly generated assignments.
        new_entries = []

        for item in result["roster"]:
            new_entries.append(
                RosterEntry(
                    employee_id=item["employee_id"],
                    brand_id=item["brand_id"],
                    process_id=item["process_id"],
                    roster_date=date.fromisoformat(item["date"]),
                    shift_start=time.fromisoformat(
                        item["shift_start"]
                    ),
                    shift_end=time.fromisoformat(
                        item["shift_end"]
                    ),
                    source="generated",
                )
            )

        db.add_all(new_entries)
        db.flush()

        # Retrieve the complete saved roster, including manual entries.
        saved_query = db.query(RosterEntry).filter(
            RosterEntry.roster_date >= start_date,
            RosterEntry.roster_date < end_date,
        )

        if request.brand_id is not None:
            saved_query = saved_query.filter(
                RosterEntry.brand_id == request.brand_id
            )

        if request.process_id is not None:
            saved_query = saved_query.filter(
                RosterEntry.process_id == request.process_id
            )

        saved_entries = saved_query.order_by(
            RosterEntry.roster_date,
            RosterEntry.process_id,
            RosterEntry.employee_id,
        ).all()

        # Commit only after all new entries have been inserted
        # and the saved roster has been assembled.
        response_roster = [
            serialize_roster_entry(entry)
            for entry in saved_entries
        ]

        db.commit()

        result["roster"] = response_roster
        result["total_assignments"] = len(response_roster)

        return result

    except HTTPException:
        db.rollback()
        raise

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Roster generation failed. Check server logs.",
        ) from error
