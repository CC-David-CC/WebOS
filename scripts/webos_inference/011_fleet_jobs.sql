-- Keep the transcript in request, so deleting it also deletes the recoverable answer.
BEGIN;
SET LOCAL lock_timeout='4s';
CREATE TABLE webos_inference.fleet_job (
    owner text NOT NULL REFERENCES webos_identity.account(subject) ON DELETE CASCADE,
    key_id uuid NOT NULL REFERENCES webos_inference.api_key(id) ON DELETE CASCADE,
    job uuid NOT NULL,
    parent uuid NOT NULL,
    anchor uuid NOT NULL,
    target text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('cpu','gpu','warm','btw')),
    created_at timestamptz NOT NULL DEFAULT now(),
    expires timestamptz NOT NULL,
    snapshot jsonb,
    cancelled boolean NOT NULL DEFAULT false,
    request_id uuid UNIQUE REFERENCES webos_inference.request(id),
    PRIMARY KEY (key_id,job),
    CHECK (job <> parent)
);
CREATE INDEX fleet_jobs_parent ON webos_inference.fleet_job(owner,parent,created_at DESC);
REVOKE ALL ON webos_inference.fleet_job FROM PUBLIC;
COMMIT;
