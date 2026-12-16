BEGIN;
CREATE TABLE IF NOT EXISTS webos_assistant.chat_context (
    subject text NOT NULL, app text NOT NULL CHECK(app IN ('ai-chat','open-webui')),
    thread uuid NOT NULL, preferences boolean NOT NULL, search boolean NOT NULL,
    PRIMARY KEY(subject,app,thread)
);
GRANT USAGE ON SCHEMA webos_assistant TO :"chat_role";
GRANT SELECT, INSERT, UPDATE ON webos_assistant.chat_context TO :"chat_role";
COMMIT;
