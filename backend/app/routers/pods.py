from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Pod, Employee
from app.schemas import PodCreate, PodUpdate, PodOut

router = APIRouter(prefix="/pods", tags=["Pods"])

@router.get("/", response_model=list[PodOut])
def list_pods(db: Session = Depends(get_db)):
    return db.query(Pod).order_by(Pod.name).all()

@router.post("/", response_model=PodOut, status_code=201)
def create_pod(payload: PodCreate, db: Session = Depends(get_db)):
    if db.query(Pod).filter(Pod.name == payload.name).first():
        raise HTTPException(409, "Pod name already exists.")
    if payload.lead_employee_id is not None:
        lead = db.get(Employee, payload.lead_employee_id)
        if not lead or not lead.is_active:
            raise HTTPException(404, "Active pod lead employee not found.")
        if lead.led_pods:
            raise HTTPException(409, "This employee already leads another pod.")
    item = Pod(**payload.model_dump())
    db.add(item)
    db.flush()
    if payload.lead_employee_id is not None:
        lead.pod_id = item.id
    db.commit()
    db.refresh(item)
    return item

@router.patch("/{pod_id}", response_model=PodOut)
def update_pod(pod_id: int, payload: PodUpdate, db: Session = Depends(get_db)):
    item = db.get(Pod, pod_id)
    if not item:
        raise HTTPException(404, "Pod not found.")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("lead_employee_id") is not None:
        lead = db.get(Employee, changes["lead_employee_id"])
        if not lead or not lead.is_active:
            raise HTTPException(404, "Active pod lead employee not found.")
        if any(pod.id != item.id for pod in lead.led_pods):
            raise HTTPException(409, "This employee already leads another pod.")
        lead.pod_id = item.id
    if changes.get("name") and db.query(Pod).filter(Pod.name == changes["name"], Pod.id != pod_id).first():
        raise HTTPException(409, "Pod name already exists.")
    for key, value in changes.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item

@router.delete("/{pod_id}")
def deactivate_pod(pod_id: int, db: Session = Depends(get_db)):
    item = db.get(Pod, pod_id)
    if not item:
        raise HTTPException(404, "Pod not found.")
    item.is_active = False
    db.commit()
    return {"message": "Pod deactivated. Employee records were preserved."}
