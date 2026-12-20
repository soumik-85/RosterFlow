from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Brand
from app.schemas import BrandCreate, BrandOut

router = APIRouter(prefix="/brands", tags=["Brands"])

@router.post("/", response_model=BrandOut, status_code=201)
def create_brand(payload: BrandCreate, db: Session = Depends(get_db)):
    if db.query(Brand).filter(Brand.name == payload.name).first():
        raise HTTPException(409, "Brand already exists")
    item = Brand(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.get("/", response_model=list[BrandOut])
def list_brands(db: Session = Depends(get_db)):
    return db.query(Brand).order_by(Brand.id).all()
