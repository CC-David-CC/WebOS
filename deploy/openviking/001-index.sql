BEGIN;
CREATE SCHEMA IF NOT EXISTS webos_assistant;
CREATE TABLE IF NOT EXISTS webos_assistant.versions (
    uid text NOT NULL, scope text NOT NULL, version text PRIMARY KEY,
    state text NOT NULL CHECK(state IN ('building','ready','retired','deleting')),
    lease uuid NOT NULL DEFAULT gen_random_uuid(),
    expires timestamptz NOT NULL,
    blocks integer NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS versions_scope ON webos_assistant.versions(scope);
CREATE INDEX IF NOT EXISTS versions_expiry ON webos_assistant.versions(expires);
GRANT USAGE ON SCHEMA webos_assistant TO :"chat_role";
GRANT SELECT, INSERT, UPDATE, DELETE ON webos_assistant.versions TO :"chat_role";
COMMIT;
