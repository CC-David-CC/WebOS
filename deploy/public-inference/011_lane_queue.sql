BEGIN;
CREATE TABLE webos_inference.lane_epoch (
    epoch uuid PRIMARY KEY,
    lease_until timestamptz NOT NULL,
    fenced boolean NOT NULL DEFAULT false
);
CREATE TABLE webos_inference.lane_ticket (
    seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id uuid UNIQUE NOT NULL,
    epoch uuid NOT NULL REFERENCES webos_inference.lane_epoch(epoch),
    owner_key bytea NOT NULL CHECK (octet_length(owner_key)=32),
    session_key bytea NOT NULL CHECK (octet_length(session_key)=32),
    turn_key bytea NOT NULL CHECK (octet_length(turn_key)=32),
    body_key bytea NOT NULL CHECK (octet_length(body_key)=32),
    native_binding bytea CHECK (octet_length(native_binding)=32),
    lane text NOT NULL CHECK (lane ~ '^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}$'),
    is_public boolean NOT NULL,
    admitted timestamptz NOT NULL,
    deadline timestamptz NOT NULL CHECK (deadline=admitted + interval '600 seconds'),
    request_id uuid UNIQUE,
    timeout_s integer CHECK (timeout_s > 0),
    authorized timestamptz CHECK (authorized < deadline),
    cancel_requested_at timestamptz CHECK (cancel_requested_at IS NULL OR authorized IS NOT NULL),
    state text NOT NULL CHECK (state IN (
        'waiting','claimed','dispatched','running','unknown',
        'done','failed','cancelled','expired','abandoned','tier_busy'
    )),
    CHECK (state <> 'tier_busy' OR (is_public AND authorized IS NULL)),
    CHECK (state NOT IN ('dispatched','running','unknown') OR request_id IS NOT NULL),
    CHECK (state <> 'running' OR authorized IS NOT NULL),
    CHECK ((request_id IS NULL) = (timeout_s IS NULL))
);
CREATE UNIQUE INDEX lane_one_execution ON webos_inference.lane_ticket(lane)
    WHERE state IN ('claimed','dispatched','running','unknown');
CREATE UNIQUE INDEX lane_once ON webos_inference.lane_ticket(owner_key, turn_key)
    WHERE state <> 'tier_busy';
CREATE INDEX lane_retries ON webos_inference.lane_ticket(owner_key, turn_key, seq DESC);
CREATE INDEX lane_fifo ON webos_inference.lane_ticket(lane, seq)
    WHERE state IN ('waiting','claimed','dispatched','running','unknown');
CREATE INDEX lane_last ON webos_inference.lane_ticket(lane, seq DESC);
CREATE INDEX lane_alive ON webos_inference.lane_epoch(lease_until) WHERE NOT fenced;
REVOKE ALL ON webos_inference.lane_epoch, webos_inference.lane_ticket FROM PUBLIC;
COMMIT;
