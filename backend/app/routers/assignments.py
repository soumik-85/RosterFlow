from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Employee, Brand, Process, EmployeeAssignment
from app.schemas import AssignmentCreate, AssignmentUpdate, AssignmentOut

router = APIRouter(prefix="/assignments", tags=["Employee assignments"])

@router.post("/", response_model=AssignmentOut, status_code=201)
def create_assignment(payload: AssignmentCreate, db: Session = Depends(get_db)):
    if any(day not in range(1, 8) for day in payload.preferred_weekly_offs):
        raise HTTPException(422, "Weekly off days must use ISO values 1-7 (Mon-Sun)")
    if not db.get(Employee, payload.employee_id):
        raise HTTPException(404, "Employee not found")
    if not db.get(Brand, payload.brand_id):
        raise HTTPException(404, "Brand not found")
    process = db.get(Process, payload.process_id)
    if not process or process.brand_id != payload.brand_id:
        raise HTTPException(422, "Process does not belong to the selected brand")
    if payload.available_from and payload.available_until and payload.available_from > payload.available_until:
        raise HTTPException(422, "available_from must be on or before available_until")
    item = EmployeeAssignment(**payload.model_dump())
    db.add(item)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "This employee-brand-process assignment may already exist")
    db.refresh(item)
    return item

@router.get("/", response_model=list[AssignmentOut])
def list_assignments(db: Session = Depends(get_db)):
    return db.query(EmployeeAssignment).order_by(EmployeeAssignment.id).all()


@router.patch("/{assignment_id}", response_model=AssignmentOut)
def update_assignment(assignment_id: int, payload: AssignmentUpdate, db: Session = Depends(get_db)):
    item = db.get(EmployeeAssignment, assignment_id)
    if not item:
        raise HTTPException(404, "Assignment not found")
    changes = payload.model_dump(exclude_unset=True)
    days = changes.get("preferred_weekly_offs")
    if days is not None and any(day not in range(1, 8) for day in days):
        raise HTTPException(422, "Preferred weekly off days must use ISO values 1-7")
    start = changes.get("available_from", item.available_from)
    end = changes.get("available_until", item.available_until)
    if start and end and start > end:
        raise HTTPException(422, "available_from must be on or before available_until")
    for key, value in changes.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item

@router.delete("/{assignment_id}")
def delete_assignment(assignment_id: int, db: Session = Depends(get_db)):
    item = db.get(EmployeeAssignment, assignment_id)
    if not item:
        raise HTTPException(404, "Assignment not found")
    db.delete(item)
    db.commit()
    return {"message": "Employee assignment removed."}
