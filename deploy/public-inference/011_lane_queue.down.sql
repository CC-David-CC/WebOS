BEGIN;
LOCK TABLE webos_inference.lane_ticket IN ACCESS EXCLUSIVE MODE;
DO $$
BEGIN
    IF EXISTS (SELECT FROM webos_inference.lane_ticket
               WHERE state IN ('waiting','claimed','dispatched','running','unknown')) THEN
        RAISE EXCEPTION 'Drain and reconcile lane tickets before rollback';
    END IF;
END $$;
DROP TABLE webos_inference.lane_ticket, webos_inference.lane_epoch;
COMMIT;
