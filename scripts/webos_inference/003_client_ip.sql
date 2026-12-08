BEGIN;
ALTER TABLE webos_inference.request ADD COLUMN client_ip inet;

CREATE OR REPLACE FUNCTION webos_inference.clear_closed_account() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    IF NEW.owner IS NULL AND OLD.owner IS NOT NULL THEN
        NEW.messages := NULL;
        NEW.response := NULL;
        NEW.key_label := NULL;
        NEW.retry_key := NULL;
        NEW.fingerprint := NULL;
        NEW.client_ip := NULL;
    END IF;
    RETURN NEW;
END $$;
COMMIT;
