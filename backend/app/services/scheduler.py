from datetime import date, datetime, timedelta
from collections import defaultdict

from sqlalchemy.orm import Session

from app.models import (
    Employee, EmployeeAssignment, OperatingRule, Process,
    LeaveRequest, Holiday, RosterEntry,
)


def generate_monthly_roster(
    db: Session,
    year: int,
    month: int,
    brand_id: int | None = None,
    process_id: int | None = None,
    excluded_employee_ids: set[int] | None = None,
    excluded_date: date | None = None,
):
    """Build a deterministic monthly roster and explain every unmet constraint.

    Mandatory constraints: active employee, valid assignment, assignment date range,
    approved leave/comp-off, fixed weekly off, and non-overlapping shifts.
    Soft constraint: preferred weekly off. A preference may be overridden to
    protect mandatory client coverage, but the override is explicitly reported.

    Existing manual entries are preserved. When generating a filtered roster,
    saved entries outside that filter remain occupied to prevent cross-brand clashes.
    """
    if not 1 <= month <= 12:
        raise ValueError("Month must be between 1 and 12")
    if not 2000 <= year <= 2100:
        raise ValueError("Year is outside supported range")

    excluded_employee_ids = excluded_employee_ids or set()
    start_date = date(year, month, 1)
    end_date = date(year + 1, 1, 1) - timedelta(days=1) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)

    rules_query = db.query(OperatingRule).join(OperatingRule.process).filter(Process.is_active.is_(True))
    if process_id is not None:
        rules_query = rules_query.filter(OperatingRule.process_id == process_id)
    elif brand_id is not None:
        rules_query = rules_query.filter(Process.brand_id == brand_id)
    rules = sorted(rules_query.all(), key=lambda item: (item.process.brand_id, item.process_id))

    assignments_query = db.query(EmployeeAssignment)
    if process_id is not None:
        assignments_query = assignments_query.filter(EmployeeAssignment.process_id == process_id)
    elif brand_id is not None:
        assignments_query = assignments_query.filter(EmployeeAssignment.brand_id == brand_id)
    assignments = assignments_query.all()

    employees = {
        employee.id: employee
        for employee in db.query(Employee).filter(Employee.is_active.is_(True)).all()
    }
    leave_rows = db.query(LeaveRequest).filter(
        LeaveRequest.status == "approved",
        LeaveRequest.start_date <= end_date,
        LeaveRequest.end_date >= start_date,
    ).all()
    leave_map = defaultdict(list)
    for leave in leave_rows:
        leave_map[leave.employee_id].append(leave)

    holidays = {
        item.holiday_date: item
        for item in db.query(Holiday).filter(
            Holiday.holiday_date >= start_date,
            Holiday.holiday_date <= end_date,
            Holiday.is_public_holiday.is_(True),
        ).all()
    }

    saved_entries = db.query(RosterEntry).filter(
        RosterEntry.roster_date >= start_date,
        RosterEntry.roster_date <= end_date,
    ).all()
    protected_entries = [
        entry for entry in saved_entries
        if entry.source == "manual"
        or (brand_id is not None and entry.brand_id != brand_id)
        or (process_id is not None and entry.process_id != process_id)
    ]

    assignment_map = defaultdict(list)
    for assignment in assignments:
        if assignment.employee_id in employees:
            assignment_map[assignment.process_id].append(assignment)

    roster = []
    conflicts = []
    coverage = []
    daily_load = defaultdict(int)
    occupied_shifts = defaultdict(list)
    manual_coverage = defaultdict(int)
    manual_employee_process_dates = set()

    def add_conflict(*, day, process, kind, message, severity="error", required=None, assigned=None, shortage=0, employee_id=None, constraint="mandatory"):
        conflicts.append({
            "date": day.isoformat(),
            "brand_id": process.brand_id if process else None,
            "brand_name": process.brand.name if process else None,
            "process_id": process.id if process else None,
            "process_name": process.name if process else None,
            "employee_id": employee_id,
            "required_staff": required,
            "assigned_staff": assigned,
            "shortage": shortage,
            "type": kind,
            "severity": severity,
            "constraint": constraint,
            "message": message,
        })

    # Manual shifts are immutable during generation but must still be validated.
    for entry in protected_entries:
        employee = employees.get(entry.employee_id)
        process = entry.process
        if entry.source == "manual":
            if employee is None:
                add_conflict(day=entry.roster_date, process=process, kind="manual_inactive_employee", message=f"Manual shift uses inactive or missing employee #{entry.employee_id}.", employee_id=entry.employee_id)
            else:
                assignment = next((a for a in employee.assignments if a.brand_id == entry.brand_id and a.process_id == entry.process_id), None)
                if assignment is None:
                    add_conflict(day=entry.roster_date, process=process, kind="manual_assignment_invalid", message=f"{employee.full_name} is no longer assigned to {process.name}.", employee_id=employee.id)
                elif (assignment.available_from and entry.roster_date < assignment.available_from) or (assignment.available_until and entry.roster_date > assignment.available_until):
                    add_conflict(day=entry.roster_date, process=process, kind="manual_unavailable", message=f"{employee.full_name} is outside the assignment availability window.", employee_id=employee.id)
                if entry.roster_date.isoweekday() in (employee.weekly_off_days or []):
                    add_conflict(day=entry.roster_date, process=process, kind="manual_weekly_off_conflict", message=f"{employee.full_name} has a manual shift on their fixed weekly off.", employee_id=employee.id)
                if any(l.start_date <= entry.roster_date <= l.end_date for l in leave_map[employee.id]):
                    add_conflict(day=entry.roster_date, process=process, kind="manual_leave_conflict", message=f"{employee.full_name} has a manual shift during approved leave/comp-off.", employee_id=employee.id)
            configured_rule = next((r for r in rules if r.process_id == entry.process_id), None)
            if configured_rule and (entry.shift_start != configured_rule.shift_start or entry.shift_end != configured_rule.shift_end):
                add_conflict(day=entry.roster_date, process=process, kind="manual_shift_rule_deviation", severity="warning", constraint="configured_rule", message=f"Manual shift time differs from the configured {configured_rule.shift_start.strftime('%H:%M')}–{configured_rule.shift_end.strftime('%H:%M')} process window.", employee_id=entry.employee_id)
            if entry.roster_date in holidays:
                rule = next((r for r in rules if r.process_id == entry.process_id), None)
                if rule and not rule.allow_public_holidays:
                    add_conflict(day=entry.roster_date, process=process, kind="manual_holiday_conflict", message=f"Manual shift is scheduled on {holidays[entry.roster_date].name}, when this process is closed.", employee_id=entry.employee_id)

        shift_start = datetime.combine(entry.roster_date, entry.shift_start)
        shift_end = datetime.combine(entry.roster_date, entry.shift_end)
        prior = occupied_shifts[(entry.employee_id, entry.roster_date)]
        if entry.source == "manual" and any(shift_start < end and shift_end > start for start, end in prior):
            add_conflict(day=entry.roster_date, process=process, kind="manual_overlap_conflict", message=f"Employee #{entry.employee_id} has overlapping saved manual shifts.", employee_id=entry.employee_id)
        prior.append((shift_start, shift_end))
        daily_load[(entry.employee_id, entry.roster_date)] += 1

        if entry.source == "manual":
            manual_employee_process_dates.add((entry.employee_id, entry.process_id, entry.roster_date))
            if (process_id is None or entry.process_id == process_id) and (brand_id is None or entry.brand_id == brand_id):
                manual_coverage[(entry.process_id, entry.roster_date)] += 1

    for rule in rules:
        process = rule.process
        assigned_candidates = assignment_map.get(rule.process_id, [])
        current = start_date
        while current <= end_date:
            weekday = current.isoweekday()
            if weekday not in (rule.operating_days or []):
                current += timedelta(days=1)
                continue
            if current in holidays and not rule.allow_public_holidays:
                current += timedelta(days=1)
                continue

            daily_overrides = rule.daily_minimum_staff or {}
            required = int(daily_overrides.get(str(weekday), rule.minimum_staff))
            already = manual_coverage[(rule.process_id, current)]
            needed = max(0, required - already)
            selected = []
            blocked = defaultdict(int)

            if needed:
                candidates = [a for a in assigned_candidates if not (a.employee_id in excluded_employee_ids and (excluded_date is None or current == excluded_date))]
                candidates.sort(key=lambda a: (
                    daily_load[(a.employee_id, current)],
                    weekday in (a.preferred_weekly_offs or []),
                    not a.is_primary,
                    a.employee_id,
                ))
                for assignment in candidates:
                    employee = employees.get(assignment.employee_id)
                    if not employee:
                        blocked["inactive_or_missing_employee"] += 1
                        continue
                    if assignment.available_from and current < assignment.available_from:
                        blocked["before_assignment_availability"] += 1
                        continue
                    if assignment.available_until and current > assignment.available_until:
                        blocked["after_assignment_availability"] += 1
                        continue
                    if weekday in (employee.weekly_off_days or []):
                        blocked["fixed_weekly_off"] += 1
                        continue
                    if any(l.start_date <= current <= l.end_date for l in leave_map[employee.id]):
                        blocked["approved_leave_or_comp_off"] += 1
                        continue
                    if (employee.id, rule.process_id, current) in manual_employee_process_dates:
                        blocked["already_manually_assigned"] += 1
                        continue

                    shift_start = datetime.combine(current, rule.shift_start)
                    shift_end = datetime.combine(current, rule.shift_end)
                    if any(shift_start < end and shift_end > start for start, end in occupied_shifts[(employee.id, current)]):
                        blocked["overlapping_shift"] += 1
                        add_conflict(
                            day=current, process=process, kind="overlapping_responsibility",
                            message=f"{employee.full_name} is already assigned to an overlapping shift on another process or brand.",
                            employee_id=employee.id,
                        )
                        continue

                    selected.append(assignment)
                    occupied_shifts[(employee.id, current)].append((shift_start, shift_end))
                    daily_load[(employee.id, current)] += 1
                    if weekday in (assignment.preferred_weekly_offs or []):
                        add_conflict(
                            day=current, process=process, kind="preference_violation",
                            severity="warning", constraint="preference",
                            message=f"{employee.full_name}'s preferred weekly off was overridden to meet mandatory coverage.",
                            employee_id=employee.id,
                        )
                    if len(selected) >= needed:
                        break

            for assignment in selected:
                employee = employees[assignment.employee_id]
                roster.append({
                    "date": current.isoformat(),
                    "employee_id": employee.id,
                    "employee_name": employee.full_name,
                    "brand_id": assignment.brand_id,
                    "process_id": assignment.process_id,
                    "shift_start": rule.shift_start.isoformat(),
                    "shift_end": rule.shift_end.isoformat(),
                    "status": "assigned",
                    "source": "generated",
                })

            total_assigned = already + len(selected)
            shortage = max(0, required - total_assigned)
            coverage.append({
                "date": current.isoformat(),
                "brand_id": process.brand_id,
                "brand_name": process.brand.name,
                "process_id": process.id,
                "process_name": process.name,
                "required_staff": required,
                "assigned_staff": total_assigned,
                "shortage": shortage,
                "status": "gap" if shortage else "covered",
            })
            if shortage:
                reasons = ", ".join(f"{count} {reason.replace('_', ' ')}" for reason, count in sorted(blocked.items()))
                explanation = f"{process.name} needs {shortage} more employee(s) on {current.isoformat()}."
                if not assigned_candidates:
                    explanation += " No employee is assigned to this process."
                elif reasons:
                    explanation += f" Candidates unavailable: {reasons}."
                if excluded_employee_ids and (excluded_date is None or current == excluded_date):
                    explanation += " The impact preview excludes the selected unavailable employee(s)."
                add_conflict(
                    day=current, process=process, kind="coverage_gap", message=explanation,
                    required=required, assigned=total_assigned, shortage=shortage,
                )
            current += timedelta(days=1)

    critical = sum(1 for item in conflicts if item.get("severity") == "error")
    warnings = sum(1 for item in conflicts if item.get("severity") == "warning")
    return {
        "year": year,
        "month": month,
        "total_assignments": len(roster),
        "total_conflicts": len(conflicts),
        "critical_conflicts": critical,
        "warnings": warnings,
        "roster": roster,
        "conflicts": conflicts,
        "coverage": coverage,
        "impact_preview": bool(excluded_employee_ids),
        "excluded_employee_ids": sorted(excluded_employee_ids),
        "excluded_date": excluded_date.isoformat() if excluded_date else None,
    }
