-- Optional per-request limit. Apply before enabling webos_max_cc requests.
-- Older clients and a rolled back API leave the column null.
ALTER TABLE webos_inference.meter_order ADD COLUMN IF NOT EXISTS client_ceiling integer
    CHECK (client_ceiling BETWEEN 1 AND 2400000);
