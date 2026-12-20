-- Run once in Supabase SQL Editor before deploying the updated API.
CREATE TABLE IF NOT EXISTS pods (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    lead_employee_id INTEGER REFERENCES employees(id) ON DELETE SET NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

ALTER TABLE employees
    ADD COLUMN IF NOT EXISTS pod_id INTEGER REFERENCES pods(id) ON DELETE SET NULL;

ALTER TABLE employees
    ADD COLUMN IF NOT EXISTS weekly_off_days JSON NOT NULL DEFAULT '[]'::json;

CREATE INDEX IF NOT EXISTS ix_employees_pod_id ON employees(pod_id);
