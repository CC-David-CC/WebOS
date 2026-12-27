-- One local peer login, with no access to customer rows or financial functions.
BEGIN;
CREATE ROLE webos_billing_alert LOGIN NOINHERIT CONNECTION LIMIT 2;
DO $$ BEGIN EXECUTE format('GRANT CONNECT ON DATABASE %I TO webos_billing_alert',current_database()); END $$;
GRANT USAGE ON SCHEMA webos_management TO webos_billing_alert;
CREATE FUNCTION webos_management.billing_alert_counts()
RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
  SELECT jsonb_build_object('aged',count(*) FILTER(WHERE aged),
    'disputed',count(*) FILTER(WHERE contested),'late',count(*) FILTER(WHERE late AND refunded IS NULL),
    'fingerprint',md5(string_agg(seq::text||aged::text||contested::text||late::text,',' ORDER BY seq)))
  FROM webos_management.billing_item WHERE aged OR contested OR (late AND refunded IS NULL)
$$;
REVOKE ALL ON FUNCTION webos_management.billing_alert_counts() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION webos_management.billing_alert_counts() TO webos_billing_alert;
COMMIT;
