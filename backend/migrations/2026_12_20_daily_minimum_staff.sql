-- Adds optional weekday-specific coverage overrides to process operating rules.
-- Example: {"6": 2, "7": 2} requires two people on Saturdays and Sundays.
ALTER TABLE operating_rules
ADD COLUMN IF NOT EXISTS daily_minimum_staff JSONB NOT NULL DEFAULT '{}'::jsonb;
