from datetime import date, time
from pydantic import BaseModel, ConfigDict, Field, EmailStr, model_validator

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=1, max_length=30)
    full_name: str = Field(min_length=1, max_length=120)
    email: str | None = None
    notes: str | None = None
    pod_id: int | None = None
    weekly_off_days: list[int] = Field(default_factory=list)

class EmployeeUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = None
    notes: str | None = None
    pod_id: int | None = None
    weekly_off_days: list[int] | None = None
    is_active: bool | None = None

class EmployeeOut(ORMModel):
    id: int
    employee_code: str
    full_name: str
    email: str | None
    is_active: bool
    pod_id: int | None = None
    weekly_off_days: list[int] = Field(default_factory=list)

class PodCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    lead_employee_id: int | None = None

class PodUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    lead_employee_id: int | None = None
    is_active: bool | None = None

class PodOut(ORMModel):
    id: int
    name: str
    description: str | None
    lead_employee_id: int | None
    is_active: bool

class BrandCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None

class BrandOut(ORMModel):
    id: int
    name: str
    description: str | None
    is_active: bool

class ProcessCreate(BaseModel):
    brand_id: int
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None

class ProcessOut(ORMModel):
    id: int
    brand_id: int
    name: str
    description: str | None
    is_active: bool

class AssignmentCreate(BaseModel):
    employee_id: int
    brand_id: int
    process_id: int
    is_primary: bool = False
    preferred_weekly_offs: list[int] = Field(default_factory=list)
    available_from: date | None = None
    available_until: date | None = None

class AssignmentUpdate(BaseModel):
    is_primary: bool | None = None
    preferred_weekly_offs: list[int] | None = None
    available_from: date | None = None
    available_until: date | None = None

class AssignmentOut(ORMModel):
    id: int
    employee_id: int
    brand_id: int
    process_id: int
    is_primary: bool
    preferred_weekly_offs: list[int]
    available_from: date | None
    available_until: date | None

class RuleCreate(BaseModel):
    process_id: int
    operating_days: list[int] = Field(default_factory=lambda: [1,2,3,4,5,6,7])
    minimum_staff: int = Field(default=1, ge=1)
    daily_minimum_staff: dict[str, int] = Field(default_factory=dict)
    shift_start: time = time(9, 0)
    shift_end: time = time(18, 0)
    allow_public_holidays: bool = False

class RuleUpdate(BaseModel):
    operating_days: list[int] | None = None
    minimum_staff: int | None = Field(default=None, ge=1)
    daily_minimum_staff: dict[str, int] | None = None
    shift_start: time | None = None
    shift_end: time | None = None
    allow_public_holidays: bool | None = None

class RuleOut(ORMModel):
    id: int
    process_id: int
    operating_days: list[int]
    minimum_staff: int
    daily_minimum_staff: dict[str, int] = Field(default_factory=dict)
    shift_start: time
    shift_end: time
    allow_public_holidays: bool

class LeaveCreate(BaseModel):
    employee_id: int
    start_date: date
    end_date: date
    leave_type: str = "annual"
    reason: str | None = None

class LeaveOut(ORMModel):
    id: int
    employee_id: int
    start_date: date
    end_date: date
    leave_type: str
    status: str
    reason: str | None

class HolidayCreate(BaseModel):
    holiday_date: date
    name: str
    is_public_holiday: bool = True

class HolidayOut(ORMModel):
    id: int
    holiday_date: date
    name: str
    is_public_holiday: bool
