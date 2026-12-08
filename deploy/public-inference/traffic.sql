-- Run with psql against webos_live. Uses request metadata only.
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL TIME ZONE 'America/New_York';

SELECT now() AS snapshot_time;

WITH windows(label, since) AS (
    VALUES ('Last hour', now() - interval '1 hour'),
           ('Last 24 hours', now() - interval '24 hours'),
           ('All retained', '-infinity'::timestamptz)
), requests AS (
    SELECT 'Public API' AS source, started_at AS submitted, owner,
           status = 'completed' AS completed, status = 'running' AS running, cc
    FROM webos_inference.request
    UNION ALL
    SELECT 'WebOS AI Chat', r.submitted_at, r.owner, e.outcome = 'done',
           e.outcome = 'running', CASE WHEN p.state = 'charged' THEN p.price ELSE 0 END
    FROM webos_compute.request r
    JOIN webos_compute.execution e USING (id)
    JOIN webos_compute.payment p USING (id)
    WHERE r.kind = 'ai-chat'
)
SELECT w.label, s.source, count(r.submitted) AS recorded_requests,
       count(*) FILTER (WHERE r.completed) AS completed,
       count(*) FILTER (WHERE r.running) AS running,
       count(DISTINCT r.owner) AS accounts, coalesce(sum(r.cc), 0) AS cc
FROM windows w CROSS JOIN (VALUES ('Public API'), ('WebOS AI Chat')) s(source)
LEFT JOIN requests r ON r.source = s.source AND r.submitted >= w.since
GROUP BY w.since, w.label, s.source
ORDER BY w.since DESC, s.source;

SELECT coalesce(served_model, '(none)') AS served_tier, model AS requested_tier,
       status, count(*) AS requests
FROM webos_inference.request
WHERE started_at >= now() - interval '24 hours'
GROUP BY served_model, model, status
ORDER BY model, served_model, status;

SELECT count(DISTINCT client_ip) AS known_client_ips,
       count(*) FILTER (WHERE client_ip IS NULL) AS requests_without_ip
FROM webos_inference.request
WHERE started_at >= now() - interval '1 hour';

SELECT coalesce(host(client_ip), '(unknown)') AS client_ip, count(*) AS admitted_requests,
       count(*) FILTER (WHERE status = 'completed') AS completed
FROM webos_inference.request
WHERE started_at >= now() - interval '1 hour'
GROUP BY client_ip
ORDER BY admitted_requests DESC, client_ip;

COMMIT;
