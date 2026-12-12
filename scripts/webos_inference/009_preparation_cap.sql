BEGIN;
ALTER TABLE webos_inference.meter_order
    ADD COLUMN prepare_cc integer CHECK (prepare_cc IS NULL OR (prepare_cc BETWEEN 1 AND 2400000 AND max_output=1));

CREATE OR REPLACE FUNCTION webos_inference.reserve_meter(job uuid, version text, groups text[], inputs integer, outputs integer)
RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
    r webos_inference.request%ROWTYPE;
    m webos_inference.meter%ROWTYPE;
    maximum bigint;
    eligible text[];
BEGIN
    SELECT * INTO STRICT r FROM webos_inference.request WHERE id=job FOR UPDATE;
    IF r.owner IS NULL OR r.status <> 'running' OR inputs IS NULL OR inputs NOT BETWEEN 0 AND 400000
       OR outputs IS NULL OR outputs NOT BETWEEN 1 AND 32768 OR inputs::bigint + outputs > 400000
       OR cardinality(groups) IS NULL OR cardinality(groups) NOT BETWEEN 1 AND 64 THEN
        RAISE EXCEPTION 'Invalid metered admission';
    END IF;
    SELECT array_agg(worker_group ORDER BY worker_group),
      max((inputs::bigint*(fresh+input_premium) + outputs::bigint*(accepted+output_premium) + 999)/1000)
      INTO eligible,maximum FROM webos_inference.token_rate WHERE tariff=version AND worker_group=ANY(groups);
    IF eligible IS NULL OR cardinality(eligible) <> cardinality(groups) OR maximum NOT BETWEEN 1 AND 2400000 THEN
        RAISE EXCEPTION 'Invalid price quote';
    END IF;
    -- Cap both the actual wallet hold and the final settlement ceiling.
    -- The worker verifies the available prefix at this price before GPU execution.
    maximum := least(maximum, coalesce((SELECT prepare_cc FROM webos_inference.meter_order
                                        WHERE request_id=job), maximum));
    SELECT * INTO m FROM webos_inference.meter WHERE request_id=job;
    IF FOUND THEN
        IF (m.tariff,m.max_input,m.max_output,m.ceiling) IS DISTINCT FROM (version,inputs,outputs,maximum)
           OR eligible <> ARRAY(SELECT worker_group FROM webos_inference.meter_group WHERE request_id=job ORDER BY worker_group)
        THEN RAISE EXCEPTION 'Conflicting price quote'; END IF;
        RETURN m.ceiling;
    END IF;
    IF NOT EXISTS(SELECT FROM webos_identity.account WHERE subject=r.owner AND NOT disabled FOR SHARE) THEN
        RAISE EXCEPTION 'Account unavailable' USING ERRCODE='P4804';
    END IF;
    PERFORM pg_advisory_xact_lock(4833,1);
    IF EXISTS(SELECT FROM webos_ledger.operations WHERE reference='gpu:'||job::text) THEN
        RAISE EXCEPTION 'Legacy charge already exists';
    END IF;
    PERFORM webos_ledger.reserve_charge('inference-hold:'||job::text,r.owner,maximum,'Public inference spending limit');
    INSERT INTO webos_inference.meter(request_id,tariff,max_input,max_output,ceiling)
      VALUES(job,version,inputs,outputs,maximum);
    INSERT INTO webos_inference.meter_group SELECT job,version,unnest(eligible);
    RETURN maximum::integer;
END $$;
REVOKE ALL ON FUNCTION webos_inference.reserve_meter(uuid,text,text[],integer,integer) FROM PUBLIC;

COMMIT;
