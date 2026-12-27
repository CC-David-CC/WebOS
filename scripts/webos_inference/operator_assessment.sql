-- Install as the owner of the public meter. No operator membership is granted here.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='30s';
DO $setup$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='webos_inference_assessor') THEN
        CREATE ROLE webos_inference_assessor NOLOGIN;
    ELSIF EXISTS (SELECT FROM pg_roles WHERE rolname='webos_inference_assessor' AND rolcanlogin) THEN
        RAISE EXCEPTION 'Assessor must be a group role';
    END IF;
END $setup$;
-- Older installations can lack these optional spending limits.
ALTER TABLE webos_inference.meter_order
    ADD COLUMN IF NOT EXISTS client_ceiling integer CHECK(client_ceiling BETWEEN 1 AND 2400000),
    ADD COLUMN IF NOT EXISTS requested_output integer CHECK(requested_output BETWEEN 1 AND max_output);
GRANT USAGE ON SCHEMA webos_inference TO webos_inference_assessor;

CREATE TABLE webos_inference.meter_assessment (
    request_id uuid PRIMARY KEY,
    operation_id uuid UNIQUE NOT NULL,
    diagnostic_reason text NOT NULL DEFAULT 'unclassified' CHECK (diagnostic_reason='unclassified'),
    diagnostic_hash bytea NOT NULL,
    operator_name name NOT NULL DEFAULT session_user,
    decided_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    justification text NOT NULL CHECK (length(btrim(justification)) BETWEEN 8 AND 240),
    policy text NOT NULL CHECK (policy IN ('highest_input_v1','waive_v1')),
    preview_digest text NOT NULL CHECK (preview_digest ~ '^[a-f0-9]{64}$'),
    cc integer NOT NULL CHECK (cc>=0 AND (policy <> 'waive_v1' OR cc=0)),
    FOREIGN KEY(request_id,diagnostic_reason,diagnostic_hash)
      REFERENCES webos_inference.meter_diagnostic(request_id,reason,receipt_hash)
);
REVOKE ALL ON webos_inference.meter_assessment FROM PUBLIC;
-- Keep the measured counters unchanged. Only a decision tied to this exact
-- request can substitute for the normal worker settlement proof.
ALTER TABLE webos_inference.meter
    ADD COLUMN assessment_request uuid REFERENCES webos_inference.meter_assessment(request_id),
    DROP CONSTRAINT meter_check2,
    DROP CONSTRAINT meter_check3,
    ADD CONSTRAINT meter_source CHECK (
      assessment_request IS NULL OR
      (assessment_request=request_id AND outcome IS NOT DISTINCT FROM 'completed' AND receipt_hash IS NULL)),
    ADD CONSTRAINT meter_counts_evidence CHECK (
      receipt_hash IS NOT NULL OR assessment_request IS NOT NULL OR
      resident::bigint+host_ram+local_disk+evaluated+accepted=0),
    ADD CONSTRAINT meter_completion_evidence CHECK (
      outcome IS DISTINCT FROM 'completed' OR receipt_hash IS NOT NULL OR assessment_request IS NOT NULL);

-- Existing diagnostics contain a digest of compact, sorted JSON. Recreate
-- ONLY the two object levels of a single-leg worker observation. Any omitted
-- fields or incompatible serialization must result in manual review.
CREATE FUNCTION webos_inference.single_leg_digest(job uuid, evidence jsonb) RETURNS bytea
LANGUAGE sql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
  SELECT sha256(convert_to('{' || string_agg(to_json(k)::text || ':' ||
    CASE WHEN k='counters' THEN
      (SELECT '{' || string_agg(to_json(field)::text || ':' || n::text, ',' ORDER BY field COLLATE "C") || '}'
       FROM jsonb_each(v) x(field,n))
    ELSE v::text END, ',' ORDER BY k COLLATE "C") || '}', 'UTF8'))
  FROM jsonb_each(evidence || jsonb_build_object('request',job)) f(k,v)
$$;

CREATE FUNCTION webos_inference.preview_assessment(job uuid, decision text, why text)
RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE
    x record;
    evidence jsonb;
    counts jsonb;
    amount bigint;
    highest bigint;
    quote jsonb;
BEGIN
    IF decision IS NULL OR decision NOT IN ('highest_input_v1','waive_v1')
       OR why IS NULL OR length(btrim(why)) NOT BETWEEN 8 AND 240 OR why ~ '[[:cntrl:]]'
    THEN RAISE EXCEPTION 'Choose a policy and provide an operator reason'; END IF;
    SELECT r.input_tokens,r.output_tokens,o.worker_slot,o.execution,o.tariff,o.worker_group,
           m.max_input,m.max_output,m.ceiling,o.client_ceiling,h.seq,h.amount,
           d.evidence,d.receipt_hash,t.ram,t.disk,t.fresh,t.input_premium,t.accepted,t.output_premium
    INTO STRICT x
    FROM webos_inference.request r
    JOIN webos_inference.meter_order o ON o.request_id=r.id
    JOIN webos_inference.meter m USING(request_id,tariff)
    JOIN webos_inference.meter_group g ON g.request_id=r.id AND g.worker_group=o.worker_group
    JOIN webos_inference.token_rate t ON t.tariff=o.tariff AND t.worker_group=o.worker_group
    JOIN webos_inference.meter_diagnostic d ON d.request_id=r.id
    JOIN webos_ledger.operations h ON h.reference='inference-hold:'||r.id AND h.subject=r.owner
    WHERE r.id=job AND r.status='generated' AND r.cc=0 AND o.terminal='completed'
      AND o.settled_at IS NULL AND o.receipt IS NULL AND m.outcome IS NULL AND m.receipt_hash IS NULL
      AND h.kind='hold' AND h.status='held' AND h.amount=m.ceiling AND h.transfer_fee=0
      AND o.execution IS NOT NULL AND d.reason='unclassified'
      AND NOT EXISTS (SELECT FROM webos_inference.meter_diagnostic other WHERE other.request_id=job
          AND (other.reason,other.receipt_hash)<>(d.reason,d.receipt_hash))
      AND NOT EXISTS (SELECT FROM webos_ledger.operations p WHERE p.reference='gpu:'||job);
    evidence := x.evidence;
    counts := evidence->'counters';
    IF (evidence @> jsonb_build_object('execution',x.execution,'slot',x.worker_slot,'single_leg',true)
        AND evidence->>'outcome' IN ('stop','length','tool_calls')
        AND NOT evidence ? 'execution_retired'
        AND coalesce(evidence->'final_counts','true'::jsonb)='true'::jsonb
        AND jsonb_typeof(evidence->'native_instance')='string'
        AND length(evidence->>'native_instance') BETWEEN 1 AND 128
        AND jsonb_typeof(evidence->'native_request')='string'
        AND length(evidence->>'native_request') BETWEEN 1 AND 128
        AND webos_inference.single_leg_digest(job,evidence)=x.receipt_hash
        AND counts ?& ARRAY['resident','host_ram','local_disk','evaluated','unknown','accepted']
        AND (SELECT count(*)=6 AND bool_and(jsonb_typeof(n)='number' AND n::text ~ '^[0-9]{1,6}$')
             FROM jsonb_each(counts) kv(k,n))) IS NOT TRUE
    THEN RAISE EXCEPTION 'Not a complete, verified single-leg diagnostic'; END IF;
    IF ((counts->>'unknown')::int>0 AND x.input_tokens<=x.max_input AND x.output_tokens<=x.max_output
        AND (counts->>'accepted')::int=x.output_tokens
        AND (SELECT sum(n::int) FROM jsonb_each_text(counts) kv(k,n) WHERE k<>'accepted')=x.input_tokens)
       IS NOT TRUE THEN RAISE EXCEPTION 'Counts disagree with completion or grant'; END IF;
    highest := greatest(0,x.ram,x.disk,x.fresh+x.input_premium);
    amount := CASE WHEN decision='waive_v1' THEN 0 ELSE (
      (counts->>'host_ram')::bigint*x.ram + (counts->>'local_disk')::bigint*x.disk +
      (counts->>'evaluated')::bigint*(x.fresh+x.input_premium) + (counts->>'unknown')::bigint*highest +
      (counts->>'accepted')::bigint*(x.accepted+x.output_premium)+999)/1000 END;
    IF amount<0 OR amount>least(x.ceiling,x.client_ceiling,x.amount)
    THEN RAISE EXCEPTION 'Assessment exceeds spending limit'; END IF;
    quote := jsonb_build_object('request',job,'operator',session_user,'policy',decision,'reason',why,
       'diagnostic',encode(x.receipt_hash,'hex'),'counts',counts,'tariff',x.tariff,'worker',x.worker_group,
       'hold',x.seq,'reserved',x.amount,'client_ceiling',x.client_ceiling,'cc',amount,'returned',x.amount-amount,
       'per_1000',jsonb_build_object('host_ram',x.ram,'local_disk',x.disk,'evaluated',x.fresh+x.input_premium,
       'accepted',x.accepted+x.output_premium,'unknown',CASE WHEN decision='waive_v1' THEN 0 ELSE highest END));
    RETURN quote || jsonb_build_object('digest',encode(sha256(convert_to(quote::text,'UTF8')),'hex'));
END $$;

CREATE FUNCTION webos_inference.apply_assessment(job uuid, decision text, why text, digest text, op uuid)
RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE
    actor text;
    prior webos_inference.meter_assessment%ROWTYPE;
    quote jsonb;
    counts jsonb;
    amount integer;
BEGIN
    SELECT owner INTO STRICT actor FROM webos_inference.request WHERE id=job FOR UPDATE;
    PERFORM FROM webos_inference.meter_order WHERE request_id=job FOR UPDATE;
    PERFORM FROM webos_inference.meter WHERE request_id=job FOR UPDATE;
    SELECT * INTO prior FROM webos_inference.meter_assessment WHERE request_id=job;
    IF FOUND THEN
        IF (prior.operation_id,prior.operator_name,prior.preview_digest,prior.policy,prior.justification)
           IS DISTINCT FROM (op,session_user,digest,decision,why)
        THEN RAISE EXCEPTION 'Already assessed with a different decision'; END IF;
        RETURN prior.cc;
    END IF;
    PERFORM pg_advisory_xact_lock(4833,1);
    quote := webos_inference.preview_assessment(job,decision,why);
    IF digest IS DISTINCT FROM quote->>'digest' THEN RAISE EXCEPTION 'Stale preview'; END IF;
    amount := (quote->>'cc')::int;
    counts := quote->'counts';
    INSERT INTO webos_inference.meter_assessment
      (request_id,operation_id,diagnostic_hash,justification,policy,preview_digest,cc)
    VALUES(job,op,decode(quote->>'diagnostic','hex'),why,decision,digest,amount);
    UPDATE webos_inference.meter SET outcome='completed',assessment_request=job,
      resident=(counts->>'resident')::int,host_ram=(counts->>'host_ram')::int,
      local_disk=(counts->>'local_disk')::int,evaluated=(counts->>'evaluated')::int,
      accepted=(counts->>'accepted')::int WHERE request_id=job;
    PERFORM webos_ledger.finish_charge('inference-hold:'||job,actor,'released');
    IF amount>0 THEN
        PERFORM webos_ledger.reserve_charge('gpu:'||job,actor,amount,'Operator assessment of inference usage');
        PERFORM webos_ledger.finish_charge('gpu:'||job,actor,'posted');
    END IF;
    UPDATE webos_inference.request SET status='completed',cc=amount WHERE id=job;
    UPDATE webos_inference.meter_order SET settled_at=clock_timestamp() WHERE request_id=job;
    RETURN amount;
END $$;

-- A later authenticated receipt is preserved on the order. Keep the original
-- assessment in the totals and surface the new evidence for review.
CREATE VIEW webos_inference.assessed_usage AS
SELECT a.request_id, a.policy, a.cc,
       (d.evidence->'counters'->>'unknown')::integer AS unknown_tokens,
       (o.receipt_hash IS NOT NULL OR EXISTS (
          SELECT FROM webos_inference.meter_diagnostic extra WHERE extra.request_id=a.request_id
          AND (extra.reason,extra.receipt_hash)<>(a.diagnostic_reason,a.diagnostic_hash))) AS review_required
FROM webos_inference.meter_assessment a
JOIN webos_inference.meter_order o USING(request_id)
JOIN webos_inference.meter_diagnostic d ON (d.request_id,d.reason,d.receipt_hash)=
      (a.request_id,a.diagnostic_reason,a.diagnostic_hash);
REVOKE ALL ON FUNCTION webos_inference.single_leg_digest(uuid,jsonb),
    webos_inference.preview_assessment(uuid,text,text),
    webos_inference.apply_assessment(uuid,text,text,text,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION webos_inference.preview_assessment(uuid,text,text),
    webos_inference.apply_assessment(uuid,text,text,text,uuid) TO webos_inference_assessor;
GRANT SELECT ON webos_inference.assessed_usage,webos_inference.meter_assessment TO webos_inference_assessor;
COMMIT;
