-- Independent, opt-in LAN charges. A trusted coordinator quotes actual payload
-- bytes and calls finish only after verifying a destination acknowledgement.
BEGIN;

CREATE FUNCTION webos_inference.lan_cc_v1(payload_bytes bigint)
RETURNS bigint LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
    SELECT CASE WHEN payload_bytes BETWEEN 0 AND 68719476736
        THEN payload_bytes / 1048576 + (payload_bytes % 1048576 <> 0)::integer
    END
$$;

CREATE TABLE webos_inference.checkpoint_move (
    job uuid PRIMARY KEY,
    key_id uuid NOT NULL,
    owner text NOT NULL,
    source_host text NOT NULL CHECK (source_host <> ''),
    target_host text NOT NULL CHECK (target_host <> '' AND target_host <> source_host),
    checkpoint_sha bytea NOT NULL CHECK (octet_length(checkpoint_sha) = 32),
    payload_bytes bigint NOT NULL CHECK (payload_bytes BETWEEN 1 AND 68719476736),
    cc bigint GENERATED ALWAYS AS (webos_inference.lan_cc_v1(payload_bytes)) STORED,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    status text NOT NULL DEFAULT 'held' CHECK (status IN ('held','released','posted')),
    finished_at timestamptz,
    CHECK ((status = 'held') = (finished_at IS NULL))
);
CREATE INDEX checkpoint_move_pending ON webos_inference.checkpoint_move (started_at)
    WHERE status = 'held';

CREATE FUNCTION webos_inference.hold_move(
    move_id uuid, api_key_id uuid, actor text, src text, dst text, expected_sha bytea,
    payload bigint, approved_cc bigint
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
    item webos_inference.checkpoint_move%ROWTYPE;
BEGIN
    IF approved_cc IS NULL OR approved_cc <= 0 OR
       approved_cc IS DISTINCT FROM webos_inference.lan_cc_v1(payload) THEN
        RAISE EXCEPTION 'Invalid or changed transfer price';
    END IF;
    PERFORM 1 FROM webos_inference.api_key k JOIN webos_identity.account a ON a.subject=k.owner
       WHERE k.id=api_key_id AND k.owner=actor AND k.revoked_at IS NULL AND NOT a.disabled
       FOR SHARE OF k,a;
    IF NOT FOUND THEN RAISE EXCEPTION 'Invalid transfer owner'; END IF;
    INSERT INTO webos_inference.checkpoint_move(job,key_id,owner,source_host,target_host,checkpoint_sha,payload_bytes)
        VALUES(move_id,api_key_id,actor,src,dst,expected_sha,payload)
        ON CONFLICT(job) DO NOTHING RETURNING * INTO item;
    IF NOT FOUND THEN
        SELECT * INTO STRICT item FROM webos_inference.checkpoint_move WHERE job=move_id FOR UPDATE;
        IF (item.key_id,item.owner,item.source_host,item.target_host,item.checkpoint_sha,item.payload_bytes)
             IS DISTINCT FROM (api_key_id,actor,src,dst,expected_sha,payload) THEN
            RAISE EXCEPTION 'Conflicting transfer retry';
        END IF;
        RETURN item.status;
    END IF;
    PERFORM webos_ledger.reserve_charge('checkpoint-move:'||move_id::text,actor,item.cc,'Checkpoint LAN transfer');
    RETURN 'start';
END $$;

CREATE FUNCTION webos_inference.finish_move(
    move_id uuid, actor text, dst text, actual_sha bytea, actual_bytes bigint, verified boolean
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
    item webos_inference.checkpoint_move%ROWTYPE;
    result text;
BEGIN
    SELECT * INTO STRICT item FROM webos_inference.checkpoint_move WHERE job=move_id FOR UPDATE;
    IF item.owner IS DISTINCT FROM actor OR item.target_host IS DISTINCT FROM dst OR verified IS NULL THEN
        RAISE EXCEPTION 'Invalid transfer acknowledgement';
    END IF;
    IF verified AND (item.checkpoint_sha,item.payload_bytes) IS DISTINCT FROM (actual_sha,actual_bytes) THEN
        RAISE EXCEPTION 'Transfer proof mismatch';
    END IF;
    result := CASE WHEN verified THEN 'posted' ELSE 'released' END;
    IF item.status=result THEN RETURN result; END IF;
    IF item.status<>'held' THEN RAISE EXCEPTION 'Transfer is already closed'; END IF;
    PERFORM webos_ledger.finish_charge('checkpoint-move:'||move_id::text,actor,result);
    UPDATE webos_inference.checkpoint_move SET status=result,finished_at=clock_timestamp() WHERE job=move_id;
    RETURN result;
END $$;
REVOKE ALL ON webos_inference.checkpoint_move FROM PUBLIC;
REVOKE ALL ON FUNCTION webos_inference.hold_move(uuid,uuid,text,text,text,bytea,bigint,bigint) FROM PUBLIC;
REVOKE ALL ON FUNCTION webos_inference.finish_move(uuid,text,text,bytea,bigint,boolean) FROM PUBLIC;
COMMIT;
