BEGIN;

-- Legacy products still call compute_charge with their existing 1 CC price.
ALTER TABLE webos_inference.request DROP CONSTRAINT request_cc_check,
    ADD CONSTRAINT request_cc_check CHECK (cc BETWEEN 0 AND 2400000);

-- Load a new immutable version before it may be quoted. Apply one reviewed
-- machine-readable rate card with load_tariff.psql, using the migration login.
CREATE TABLE webos_inference.token_rate (
    tariff text NOT NULL,
    worker_group text NOT NULL,
    ram integer NOT NULL CHECK (ram >= 0),
    disk integer NOT NULL CHECK (disk >= 0),
    fresh integer NOT NULL CHECK (fresh > 0),
    accepted integer NOT NULL CHECK (accepted > 0),
    input_premium integer NOT NULL CHECK (input_premium >= 0),
    output_premium integer NOT NULL CHECK (output_premium >= 0),
    PRIMARY KEY(tariff, worker_group),
    CHECK (ram <= disk AND disk <= fresh)
);
CREATE FUNCTION webos_inference.freeze_token_rate() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    RAISE EXCEPTION 'Issue a new tariff version to change a rate';
END $$;
CREATE TRIGGER immutable_rate BEFORE UPDATE OR DELETE ON webos_inference.token_rate
    FOR EACH ROW EXECUTE FUNCTION webos_inference.freeze_token_rate();

CREATE TABLE webos_inference.meter (
    request_id uuid PRIMARY KEY REFERENCES webos_inference.request(id),
    tariff text NOT NULL,
    max_input integer NOT NULL CHECK (max_input BETWEEN 0 AND 400000),
    max_output integer NOT NULL CHECK (max_output BETWEEN 1 AND 32768),
    ceiling integer NOT NULL CHECK (ceiling BETWEEN 1 AND 2400000),
    outcome text CHECK (outcome IN ('completed','cancelled','failed','interrupted','tier_busy')),
    receipt_group text,
    receipt_hash bytea CHECK (octet_length(receipt_hash) = 32),
    resident integer NOT NULL DEFAULT 0 CHECK (resident >= 0),
    host_ram integer NOT NULL DEFAULT 0 CHECK (host_ram >= 0),
    local_disk integer NOT NULL DEFAULT 0 CHECK (local_disk >= 0),
    evaluated integer NOT NULL DEFAULT 0 CHECK (evaluated >= 0),
    accepted integer NOT NULL DEFAULT 0 CHECK (accepted BETWEEN 0 AND 32768),
    UNIQUE (request_id,tariff),
    CHECK (resident::bigint + host_ram + local_disk + evaluated <= max_input AND accepted <= max_output),
    CHECK ((receipt_hash IS NULL) = (receipt_group IS NULL)),
    CHECK (receipt_hash IS NOT NULL OR resident::bigint + host_ram + local_disk + evaluated + accepted = 0),
    CHECK (outcome IS DISTINCT FROM 'completed' OR receipt_hash IS NOT NULL)
);
CREATE TABLE webos_inference.meter_group (
    request_id uuid NOT NULL,
    tariff text NOT NULL,
    worker_group text NOT NULL,
    PRIMARY KEY(request_id,worker_group),
    FOREIGN KEY(request_id,tariff) REFERENCES webos_inference.meter(request_id,tariff),
    FOREIGN KEY(tariff,worker_group) REFERENCES webos_inference.token_rate(tariff,worker_group)
);
ALTER TABLE webos_inference.meter ADD FOREIGN KEY(request_id,receipt_group)
    REFERENCES webos_inference.meter_group(request_id,worker_group);

CREATE FUNCTION webos_inference.reserve_meter(job uuid, version text, groups text[], inputs integer, outputs integer)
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

-- The gateway verifies the worker signature, request binding, cache provenance,
-- and the cancellation cutoff before presenting these final counters.
CREATE FUNCTION webos_inference.settle_meter(job uuid, terminal text, worker text, proof bytea,
    gpu integer, ram integer, disk integer, fresh integer, emitted integer)
RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
    r webos_inference.request%ROWTYPE;
    m webos_inference.meter%ROWTYPE;
    price bigint := 0;
    rate webos_inference.token_rate%ROWTYPE;
BEGIN
    SELECT * INTO STRICT r FROM webos_inference.request WHERE id=job FOR UPDATE;
    SELECT * INTO STRICT m FROM webos_inference.meter WHERE request_id=job FOR UPDATE;
    IF m.outcome IS NOT NULL THEN
        IF (m.outcome,m.receipt_group,m.receipt_hash,m.resident,m.host_ram,m.local_disk,m.evaluated,m.accepted)
          IS DISTINCT FROM (terminal,worker,proof,gpu,ram,disk,fresh,emitted) THEN
            RAISE EXCEPTION 'Conflicting usage receipt';
        END IF;
        RETURN r.cc;
    END IF;
    IF r.owner IS NULL OR r.status NOT IN ('running','generated') OR terminal IS NULL
       OR terminal NOT IN ('completed','cancelled','failed','interrupted','tier_busy')
       OR (terminal='completed') IS DISTINCT FROM (r.status='generated') THEN
        RAISE EXCEPTION 'Invalid settlement state';
    END IF;
    UPDATE webos_inference.meter SET outcome=terminal, receipt_group=worker, receipt_hash=proof, resident=gpu, host_ram=ram,
      local_disk=disk, evaluated=fresh, accepted=emitted WHERE request_id=job;
    IF worker IS NOT NULL THEN
        SELECT * INTO STRICT rate FROM webos_inference.token_rate WHERE tariff=m.tariff AND worker_group=worker;
        price := (ram::bigint*rate.ram + disk::bigint*rate.disk + fresh::bigint*(rate.fresh+rate.input_premium)
                  + emitted::bigint*(rate.accepted+rate.output_premium) + 999)/1000;
    END IF;
    IF price > m.ceiling OR (price > 0 AND terminal NOT IN ('completed','cancelled')) THEN
        RAISE EXCEPTION 'Invalid metered price';
    END IF;
    -- Both ledger operations share the existing ledger lock and transaction.
    -- Until commit, no other reservation can take the released balance.
    PERFORM webos_ledger.finish_charge('inference-hold:'||job::text,r.owner,'released');
    IF price > 0 THEN
        PERFORM webos_ledger.reserve_charge('gpu:'||job::text,r.owner,price,'Public inference measured use');
        PERFORM webos_ledger.finish_charge('gpu:'||job::text,r.owner,'posted');
    END IF;
    UPDATE webos_inference.request SET status=terminal, cc=price WHERE id=job;
    RETURN price::integer;
END $$;
REVOKE ALL ON FUNCTION webos_inference.settle_meter(uuid,text,text,bytea,integer,integer,integer,integer,integer) FROM PUBLIC;
COMMIT;
