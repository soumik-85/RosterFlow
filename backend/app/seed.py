"""Idempotent Datastraw assessment demo dataset.

Creates 36 fictional employees, 30 assessment brands, 4 pods, 90 processes,
and a transparent 80/20 staffing mix. Existing non-demo records are retained.
The script only rebuilds assignments for the RF001-RF036 demo employees inside
these 30 managed sample brands; it does not delete employees or user-created brands.
"""
from datetime import date, timedelta, time
from sqlalchemy.orm import Session

from app.database import SessionLocal, Base, engine
from app.models import Employee, Brand, Process, EmployeeAssignment, OperatingRule, Holiday, LeaveRequest, Pod, RosterEntry

BRANDS = [
    ("NexaRetail", "Retail customer experience and order operations"),
    ("CloudServe", "Cloud infrastructure and technical support"),
    ("FinEdge", "Financial services and transaction operations"),
    ("NovaDesk Solutions", "Back-office and customer experience operations"),
    ("FineEdge Cloud Serve", "Cloud support and service operations"),
    ("UrbanCart", "D2C retail support and fulfilment"),
    ("PureGlow", "Beauty and personal care customer operations"),
    ("HomeNest", "Home and lifestyle customer operations"),
    ("FitFuel", "Nutrition and fitness customer operations"),
    ("StyleStreet", "Fashion retail and returns operations"),
    ("TechOrbit", "Consumer technology support operations"),
    ("PetCircle", "Pet care and subscription operations"),
    ("DailyHarvest", "Grocery and delivery operations"),
    ("AquaPure", "Water products and service operations"),
    ("GlowTheory", "Beauty commerce operations"),
    ("TravelEase", "Travel booking support operations"),
    ("LearnSphere", "Education platform support operations"),
    ("AutoMate", "Automotive commerce operations"),
    ("GreenBasket", "Sustainable products and grocery operations"),
    ("KitchenKart", "Kitchen and appliance support operations"),
    ("Petal & Pine", "Lifestyle and gifting operations"),
    ("WellSpring", "Wellness commerce operations"),
    ("Kidora", "Kids and family retail operations"),
    ("SwiftShip", "Delivery and logistics operations"),
    ("BrightHome", "Home essentials support operations"),
    ("NovaFit", "Fitness equipment and membership support"),
    ("CraftLane", "Handmade marketplace operations"),
    ("BookNest", "Books and learning products operations"),
    ("CloudCart", "SaaS-enabled commerce operations"),
    ("UrbanPet", "Pet supplies and subscription operations"),
]
PROCESS_TEMPLATES = [
    ("Customer Support", "Customer queries, issue resolution and escalations"),
    ("Order & Returns", "Order updates, cancellations, returns and refunds"),
    ("Quality Assurance", "Conversation reviews, accuracy and process compliance"),
]
FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Reyansh", "Ayaan", "Krishna", "Ishaan", "Shaurya",
    "Atharv", "Dhruv", "Kabir", "Rohan", "Ananya", "Diya", "Aadhya", "Saanvi", "Myra", "Ira",
    "Anika", "Kiara", "Pari", "Meera", "Riya", "Ishita", "Sara", "Navya", "Tara", "Kavya", "Neha", "Priya", "Rahul", "Karan", "Dev", "Amit",
]
POD_SPECS = [
    ("North Pod", "Retail, customer support and fulfilment operations"),
    ("South Pod", "Technical support and service operations"),
    ("East Pod", "Finance, verification and transaction operations"),
    ("West Pod", "Shared services, quality and back-office operations"),
]


def _get_or_create_brand(db: Session, name: str, description: str):
    item = db.query(Brand).filter_by(name=name).first()
    if not item:
        item = Brand(name=name, description=description, is_active=True)
        db.add(item)
        db.flush()
    else:
        item.description = description
        item.is_active = True
    return item


def seed_database():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        # 1. Brands and processes: exactly 30 managed sample brands.
        brand_rows = [_get_or_create_brand(db, name, description) for name, description in BRANDS]
        brand_by_name = {brand.name: brand for brand in brand_rows}
        process_by_brand = {}
        for brand_index, brand in enumerate(brand_rows):
            process_list = []
            for process_index, (process_name, description) in enumerate(PROCESS_TEMPLATES):
                process = db.query(Process).filter_by(brand_id=brand.id, name=process_name).first()
                if not process:
                    process = Process(brand_id=brand.id, name=process_name, description=description, is_active=True)
                    db.add(process)
                    db.flush()
                else:
                    process.description = description
                    process.is_active = True

                # Process 1: 365-day service for selected brands; otherwise six days.
                if process_index == 0:
                    days = [1, 2, 3, 4, 5, 6] if brand_index == 29 else ([1, 2, 3, 4, 5, 6, 7] if brand_index == 0 or brand_index >= 24 else [1, 2, 3, 4, 5, 6])
                    start, end = ("06:00", "09:00") if brand_index == 29 else ("09:00", "12:00")
                    minimum = 2 if brand_index == 29 else 1
                    daily_minimums = {"5": 2} if brand_index == 29 else {}
                    allow_holidays = brand_index in {24, 28, 29}
                elif process_index == 1:
                    days, start, end, minimum, daily_minimums, allow_holidays = [1, 2, 3, 4, 5], "12:00", "15:00", 1, {}, False
                else:
                    days, start, end, minimum, daily_minimums, allow_holidays = [1, 2, 3, 4, 5], "15:00", "18:00", 1, {}, False

                rule = db.query(OperatingRule).filter_by(process_id=process.id).first()
                if not rule:
                    rule = OperatingRule(process_id=process.id)
                    db.add(rule)
                rule.operating_days = days
                rule.minimum_staff = minimum
                rule.daily_minimum_staff = daily_minimums
                rule.shift_start = time.fromisoformat(start)
                rule.shift_end = time.fromisoformat(end)
                rule.allow_public_holidays = allow_holidays
                process_list.append(process)
            process_by_brand[brand.name] = process_list

        managed_ids = {brand.id for brand in brand_rows}

        # 2. Employees: retain IDs/codes where already present.
        employees = []
        for index, first_name in enumerate(FIRST_NAMES, start=1):
            code = f"RF{index:03d}"
            employee = db.query(Employee).filter_by(employee_code=code).first()
            if not employee:
                employee = Employee(employee_code=code, full_name=f"{first_name} Sharma", email=f"{code.lower()}@rosterflow.demo", notes="Fictional Datastraw assessment demo employee")
                db.add(employee)
                db.flush()
            else:
                employee.full_name = f"{first_name} Sharma"
                employee.is_active = True
            employees.append(employee)

        # 3. Ensure four sample pods exist, but preserve any extra pods created
        # by the operations manager. Keep existing unique leads where possible.
        for pod_name, description in POD_SPECS:
            pod = db.query(Pod).filter_by(name=pod_name).first()
            if not pod:
                pod = Pod(name=pod_name, description=description, is_active=True)
                db.add(pod)
                db.flush()
            else:
                pod.description = description
                pod.is_active = True
        pods = db.query(Pod).filter(Pod.is_active.is_(True)).order_by(Pod.name).all()

        used_lead_ids = set()
        for pod in pods:
            lead = db.get(Employee, pod.lead_employee_id) if pod.lead_employee_id else None
            if not lead or not lead.is_active or lead.id in used_lead_ids:
                pod.lead_employee_id = None
            else:
                used_lead_ids.add(lead.id)

        # Fill missing lead roles with distinct active demo employees.
        available_leads = [employee for employee in employees if employee.id not in used_lead_ids]
        for pod in pods:
            if pod.lead_employee_id is None:
                if not available_leads:
                    raise RuntimeError("Not enough active employees to assign unique pod leads.")
                lead = available_leads.pop(0)
                pod.lead_employee_id = lead.id
                used_lead_ids.add(lead.id)

        # Ensure every pod lead is a member of their own pod, then distribute
        # remaining sample employees across the active pods.
        member_counts = {pod.id: 0 for pod in pods}
        for index, employee in enumerate(employees):
            employee.pod_id = None
            employee.weekly_off_days = [7] if index < 24 else ([6] if index % 2 == 0 else [7])
        for pod in pods:
            lead = db.get(Employee, pod.lead_employee_id)
            if lead:
                lead.pod_id = pod.id
                member_counts[pod.id] += 1
        for employee in employees:
            if employee.id in used_lead_ids:
                continue
            target_pod = min(pods, key=lambda pod: (member_counts[pod.id], pod.id))
            employee.pod_id = target_pod.id
            member_counts[target_pod.id] += 1

        # 4. Rebuild only the sample employees' assignments within the 30 managed brands.
        sample_employee_ids = [employee.id for employee in employees]
        db.query(EmployeeAssignment).filter(
            EmployeeAssignment.employee_id.in_(sample_employee_ids),
            EmployeeAssignment.brand_id.in_(managed_ids),
        ).delete(synchronize_session=False)
        # Generated rows are derived from assignments/rules and become stale
        # after reseeding. Preserve manual rows so validation can flag them.
        db.query(RosterEntry).filter(
            RosterEntry.brand_id.in_(managed_ids),
            RosterEntry.source == "generated",
        ).delete(synchronize_session=False)

        # Disable only the known legacy processes from the previous demo seed,
        # and only when no non-demo employee is assigned to them. User-created
        # processes are preserved.
        legacy_process_names = {
            "Order Management", "Returns & Refunds", "Technical Support",
            "Incident Management", "Cloud Operations", "Transaction Processing",
            "Account Verification", "Fraud Monitoring",
        }
        for process in db.query(Process).filter(Process.brand_id.in_(managed_ids), Process.name.in_(legacy_process_names)).all():
            external_assignment = db.query(EmployeeAssignment).filter(
                EmployeeAssignment.process_id == process.id,
                ~EmployeeAssignment.employee_id.in_(sample_employee_ids),
            ).first()
            if not external_assignment:
                process.is_active = False

        # First 24 brands: one dedicated employee handles all three processes.
        for brand_index in range(24):
            employee = employees[brand_index]
            for process_index, process in enumerate(process_by_brand[brand_rows[brand_index].name]):
                db.add(EmployeeAssignment(
                    employee_id=employee.id, brand_id=brand_rows[brand_index].id,
                    process_id=process.id, is_primary=(process_index == 0),
                    preferred_weekly_offs=[],
                ))

        # Six multi-resource brands: four with 3 people and two with 2 people.
        # The first process is shared; the other processes are separated.
        multi_groups = [
            [24, 25, 26], [26, 27, 28], [28, 29, 30], [30, 31, 32], [33, 34], [35, 33],
        ]
        for offset, member_indexes in enumerate(multi_groups):
            brand_index = 24 + offset
            brand = brand_rows[brand_index]
            p1, p2, p3 = process_by_brand[brand.name]
            first, second = member_indexes[0], member_indexes[1]
            # Shared process assignment: two employees can provide backup or joint cover.
            for employee_index in [first, second]:
                db.add(EmployeeAssignment(employee_id=employees[employee_index].id, brand_id=brand.id, process_id=p1.id, is_primary=True, preferred_weekly_offs=[3] if employee_index == first else []))
            # Process 2 and 3 have distinct owners; two-person brands split them.
            p2_owner = second if len(member_indexes) == 3 else first
            p3_owner = member_indexes[2] if len(member_indexes) == 3 else second
            db.add(EmployeeAssignment(employee_id=employees[p2_owner].id, brand_id=brand.id, process_id=p2.id, is_primary=False, preferred_weekly_offs=[]))
            db.add(EmployeeAssignment(employee_id=employees[p3_owner].id, brand_id=brand.id, process_id=p3.id, is_primary=False, preferred_weekly_offs=[]))

        # 5. Holidays and deterministic demo leave examples (idempotent).
        holiday_data = [
            (date(2027, 1, 26), "Republic Day"), (date(2027, 3, 8), "Holi - Demo Holiday"),
            (date(2027, 8, 15), "Independence Day"), (date(2027, 10, 2), "Gandhi Jayanti"),
            (date(2027, 12, 25), "Christmas"),
        ]
        for holiday_date, name in holiday_data:
            holiday = db.query(Holiday).filter_by(holiday_date=holiday_date).first()
            if not holiday:
                db.add(Holiday(holiday_date=holiday_date, name=name, is_public_holiday=True))
            else:
                holiday.name = name
                holiday.is_public_holiday = True

        for index in [2, 24]:
            employee = employees[index]
            start = date(2027, 1, 11) + timedelta(days=index % 5)
            leave = db.query(LeaveRequest).filter_by(employee_id=employee.id, start_date=start).first()
            if not leave:
                db.add(LeaveRequest(employee_id=employee.id, start_date=start, end_date=start + timedelta(days=1), leave_type="annual", status="approved", reason="Approved demo leave for roster testing"))
            else:
                leave.status = "approved"

        db.commit()

        # Report the actual distribution for auditability.
        brand_employee_counts = {}
        for brand in brand_rows:
            count = db.query(EmployeeAssignment.employee_id).filter(EmployeeAssignment.brand_id == brand.id).distinct().count()
            brand_employee_counts[brand.name] = count
        single = sum(count == 1 for count in brand_employee_counts.values())
        multi = sum(2 <= count <= 3 for count in brand_employee_counts.values())
        print("ROSTERFLOW ASSESSMENT SAMPLE SEEDED")
        print(f"Employees: {len(employees)} | Sample brands: {len(brand_rows)} | Processes: {len(brand_rows) * 3} | Pods: {len(pods)}")
        print(f"Assignments: {db.query(EmployeeAssignment).filter(EmployeeAssignment.brand_id.in_(managed_ids)).count()}")
        print(f"Single-resource brands: {single}/{len(brand_rows)} ({single / len(brand_rows):.0%})")
        print(f"Multi-resource brands (2-3 employees): {multi}/{len(brand_rows)}")
        print("Shared process examples: each of the six multi-resource brands has a process shared by two employees.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
