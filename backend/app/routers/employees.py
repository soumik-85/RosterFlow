from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Employee, Pod
from app.schemas import EmployeeCreate, EmployeeUpdate, EmployeeOut

router = APIRouter(prefix="/employees", tags=["Employees"])

def validate_weekly_offs(days):
    if days is not None and any(day not in range(1, 8) for day in days):
        raise HTTPException(422, "Weekly off days must use ISO values 1-7 (Mon-Sun).")

@router.post("/", response_model=EmployeeOut, status_code=201)
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    validate_weekly_offs(payload.weekly_off_days)
    if db.query(Employee).filter(Employee.employee_code == payload.employee_code).first():
        raise HTTPException(409, "Employee code already exists.")
    if payload.email and db.query(Employee).filter(Employee.email == payload.email).first():
        raise HTTPException(409, "Email already exists.")
    if payload.pod_id is not None and not db.get(Pod, payload.pod_id):
        raise HTTPException(404, "Pod not found.")
    item = Employee(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@router.get("/", response_model=list[EmployeeOut])
def list_employees(db: Session = Depends(get_db)):
    return db.query(Employee).order_by(Employee.id).all()

@router.patch("/{employee_id}", response_model=EmployeeOut)
def update_employee(employee_id: int, payload: EmployeeUpdate, db: Session = Depends(get_db)):
    item = db.get(Employee, employee_id)
    if not item:
        raise HTTPException(404, "Employee not found.")
    changes = payload.model_dump(exclude_unset=True)
    validate_weekly_offs(changes.get("weekly_off_days"))
    if "pod_id" in changes and changes["pod_id"] != item.pod_id and item.led_pods:
        raise HTTPException(409, "This employee is a pod lead. Reassign the pod lead before moving them to another pod.")
    if changes.get("is_active") is False and item.led_pods:
        raise HTTPException(409, "This employee is a pod lead. Reassign the pod lead before deactivating them.")
    if changes.get("pod_id") is not None and not db.get(Pod, changes["pod_id"]):
        raise HTTPException(404, "Pod not found.")
    if changes.get("email") and db.query(Employee).filter(Employee.email == changes["email"], Employee.id != employee_id).first():
        raise HTTPException(409, "Email already exists.")
    for key, value in changes.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item

@router.delete("/{employee_id}")
def deactivate_employee(employee_id: int, db: Session = Depends(get_db)):
    item = db.get(Employee, employee_id)
    if not item:
        raise HTTPException(404, "Employee not found.")
    if item.led_pods:
        raise HTTPException(409, "This employee is a pod lead. Reassign the pod lead before deactivating them.")
    item.is_active = False
    db.commit()
    return {"message": "Employee deactivated. Historical roster records were preserved."}
