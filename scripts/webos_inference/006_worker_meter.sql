BEGIN;
CREATE TABLE webos_inference.meter_order (
    request_id uuid PRIMARY KEY REFERENCES webos_inference.request(id),
    tariff text NOT NULL,
    max_output integer NOT NULL CHECK (max_output BETWEEN 1 AND 32768),
    codex_goal uuid,
    terminal text CHECK (terminal IN ('completed','cancelled','tier_busy','failed','interrupted')),
    worker_group text,
    worker_slot text,
    execution uuid,
    receipt jsonb,
    receipt_hash bytea CHECK (octet_length(receipt_hash)=32),
    receipt_signature bytea CHECK (octet_length(receipt_signature)=32),
    settled_at timestamptz,
    UNIQUE(request_id,tariff),
    CHECK ((worker_slot IS NULL) = (execution IS NULL) AND (worker_group IS NULL) = (execution IS NULL)),
    CHECK ((receipt IS NULL) = (receipt_hash IS NULL) AND (receipt IS NULL) = (receipt_signature IS NULL)
           AND (receipt IS NULL OR execution IS NOT NULL))
);
CREATE TABLE webos_inference.meter_eligible (
    request_id uuid NOT NULL,
    tariff text NOT NULL,
    worker_group text NOT NULL,
    PRIMARY KEY(request_id,worker_group),
    FOREIGN KEY(request_id,tariff) REFERENCES webos_inference.meter_order(request_id,tariff),
    FOREIGN KEY(tariff,worker_group) REFERENCES webos_inference.token_rate(tariff,worker_group)
);
ALTER TABLE webos_inference.meter_order ADD FOREIGN KEY(request_id,worker_group)
    REFERENCES webos_inference.meter_eligible(request_id,worker_group);
CREATE INDEX meter_order_pending ON webos_inference.meter_order(request_id)
    WHERE settled_at IS NULL AND terminal IS NOT NULL;
CREATE INDEX meter_order_by_goal ON webos_inference.meter_order(codex_goal) WHERE codex_goal IS NOT NULL;
CREATE TABLE webos_inference.meter_diagnostic (
    request_id uuid NOT NULL REFERENCES webos_inference.meter_order(request_id),
    reason text NOT NULL CHECK (reason IN ('counter_shape','unclassified','limit_mismatch',
                                          'conflicting_receipt','completion_mismatch')),
    receipt_hash bytea NOT NULL CHECK (octet_length(receipt_hash)=32),
    receipt_signature bytea NOT NULL CHECK (octet_length(receipt_signature)=32),
    evidence jsonb NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(request_id, reason, receipt_hash)
);
CREATE FUNCTION webos_inference.clear_closed_meter_goal() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
BEGIN
    UPDATE webos_inference.meter_order SET codex_goal=NULL WHERE request_id=NEW.id;
    RETURN NEW;
END $$;
CREATE TRIGGER clear_closed_meter_goal AFTER UPDATE OF owner ON webos_inference.request
    FOR EACH ROW WHEN (OLD.owner IS NOT NULL AND NEW.owner IS NULL)
    EXECUTE FUNCTION webos_inference.clear_closed_meter_goal();
REVOKE ALL ON FUNCTION webos_inference.clear_closed_meter_goal() FROM PUBLIC;
COMMIT;
