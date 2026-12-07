BEGIN;

CREATE SCHEMA webos_inference;

CREATE TABLE webos_inference.api_key (
    id uuid PRIMARY KEY,
    owner text NOT NULL REFERENCES webos_identity.account(subject) ON DELETE CASCADE,
    label text NOT NULL,
    verifier bytea NOT NULL CHECK (octet_length(verifier) = 32),
    created_at timestamptz NOT NULL DEFAULT now(),
    revoked_at timestamptz
);

CREATE INDEX inference_key_owner ON webos_inference.api_key (owner, created_at DESC);

CREATE TABLE webos_inference.request (
    id uuid PRIMARY KEY,
    owner text REFERENCES webos_identity.account(subject) ON DELETE SET NULL,
    key_id uuid REFERENCES webos_inference.api_key(id) ON DELETE SET NULL,
    key_label text,
    model text NOT NULL,
    served_model text,
    retry_key text,
    fingerprint bytea,
    started_at timestamptz NOT NULL DEFAULT now(),
    status text NOT NULL CHECK (status IN
        ('running', 'generated', 'completed', 'failed', 'cancelled', 'interrupted', 'insufficient_cc', 'tier_busy')),
    messages jsonb,
    response jsonb,
    input_messages integer NOT NULL,
    input_chars integer NOT NULL,
    output_messages integer NOT NULL DEFAULT 0,
    output_chars integer NOT NULL DEFAULT 0,
    input_tokens integer,
    output_tokens integer,
    cc integer NOT NULL DEFAULT 0 CHECK (cc IN (0, 1)),
    CHECK (owner IS NOT NULL OR (messages IS NULL AND response IS NULL))
);

CREATE UNIQUE INDEX inference_retry ON webos_inference.request (key_id, retry_key);
CREATE INDEX inference_history ON webos_inference.request (owner, started_at DESC, id DESC);
CREATE INDEX inference_pending ON webos_inference.request (owner) WHERE status IN ('running','generated');

-- Preserve the ledger reference and usage totals when the account is deleted.
CREATE FUNCTION webos_inference.clear_closed_account() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    IF NEW.owner IS NULL AND OLD.owner IS NOT NULL THEN
        NEW.messages := NULL;
        NEW.response := NULL;
        NEW.key_label := NULL;
        NEW.retry_key := NULL;
        NEW.fingerprint := NULL;
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER clear_closed_account BEFORE UPDATE OF owner ON webos_inference.request
FOR EACH ROW EXECUTE FUNCTION webos_inference.clear_closed_account();

REVOKE ALL ON SCHEMA webos_inference FROM PUBLIC;
REVOKE ALL ON FUNCTION webos_inference.clear_closed_account() FROM PUBLIC;

COMMIT;
