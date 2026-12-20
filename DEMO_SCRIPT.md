# RosterFlow — 3–5 Minute Demo Script

1. **Overview (20–30 sec):** Show 36 employees, 30 sample brands, 90 processes and 4 operational pods. Explain the React → FastAPI → PostgreSQL architecture.
2. **Staffing model (30–40 sec):** Show that 24/30 brands (80%) have one dedicated employee and six brands have two or three employees. Open a multi-resource brand and show its shared process.
3. **Teams (25–35 sec):** Show pod leads, team membership and different weekly-off patterns.
4. **Operations (35–45 sec):** Show process-specific operating days, shift timings, public-holiday behaviour, base minimum staffing and a weekday-specific staffing override.
5. **Roster and coverage (45–60 sec):** Generate January 2027. Show the company-wide roster, then Coverage views for pod, brand and process. Explain required versus assigned coverage.
6. **Conflict and change handling (45–60 sec):** Show the single-resource leave/weekly-off coverage gap. In Conflicts, select an employee and date in the what-if preview. Explain that the simulation does not modify saved roster data and that shared-process backup can preserve coverage.
7. **Manual control (20–30 sec):** Reassign a shift to another qualified employee or edit shift times. Show that invalid assignments/overlaps are rejected and saved manual changes are revalidated.
8. **Close (10 sec):** Mention the README, setup instructions, tests and approach note.

Only demonstrate features after confirming they work in the deployed environment. Do not claim the local test database is the live Supabase database.
