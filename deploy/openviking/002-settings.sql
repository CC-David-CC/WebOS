BEGIN;
CREATE TABLE IF NOT EXISTS webos_assistant.settings (
    subject text PRIMARY KEY,
    revision bigint NOT NULL DEFAULT 1,
    profile jsonb NOT NULL,
    memories jsonb NOT NULL,
    skills jsonb NOT NULL,
    CHECK(jsonb_typeof(profile)='object' AND jsonb_typeof(memories)='array'
          AND jsonb_typeof(skills)='object')
);
GRANT SELECT, INSERT, UPDATE ON webos_assistant.settings TO :"chat_role";
COMMIT;
