BEGIN;
CREATE TABLE IF NOT EXISTS webos_assistant.browser_tools (
    subject text NOT NULL, app text NOT NULL CHECK(app IN ('ai-chat','open-webui')),
    thread uuid NOT NULL, calculator boolean NOT NULL, applications boolean NOT NULL,
    revision uuid NOT NULL DEFAULT gen_random_uuid(),
    PRIMARY KEY(subject,app,thread)
);
GRANT SELECT, INSERT, UPDATE ON webos_assistant.browser_tools TO :"chat_role";
COMMIT;
