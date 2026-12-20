# RosterFlow — Smart Roster Management System

RosterFlow is a browser-based monthly roster management application for operations teams managing employees across brands, processes and operational pods. It uses React + Vite, FastAPI, SQLAlchemy and PostgreSQL (Supabase).

## Assessment coverage

- 36 fictional employees across 4 operational pods, each with a pod lead.
- 30 sample brands and 90 processes.
- Seed distribution: 24/30 brands (80%) have one dedicated employee handling all three processes; the other six brands have two or three employees.
- Every multi-resource brand contains a shared process assignment; some employees are shared across brands.
- Per-process operating days, shift times, public-holiday rules, minimum staffing and weekday-specific minimum staffing overrides.
- Employee-level fixed weekly offs, assignment availability dates, approved leave and approved comp-off.
- Monthly generation, coverage matrix, hard-constraint conflicts and soft-preference warnings.
- Company-wide roster, pod-wise/brand-wise/process-wise coverage explorer and employee day-status view.
- Validated manual employee reassignment and manual shift-time edits.
- Non-mutating what-if preview for one employee becoming unavailable on a selected date.
- Leave approval/rejection and CSV export.

The 80/20 distribution is a property of the included assessment sample data, not a hard-coded restriction. Operations managers can create additional brands, processes, employees and assignments through the API/UI.

## Architecture

```text
React + Vite browser application
             |
             | HTTP / JSON
             v
FastAPI routers and request validation
             |
             v
Deterministic scheduling service + conflict analysis
             |
             v
SQLAlchemy ORM
             |
             v
PostgreSQL (Supabase)
```

## Data model

- **Employee**: employee code, name, active state, pod and fixed weekly-off days.
- **Pod**: name, description and lead employee. Each employee belongs to an optional pod.
- **Brand**: client/business unit.
- **Process**: belongs to one brand and has its own operating rule.
- **EmployeeAssignment**: employee-to-brand/process relationship, primary status, preferred weekly-off days and assignment availability dates.
- **OperatingRule**: operating weekdays, base minimum staffing, optional weekday-specific minimum staffing overrides, shift times and public-holiday behaviour.
- **LeaveRequest**: date range, leave type (`annual`, `sick`, `personal`, `comp_off`) and approval status. Only approved requests block generation.
- **Holiday**: calendar date, name and public-holiday flag.
- **RosterEntry**: saved employee/process/brand/date/shift record. `source` distinguishes generated entries from manual edits.

## Scheduling and validation

For each active process rule and each operating date in the selected month, the scheduler:

1. Applies the process operating calendar and public-holiday policy.
2. Uses the base minimum staffing requirement, overridden by `daily_minimum_staff` for the ISO weekday when configured. Example: `{"6": 2}` requires two employees on Saturdays.
3. Counts preserved manual entries toward process coverage.
4. Builds candidates from active employees assigned to the relevant brand and process.
5. Enforces hard constraints: assignment availability dates, approved leave/comp-off, fixed weekly offs and no overlapping shifts across brands/processes.
6. Ranks eligible candidates by daily workload, preferred weekly-off request, primary assignment and stable employee ID.
7. Allocates eligible people and reports a dated coverage gap when staffing is still below the required minimum.
8. Reports a **warning** if a preferred weekly-off request is overridden to protect mandatory client coverage. Preferences never override hard constraints.

Manual roster entries are preserved during generation. If a later leave approval, employee schedule change or assignment change makes a manual entry invalid, validation reports it instead of silently deleting the manager's edit. Generated entries are regenerated for the requested scope; manual entries remain protected.

The allocator is deterministic and explainable, but it is greedy rather than a global optimisation solver. A greedy scheduler can report a shortage even where a more sophisticated global solver might find a different feasible allocation. The application exposes those shortages rather than silently claiming full coverage.

## Handling employee unavailability

- A single-resource brand has no automatic substitute unless another qualified assignment exists. If its only employee is unavailable on a required day, the affected processes are reported as coverage gaps.
- For a multi-resource process, the scheduler evaluates the remaining assigned employees. If the remaining team can meet minimum staffing, coverage stays green; otherwise the exact shortage is returned.
- The **Conflicts → What-if: employee unavailable** tool simulates one employee being unavailable on one date. It does not modify saved roster data.
- Managers can manually reassign a shift to an employee already assigned to the same brand/process. The API checks active status, assignment availability, approved time off, fixed weekly off, process calendar, public-holiday policy and overlapping shifts.
- Managers can edit shift start/end times. The API rejects invalid time ranges, leave/weekly-off conflicts and overlapping assignments.

## Stakeholder views

- **Company-wide**: monthly roster table with date, brand, process, pod and employee filters.
- **Pod-wise**: coverage explorer groups employee headcount, shifts, processes and relevant gaps by pod lead.
- **Brand-wise**: coverage explorer shows assigned employees, process count, shifts and coverage gaps per brand.
- **Process-wise**: coverage explorer shows qualified employees, scheduled shifts and dated coverage gaps per process.
- **Employee-wise**: employee day-status view shows working, fixed weekly off, public holiday, approved leave/comp-off and conflicts.

## Sample dataset

Run the seed only after applying the migrations. It creates or updates four sample pods and preserves additional manager-created pods already in the database; every active pod receives a distinct lead who is also a member. It creates or updates 36 fictional `RF001`–`RF036` employees, 30 named assessment sample brands, 90 processes and 4 pods. It rebuilds assignments for those 36 demo employees within the 30 managed sample brands to ensure the 80/20 distribution is reproducible, clears stale generated roster entries for those sample brands, and preserves manual roster entries for validation. It does not delete employees or user-created brands. Back up the database before running the seed against a database containing custom assignments for the RF001–RF036 demo employees. Known legacy process records from the previous demo seed are deactivated only when no non-demo employee is assigned to them; user-created processes and assignments are preserved.

Expected distribution:

| Brand staffing pattern | Brand count | Employees per brand |
|---|---:|---:|
| Dedicated single-resource | 24 | 1 |
| Multi-resource | 4 | 3 |
| Multi-resource | 2 | 2 |

This yields exactly 80% single-resource brands. The six multi-resource brands have shared-process assignments; four employees are also assigned across more than one brand. The seed includes both 365-day and restricted operating calendars, different weekly-off patterns, public holidays, approved leave and a weekday-specific minimum-staffing example.

## Local setup

### Requirements
- Python 3.11+
- Node.js 22.18+ recommended for the current Vite/Rolldown toolchain
- PostgreSQL database (Supabase supported)

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set `DATABASE_URL` in `backend/.env` to your PostgreSQL connection string. Never share or commit the real `.env` file.

Before starting the updated API against an existing Supabase database, run both SQL files in the Supabase SQL Editor, in this order:

1. `backend/migrations/2026_12_20_rosterflow_pods_weekly_offs.sql`
2. `backend/migrations/2026_12_20_daily_minimum_staff.sql`

Then start the API:

```powershell
uvicorn app.main:app --reload
```

API docs: `http://127.0.0.1:8000/docs`

Seed the assessment sample (safe to rerun for the named demo records):

```powershell
python -m app.seed
```

### Frontend

```powershell
cd frontend
npm ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

Set `VITE_API_URL` in `frontend/.env` if the API is not running at `http://127.0.0.1:8000`.

Production build:

```powershell
npm run build
```

### Tests

From the `backend` folder, with the project's virtual environment active:

```powershell
pip install pytest
python -m pytest -q
```

The tests use an isolated in-memory SQLite database and cover single-resource unavailability, multi-resource backup, minimum staffing of two, soft-preference overrides, weekday-specific staffing, cross-brand shift overlap, manual shift editing and the 80/20 seed distribution. They do not connect to or modify the configured Supabase database.

## API overview

- `GET/POST /employees/`, `PATCH/DELETE /employees/{id}`
- `GET/POST /pods/`, `PATCH/DELETE /pods/{id}`
- `GET/POST /brands/`
- `GET/POST /processes/`
- `GET/POST /assignments/`, `PATCH/DELETE /assignments/{id}`
- `GET/POST /operating-rules/`, `PATCH/DELETE /operating-rules/{id}`
- `GET/POST /leaves/`, `PATCH /leaves/{id}/status`
- `GET/POST /holidays/`
- `GET /rosters/`, `GET /rosters/day-status`
- `POST /rosters/generate`
- `GET /rosters/validate` — non-mutating full-month validation
- `GET /rosters/impact-preview` — non-mutating single-employee/date availability simulation
- `PATCH /rosters/{id}/employee` — validated employee reassignment
- `PATCH /rosters/{id}` — validated manual shift-time edit
- `GET /health`

## Assessment approach — eight questions

1. **How are employees, brands, processes, pods and relationships modelled?** Employees belong to optional pods; pods have lead employees; processes belong to brands; employee assignments connect employees to brand/process pairs and allow single-resource, multi-resource, shared-process and cross-brand arrangements.
2. **How does roster generation work and how are constraints checked?** A deterministic greedy scheduler iterates over process operating days, applies hard eligibility rules, ranks available employees by workload and preferences, allocates the required headcount and returns dated coverage gaps when it cannot meet minimum staffing.
3. **How are single-resource and multi-resource brands handled?** Both are represented through the same process-level assignment model. A single-resource brand has one employee assigned across its processes; multi-resource brands split ownership and can share selected processes. Backup employees are evaluated against the process minimum.
4. **What happens when the only employee covering a brand is unavailable?** The employee is excluded for the unavailable date. If no other qualified assignment exists, every affected operating process reports a dated coverage gap and shortage.
5. **How are conflicting requirements or insufficient staffing handled?** Hard constraints are never bypassed. Coverage gaps and invalid preserved manual entries are errors; preferred weekly-off overrides are warnings. Unresolved issues remain visible for manager action.
6. **What is automated and what remains under human control?** Eligibility checks, roster generation, coverage validation and what-if impact analysis are automated. Resource allocation, leave approval, manual edits and final conflict resolution remain manager-controlled.
7. **What changes would support twice the team and brand count?** Add formal migration tooling, query/index optimisation, background generation jobs, role-based access, audit history, tenant isolation and a constraint solver for global optimisation.
8. **What would be improved with one additional week?** Replace greedy allocation with a constraint optimiser, add fairness/rest-period rules, add roster publishing/version history, strengthen role-based access and expand browser-level end-to-end tests.

## Deployment and submission

- Deploy the FastAPI backend on a Python-compatible host and configure `DATABASE_URL` and `CORS_ORIGINS` as environment variables.
- Apply both SQL migrations to the production database before starting the updated API.
- Deploy the React frontend as a static Vite site and set `VITE_API_URL` to the deployed backend URL at build time.
- Verify `/health`, `/docs`, employee/brand/process data, roster generation, coverage gaps and the what-if impact preview on the live deployment.
- Record a 3–5 minute walkthrough covering roster generation, different process calendars, conflict detection and a post-generation change.
- Submit the public application URL, GitHub repository, README, `.env.example`, demo video, approach note and LinkedIn profile as requested by Datastraw.

## Suggested 3–5 minute demo

1. Show Overview: 36 employees, 30 brands, 90 processes and 4 pods.
2. Show the sample staffing distribution: 24 single-resource brands and six multi-resource brands.
3. Show Teams: pod leads and employee membership.
4. Show Operations: per-process schedules, shift times and weekday minimum staffing overrides.
5. Generate January 2027 and open Coverage to show daily required versus assigned staffing.
6. Open Conflicts and explain the single-resource employee leave/weekly-off gap and the preference warnings.
7. Use the what-if tool to make one employee unavailable for a date; explain whether a shared-process backup preserves coverage.
8. Reassign a roster entry or edit shift times and show that the API validates the manual change.

Do not claim a feature is live in the demo unless it has been enabled and verified in the deployed environment.
