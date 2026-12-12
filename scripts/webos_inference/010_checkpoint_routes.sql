-- Only transfer receipts can authorize remote reads. The checkpoint itself
-- stays on the machines. A route is a pointer to a single file generation.
BEGIN;
CREATE TABLE webos_inference.checkpoint_route (
    job uuid PRIMARY KEY REFERENCES webos_inference.checkpoint_move(job),
    thread uuid NOT NULL, turn uuid NOT NULL,
    source_slot text NOT NULL, source_version text NOT NULL,
    receiver text NOT NULL, profile text NOT NULL CHECK (profile IN ('cuda','p4')),
    tokens integer NOT NULL CHECK (tokens BETWEEN 4 AND 321024),
    proof text NOT NULL CHECK (proof ~ '^[a-f0-9]{64}$'),
    version text,
    retired boolean NOT NULL DEFAULT false
);
CREATE INDEX checkpoint_route_live ON webos_inference.checkpoint_route(thread,turn)
    WHERE NOT retired;
CREATE INDEX checkpoint_move_account ON webos_inference.checkpoint_move(owner,started_at DESC);
REVOKE ALL ON webos_inference.checkpoint_route FROM PUBLIC;
COMMIT;
