from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Process, OperatingRule
from app.schemas import RuleCreate, RuleUpdate, RuleOut

router = APIRouter(prefix="/operating-rules", tags=["Operating rules"])

def validate_daily_minimums(values):
    if values is None:
        return
    for day, minimum in values.items():
        if str(day) not in {"1", "2", "3", "4", "5", "6", "7"}:
            raise HTTPException(422, "Daily minimum keys must be ISO weekdays 1-7")
        if not isinstance(minimum, int) or minimum < 1:
            raise HTTPException(422, "Daily minimum staffing values must be positive integers")

@router.post("/", response_model=RuleOut, status_code=201)
def create_rule(payload: RuleCreate, db: Session = Depends(get_db)):
    validate_daily_minimums(payload.daily_minimum_staff)
    if any(day not in range(1, 8) for day in payload.operating_days):
        raise HTTPException(422, "Operating days must use ISO values 1-7 (Mon-Sun)")
    if payload.shift_end <= payload.shift_start:
        raise HTTPException(422, "shift_end must be later than shift_start")
    if not db.get(Process, payload.process_id):
        raise HTTPException(404, "Process not found")
    if db.query(OperatingRule).filter(OperatingRule.process_id == payload.process_id).first():
        raise HTTPException(409, "An operating rule already exists for this process")
    item = OperatingRule(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.get("/", response_model=list[RuleOut])
def list_rules(db: Session = Depends(get_db)):
    return db.query(OperatingRule).order_by(OperatingRule.process_id).all()


@router.patch("/{rule_id}", response_model=RuleOut)
def update_rule(rule_id: int, payload: RuleUpdate, db: Session = Depends(get_db)):
    item = db.get(OperatingRule, rule_id)
    if not item:
        raise HTTPException(404, "Operating rule not found")
    changes = payload.model_dump(exclude_unset=True)
    validate_daily_minimums(changes.get("daily_minimum_staff"))
    days = changes.get("operating_days")
    if days is not None and any(day not in range(1, 8) for day in days):
        raise HTTPException(422, "Operating days must use ISO values 1-7")
    start = changes.get("shift_start", item.shift_start)
    end = changes.get("shift_end", item.shift_end)
    if start >= end:
        raise HTTPException(422, "shift_end must be later than shift_start")
    for key, value in changes.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item

@router.delete("/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    item = db.get(OperatingRule, rule_id)
    if not item:
        raise HTTPException(404, "Operating rule not found")
    db.delete(item)
    db.commit()
    return {"message": "Operating rule removed."}
