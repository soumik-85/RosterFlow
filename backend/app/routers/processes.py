from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Brand, Process
from app.schemas import ProcessCreate, ProcessOut

router = APIRouter(prefix="/processes", tags=["Processes"])

@router.post("/", response_model=ProcessOut, status_code=201)
def create_process(payload: ProcessCreate, db: Session = Depends(get_db)):
    if not db.get(Brand, payload.brand_id):
        raise HTTPException(404, "Brand not found")
    if db.query(Process).filter(Process.brand_id == payload.brand_id, Process.name == payload.name).first():
        raise HTTPException(409, "This process already exists for the brand")
    item = Process(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.get("/", response_model=list[ProcessOut])
def list_processes(db: Session = Depends(get_db)):
    return db.query(Process).order_by(Process.brand_id, Process.id).all()
