BEGIN;
SET LOCAL lock_timeout = '3s';
ALTER TABLE webos_inference.request
    ADD COLUMN worker_group text,
    ADD COLUMN worker_deployment text,
    ADD COLUMN codex_thread uuid,
    ADD COLUMN codex_turn uuid;
CREATE INDEX inference_thread_placement ON webos_inference.request
    (owner, codex_thread, started_at DESC, id DESC)
    WHERE codex_thread IS NOT NULL AND status='completed' AND worker_group IS NOT NULL;
-- Account deletion preserves the financial record and discards its QCodex identifiers.
CREATE FUNCTION webos_inference.clear_closed_placement() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    NEW.codex_thread := NULL;
    NEW.codex_turn := NULL;
    RETURN NEW;
END $$;
CREATE TRIGGER clear_closed_placement BEFORE UPDATE OF owner ON webos_inference.request
    FOR EACH ROW WHEN (OLD.owner IS NOT NULL AND NEW.owner IS NULL)
    EXECUTE FUNCTION webos_inference.clear_closed_placement();
REVOKE ALL ON FUNCTION webos_inference.clear_closed_placement() FROM PUBLIC;
COMMIT;
