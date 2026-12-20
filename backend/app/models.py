from datetime import date, time, datetime
from sqlalchemy import (
    Boolean, Date, DateTime, ForeignKey, Integer, String, Time, Text,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON
from app.database import Base

class Employee(Base):
    __tablename__ = "employees"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(160), unique=True, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    pod_id: Mapped[int | None] = mapped_column(
        ForeignKey("pods.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # ISO weekday numbers: Monday=1 ... Sunday=7. Empty means no fixed weekly off.
    weekly_off_days: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    pod = relationship("Pod", foreign_keys=[pod_id], back_populates="employees")
    led_pods = relationship("Pod", foreign_keys="Pod.lead_employee_id", back_populates="lead")
    assignments = relationship("EmployeeAssignment", back_populates="employee")
    leave_requests = relationship("LeaveRequest", back_populates="employee")
    roster_entries = relationship("RosterEntry", back_populates="employee")

class Pod(Base):
    __tablename__ = "pods"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    lead_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    employees = relationship("Employee", foreign_keys="Employee.pod_id", back_populates="pod")
    lead = relationship("Employee", foreign_keys=[lead_employee_id], back_populates="led_pods")

class Brand(Base):
    __tablename__ = "brands"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    processes = relationship("Process", back_populates="brand")
    assignments = relationship("EmployeeAssignment", back_populates="brand")

class Process(Base):
    __tablename__ = "processes"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    brand = relationship("Brand", back_populates="processes")
    assignments = relationship("EmployeeAssignment", back_populates="process")
    operating_rule = relationship("OperatingRule", back_populates="process", uselist=False)
    __table_args__ = (UniqueConstraint("brand_id", "name", name="uq_process_brand_name"),)

class EmployeeAssignment(Base):
    __tablename__ = "employee_assignments"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"))
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"))
    process_id: Mapped[int] = mapped_column(ForeignKey("processes.id", ondelete="CASCADE"))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    # ISO weekday numbers: Monday=1 ... Sunday=7
    preferred_weekly_offs: Mapped[list] = mapped_column(JSON, default=list)
    available_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    available_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    employee = relationship("Employee", back_populates="assignments")
    brand = relationship("Brand", back_populates="assignments")
    process = relationship("Process", back_populates="assignments")
    __table_args__ = (
        UniqueConstraint("employee_id", "brand_id", "process_id", name="uq_employee_brand_process"),
    )

class OperatingRule(Base):
    __tablename__ = "operating_rules"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    process_id: Mapped[int] = mapped_column(ForeignKey("processes.id", ondelete="CASCADE"), unique=True)
    # ISO weekday numbers on which this process operates
    operating_days: Mapped[list] = mapped_column(JSON, default=lambda: [1,2,3,4,5,6,7])
    minimum_staff: Mapped[int] = mapped_column(Integer, default=1)
    # Optional per-ISO-weekday overrides, e.g. {"6": 2, "7": 2}.
    daily_minimum_staff: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    shift_start: Mapped[time] = mapped_column(Time, default=time(9, 0))
    shift_end: Mapped[time] = mapped_column(Time, default=time(18, 0))
    allow_public_holidays: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    process = relationship("Process", back_populates="operating_rule")

class Holiday(Base):
    __tablename__ = "holidays"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    holiday_date: Mapped[date] = mapped_column(Date, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    is_public_holiday: Mapped[bool] = mapped_column(Boolean, default=True)

class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"))
    start_date: Mapped[date] = mapped_column(Date, index=True)
    end_date: Mapped[date] = mapped_column(Date, index=True)
    leave_type: Mapped[str] = mapped_column(String(40), default="annual")
    status: Mapped[str] = mapped_column(String(20), default="approved")
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    employee = relationship("Employee", back_populates="leave_requests")

class RosterEntry(Base):
    __tablename__ = "roster_entries"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE")
    )
    brand_id: Mapped[int] = mapped_column(
        ForeignKey("brands.id", ondelete="CASCADE")
    )
    process_id: Mapped[int] = mapped_column(
        ForeignKey("processes.id", ondelete="CASCADE")
    )

    roster_date: Mapped[date] = mapped_column(Date, index=True)
    shift_start: Mapped[time] = mapped_column(Time)
    shift_end: Mapped[time] = mapped_column(Time)

    source: Mapped[str] = mapped_column(String(20), default="generated")

    employee = relationship("Employee", back_populates="roster_entries")
    brand = relationship("Brand")
    process = relationship("Process")

    __table_args__ = (
        UniqueConstraint(
            "employee_id",
            "process_id",
            "roster_date",
            name="uq_roster_employee_process_date",
        ),
    )