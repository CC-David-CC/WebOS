BEGIN;
CREATE TABLE webos_inference.public_billing_policy (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    active_tariff text
);
INSERT INTO webos_inference.public_billing_policy DEFAULT VALUES;

-- Old and new gateways share this admission boundary during service restarts.
CREATE FUNCTION webos_inference.require_public_meter_order() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE version text;
BEGIN
    SELECT active_tariff INTO STRICT version FROM webos_inference.public_billing_policy FOR SHARE;
    IF version IS NOT NULL AND NOT EXISTS (
        SELECT FROM webos_inference.meter_order WHERE request_id = NEW.id AND tariff = version
    ) THEN
        RAISE EXCEPTION 'Public inference billing configuration is incomplete' USING ERRCODE = 'P4808';
    END IF;
    RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER require_public_meter_order AFTER INSERT ON webos_inference.request
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION webos_inference.require_public_meter_order();
REVOKE ALL ON FUNCTION webos_inference.require_public_meter_order() FROM PUBLIC;
COMMIT;
