BEGIN;
DROP INDEX webos_inference.inference_retry;
CREATE UNIQUE INDEX inference_retry ON webos_inference.request (key_id, retry_key) WHERE status <> 'tier_busy';
CREATE INDEX inference_retry_history ON webos_inference.request (key_id, retry_key, started_at DESC);
COMMIT;
