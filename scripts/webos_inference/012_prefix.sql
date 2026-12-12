-- Nullable so existing transfers keep their original wire format.
BEGIN;
SET LOCAL lock_timeout='4s';
ALTER TABLE webos_inference.checkpoint_route
    ADD COLUMN delta jsonb CHECK (jsonb_typeof(delta)='object');
COMMIT;
