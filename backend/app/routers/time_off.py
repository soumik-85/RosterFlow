from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Employee, LeaveRequest, Holiday
from app.schemas import LeaveCreate, LeaveOut, HolidayCreate, HolidayOut
from pydantic import BaseModel

router = APIRouter(tags=["Leaves and holidays"])
class LeaveStatusUpdate(BaseModel):
    status: str

@router.post("/leaves/", response_model=LeaveOut, status_code=201)
def create_leave(payload: LeaveCreate, db: Session = Depends(get_db)):
    if not db.get(Employee, payload.employee_id):
        raise HTTPException(404, "Employee not found")
    if payload.end_date < payload.start_date:
        raise HTTPException(422, "end_date must be on or after start_date")
    if payload.leave_type not in {"annual", "sick", "personal", "comp_off"}:
        raise HTTPException(422, "Leave type must be annual, sick, personal, or comp_off.")
    # Requests always enter the approval queue as pending; clients cannot self-approve.
    item = LeaveRequest(**payload.model_dump(), status="pending")
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.get("/leaves/", response_model=list[LeaveOut])
def list_leaves(db: Session = Depends(get_db)):
    return db.query(LeaveRequest).order_by(LeaveRequest.start_date).all()

@router.patch("/leaves/{leave_id}/status", response_model=LeaveOut)
def update_leave_status(
    leave_id: int,
    payload: LeaveStatusUpdate,
    db: Session = Depends(get_db),
):
    allowed_statuses = {"pending", "approved", "rejected"}

    if payload.status not in allowed_statuses:
        raise HTTPException(
            status_code=422,
            detail="Status must be pending, approved, or rejected.",
        )

    leave = db.get(LeaveRequest, leave_id)

    if not leave:
        raise HTTPException(404, "Leave request not found")

    leave.status = payload.status

    db.commit()
    db.refresh(leave)

    return leave

@router.post("/holidays/", response_model=HolidayOut, status_code=201)
def create_holiday(payload: HolidayCreate, db: Session = Depends(get_db)):
    if db.query(Holiday).filter(Holiday.holiday_date == payload.holiday_date).first():
        raise HTTPException(409, "A holiday is already registered for this date")
    item = Holiday(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.get("/holidays/", response_model=list[HolidayOut])
def list_holidays(db: Session = Depends(get_db)):
    return db.query(Holiday).order_by(Holiday.holiday_date).all()
