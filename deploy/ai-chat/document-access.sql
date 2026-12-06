-- Apply on the isolated AI Chat PostgreSQL cluster with psql -v chat_role=...
BEGIN;
CREATE SCHEMA IF NOT EXISTS webos_chat_files;
CREATE TABLE IF NOT EXISTS webos_chat_files.file_grant (
    owner text NOT NULL, thread text NOT NULL, file_id uuid NOT NULL,
    path text NOT NULL, mode text NOT NULL CHECK (mode IN ('off','read','edit')),
    revision text NOT NULL, digest text NOT NULL, permission_id uuid NOT NULL DEFAULT gen_random_uuid(),
    created_here boolean NOT NULL DEFAULT false,
    PRIMARY KEY (owner, thread, file_id), UNIQUE(owner, thread, path)
);
CREATE TABLE IF NOT EXISTS webos_chat_files.saved_reply (
    owner text NOT NULL, thread uuid NOT NULL, turn uuid NOT NULL,
    file_id uuid NOT NULL, path text NOT NULL, revision text NOT NULL,
    PRIMARY KEY (owner,thread,turn)
);
GRANT USAGE ON SCHEMA webos_chat_files TO :"chat_role";
GRANT SELECT, INSERT, UPDATE, DELETE ON webos_chat_files.file_grant TO :"chat_role";
GRANT SELECT, INSERT ON webos_chat_files.saved_reply TO :"chat_role";
COMMIT;
