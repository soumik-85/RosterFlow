# RosterFlow — Implementation and Verification Report

## Implemented in this update

### A. Team, brand and process management
- Assessment seed now creates 36 demo employees, 30 sample brands, 90 sample processes and 4 pods with pod leads.
- Exactly 24/30 sample brands (80%) have one dedicated employee assigned to all three processes.
- The remaining six brands have 2–3 employees (four with three, two with two).
- Every multi-resource brand has a shared process; four employees have cross-brand assignments.
- Assignment create, edit and remove are available through the Operations UI and API.
- Pod leads are automatically made members of their pod. A lead cannot be moved/deactivated until the lead role is reassigned.

### B. Client-specific rules
- Process-specific operating weekdays, shifts, public-holiday behaviour and base minimum staffing.
- New weekday-specific minimum staffing overrides, e.g. `{ "6": 2 }` for two employees on Saturdays.
- Employee fixed weekly offs remain separate from process operating calendars.

### C. Monthly roster generation
- Deterministic scheduler enforces active employee, assignment, availability dates, approved leave/comp-off, fixed weekly offs and cross-brand/process shift-overlap constraints.
- Shared-process resources are evaluated together.
- Coverage output includes required, assigned and shortage counts per process/date.
- Unmet mandatory staffing is returned as an explicit dated coverage gap.

### D. Conflict detection and validation
- Conflicts identify brand, process, date, required headcount, assigned headcount and shortage.
- Candidate blocking reasons include fixed weekly off, approved leave/comp-off, assignment availability and overlapping shifts.
- Overlapping responsibilities are explicitly reported.
- Preferred weekly-off overrides are reported as warnings, not mandatory failures.
- Preserved manual entries are checked against assignments, availability, leave, weekly offs, public-holiday/process calendars and configured shift windows.

### E. Roster views and editing
- Company-wide roster with brand/process/pod/date filters.
- New Coverage explorer with pod-wise, brand-wise and process-wise summaries and daily process coverage.
- Employee day-status view remains available for working days, weekly offs, public holidays and approved time off.
- Manual employee reassignment and shift-time editing are validated by the backend.

### F. Handling changes
- New non-mutating `GET /rosters/impact-preview` simulates one employee unavailable on a selected date across all brands/processes.
- New `GET /rosters/validate` re-evaluates the month against current rules and preserved manual edits without saving a regenerated roster.
- Leave approval/rejection and manual roster changes trigger validation in the UI.

## Automated verification performed

- Backend Python compilation: passed.
- Backend test suite: **12 passed** using isolated in-memory SQLite.
- Seed integration test: passed; verified 36 employees, 30 brands, 90 active sample processes, 4 pods, 96 process assignments and 24/30 (80%) single-resource distribution. Re-running the seed is idempotent for the managed sample data.
- January 2027 seeded scheduler preview: generated 1,998 shifts, 11 critical coverage gaps and 4 preference warnings. The critical gaps are intentional demonstrations: weekly-off gaps for the 365-day single-resource brand and approved-leave gaps for a single-resource brand.
- Single-resource unavailability simulation: one unavailable employee caused three process coverage gaps for that brand on the selected date.
- Multi-resource backup simulation: one unavailable employee did not create a coverage gap where the remaining shared-process employee could satisfy the minimum.
- Frontend JSX parsing: passed.
- Frontend ESLint: passed.
- FastAPI OpenAPI generation: passed; new validation and impact-preview routes are registered.

## Not verified in this environment

- The production Vite build could not be completed in this Linux environment. The uploaded `node_modules` contained platform-specific dependencies without the Linux Rolldown native binding; fresh `npm ci` also timed out. The source JSX parser and ESLint both passed. Run `npm.cmd ci` and `npm.cmd run build` on the Windows development machine with Node.js 22.18+.
- The new SQL migration has not been applied to the user's live Supabase database.
- The sample seed has not been run against the live Supabase database.
- Browser-based end-to-end testing, public deployment, demo recording and final submission email remain outstanding.

## Required steps before running locally

1. Keep the existing `backend/.env` and `frontend/.env`; this package intentionally does not contain real environment files.
2. In Supabase SQL Editor, run `backend/migrations/2026_12_20_daily_minimum_staff.sql` after the previously supplied pods/weekly-offs migration has already been applied.
3. Back up Supabase before running the seed. It rebuilds assignments for demo employees `RF001`–`RF036` inside the 30 managed sample brands and clears stale generated roster entries for those brands. It preserves manual roster entries and user-created brands.
4. Run `python -m app.seed` from the backend folder.
5. Generate a fresh monthly roster and test the Coverage and Conflicts pages.
6. Run the frontend production build locally and resolve any environment-specific issues before deployment.

This report distinguishes source-level implementation and isolated automated tests from live Supabase and deployed application verification. Do not describe the latter as complete until those checks have been performed.
