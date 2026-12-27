-- Apply after operator_assessment.sql, using the migration owner.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='30s';
INSERT INTO webos_management.am_permission(name) VALUES ('billing.review');
INSERT INTO webos_management.am_role_permission(role,permission) VALUES ('administrator','billing.review');

CREATE TABLE webos_management.billing_event (
    token uuid PRIMARY KEY,
    bill bigint NOT NULL REFERENCES webos_ledger.operations(seq),
    actor text NOT NULL,
    username text NOT NULL,
    action text NOT NULL CHECK (action IN ('dispute','uphold','reverse','highest_input_v1','waive_v1')),
    explanation text NOT NULL CHECK (length(btrim(explanation)) BETWEEN 8 AND 240),
    digest text NOT NULL CHECK (digest ~ '^[a-f0-9]{64}$'),
    recorded timestamptz NOT NULL DEFAULT clock_timestamp(),
    amount bigint NOT NULL CHECK (amount>=0),
    UNIQUE (bill,action)
);
CREATE UNIQUE INDEX billing_one_assessment ON webos_management.billing_event(bill)
    WHERE action IN ('highest_input_v1','waive_v1');
CREATE UNIQUE INDEX billing_one_resolution ON webos_management.billing_event(bill)
    WHERE action IN ('reverse','uphold');
REVOKE ALL ON webos_management.billing_event FROM PUBLIC,webos_live_management;

-- Reservations and postings are separate ledger entries. For a positive
-- assessment the posted entry is the canonical bill, linked to its reservation.
CREATE VIEW webos_management.billing_item AS
SELECT h.seq,h.subject,h.reference,h.amount,h.created_at,h.status,h.finished_at,
  CASE WHEN r.id IS NOT NULL OR h.reference LIKE 'inference-hold:%' THEN 'Inference'
       WHEN h.reference LIKE 'gpu:%' THEN 'Compute'
       WHEN h.reference LIKE 'checkpoint-move:%' THEN 'Checkpoint transfer'
       WHEN h.reference LIKE 'mail:%' THEN 'Mail'
       WHEN h.reference LIKE 'business-opening:%' THEN 'Business'
       WHEN h.reference LIKE 'renewal:%' THEN 'Renewal' ELSE 'Other' END service,
  r.id AS job,r.input_tokens,r.output_tokens,r.status AS execution,
  a.policy,a.cc,a.unknown_tokens,coalesce(a.review_required,false) late,
  rev.seq AS refunded, d.token AS dispute, decision.action AS resolution,
  d.token IS NOT NULL AND decision.token IS NULL AND rev.seq IS NULL AS contested,
  h.status='held' AND h.created_at <= extract(epoch FROM statement_timestamp())-1800 AS aged
FROM webos_ledger.operations h
LEFT JOIN webos_inference.request r ON (r.owner=h.subject OR r.owner IS NULL) AND r.id=CASE
  WHEN h.reference ~ '^(gpu|inference-hold):[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'
  THEN split_part(h.reference,':',2)::uuid END
LEFT JOIN webos_inference.assessed_usage a ON a.request_id=r.id
  AND ((a.cc=0 AND h.status='released') OR (a.cc>0 AND h.status='posted'))
LEFT JOIN webos_ledger.operations rev ON rev.reference='reversal:'||h.reference
  AND rev.related=h.reference AND rev.kind='reversal' AND rev.status='posted'
LEFT JOIN webos_management.billing_event d ON d.bill=h.seq AND d.action='dispute'
LEFT JOIN webos_management.billing_event decision ON decision.bill=h.seq AND decision.action IN ('reverse','uphold')
WHERE h.kind='hold';

REVOKE ALL ON webos_management.billing_item FROM PUBLIC,webos_live_management;

CREATE FUNCTION webos_management.billing_review(who text, session_id uuid, p jsonb)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE
  username_at_time text;
  reviewer boolean;
  treasury boolean;
  mine boolean := coalesce(p->>'scope','mine')='mine';
  method text := p->>'method';
  queue text := coalesce(p->>'queue','all');
  search text := btrim(coalesce(p->>'search',''));
  choice text := p->>'choice';
  reason text := btrim(p->>'reason');
  key_id uuid;
  old_event webos_management.billing_event%ROWTYPE;
  item webos_management.billing_item%ROWTYPE;
  data jsonb;
  history jsonb;
  proof jsonb;
  quote jsonb;
  checksum text;
  eligible boolean;
  allowed boolean;
  value bigint := 0;
BEGIN
  PERFORM pg_advisory_xact_lock(4820,0);
  SELECT a.username INTO username_at_time FROM webos_identity.account a
    JOIN webos_identity.registered_session s USING(subject)
    WHERE a.subject=who AND NOT a.disabled AND s.sid=session_id
      AND a.generation=s.account_generation AND s.deadline>extract(epoch FROM clock_timestamp())
    FOR SHARE OF a,s;
  IF NOT FOUND THEN RAISE insufficient_privilege; END IF;
  SELECT EXISTS(SELECT FROM webos_management.am_membership m
    JOIN webos_management.am_role_permission rp USING(role)
    WHERE m.subject=who AND rp.permission='billing.review') INTO reviewer;
  IF NOT mine AND NOT reviewer THEN RAISE insufficient_privilege; END IF;
  SELECT EXISTS(SELECT FROM webos_ledger.treasury WHERE operator=who) INTO treasury;
  IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR
     p-ARRAY['scope','method','queue','service','search','before','bill','choice','reason','token','digest']<>'{}'
     OR coalesce(p->>'scope','mine') NOT IN ('mine','review')
     OR length(search)>200 OR coalesce(p->>'before','0') !~ '^[0-9]{1,18}$'
     OR queue NOT IN ('all','attention','held','decisions','disputes','posted')
  THEN RAISE EXCEPTION 'Invalid review request'; END IF;

  IF method='list' THEN
    SELECT coalesce(jsonb_agg(to_jsonb(page) ORDER BY page.sort_key DESC),'[]') INTO data FROM (
      SELECT h.seq AS sort_key,h.seq::text AS bill,h.service,h.amount::text,h.status,h.created_at,
        h.policy,h.refunded IS NOT NULL AS refunded,h.contested,h.aged,h.late,h.resolution,
        CASE WHEN NOT mine THEN customer.username END AS customer
      FROM webos_management.billing_item h LEFT JOIN webos_identity.account customer ON customer.subject=h.subject
      WHERE (NOT mine OR h.subject=who) AND (p->>'before' IS NULL OR h.seq<(p->>'before')::bigint)
        AND (p->>'service' IS NULL OR h.service=p->>'service')
        AND (search='' OR h.reference=search OR h.seq::text=search OR h.job::text=search
          OR (NOT mine AND customer.username=search))
        AND CASE queue WHEN 'all' THEN true WHEN 'attention' THEN h.aged OR h.contested OR (h.late AND h.refunded IS NULL)
          WHEN 'held' THEN h.status='held' WHEN 'posted' THEN h.status='posted'
          WHEN 'disputes' THEN h.dispute IS NOT NULL
          ELSE h.policy IS NOT NULL OR h.resolution IS NOT NULL OR h.refunded IS NOT NULL END
      ORDER BY h.seq DESC LIMIT 26
    ) page;
    RETURN jsonb_build_object('items',data);
  END IF;

  IF coalesce(p->>'bill','') !~ '^[1-9][0-9]{0,17}$' THEN RAISE EXCEPTION 'Invalid bill'; END IF;
  SELECT * INTO item FROM webos_management.billing_item
    WHERE seq=(p->>'bill')::bigint AND (NOT mine OR subject=who);
  IF NOT FOUND THEN RAISE insufficient_privilege; END IF;
  allowed := NOT mine AND reviewer AND item.subject<>who AND NOT EXISTS (
    SELECT FROM webos_business.workspace w JOIN webos_business.ownership o USING(business)
    WHERE w.subject=item.subject AND o.owner=who AND o.until_at IS NULL);
  eligible := item.status='posted' AND item.refunded IS NULL AND item.resolution IS NULL;
  IF method='detail' THEN
    SELECT coalesce(jsonb_agg(jsonb_build_object('action',e.action,'time',e.recorded,
        'reason',e.explanation,'operator',CASE WHEN NOT mine THEN e.username END,
        'amount',e.amount::text) ORDER BY e.recorded),'[]')
    INTO history FROM webos_management.billing_event e
    JOIN webos_ledger.operations o ON o.seq=e.bill
    WHERE e.bill=item.seq OR (item.policy IS NOT NULL AND e.action IN ('waive_v1','highest_input_v1')
      AND o.reference='inference-hold:'||item.job AND o.subject=item.subject);
    proof := CASE item.service
      WHEN 'Inference' THEN jsonb_build_object('Input tokens',item.input_tokens,'Output tokens',item.output_tokens,
        'Execution',item.execution,'Unclassified input tokens',item.unknown_tokens,
        'Tariff',(SELECT tariff FROM webos_inference.meter_order WHERE request_id=item.job),
        'Unknown input CC per 1,000',(SELECT greatest(0,t.ram,t.disk,t.fresh+t.input_premium) FROM webos_inference.meter_order m JOIN webos_inference.token_rate t USING(tariff,worker_group) WHERE m.request_id=item.job AND item.policy='highest_input_v1'),
        'Diagnostic',(SELECT diag.reason FROM webos_inference.meter_diagnostic diag WHERE request_id=item.job ORDER BY recorded_at DESC LIMIT 1))
      WHEN 'Compute' THEN (SELECT jsonb_build_object('Job type',r.kind,'Payment',s.state)
        FROM webos_compute.request r LEFT JOIN webos_compute.payment s USING(id) WHERE 'gpu:'||r.id=item.reference)
      WHEN 'Checkpoint transfer' THEN (SELECT jsonb_build_object('Bytes',payload_bytes,'Transfer',status)
        FROM webos_inference.checkpoint_move WHERE 'checkpoint-move:'||job=item.reference)
      WHEN 'Mail' THEN (SELECT jsonb_build_object('Unit',unit,'Delivery',outcome)
        FROM webos_mail.billable_delivery WHERE reference=item.reference)
      WHEN 'Business' THEN (SELECT jsonb_build_object('Service',unit,'Wallet',bucket)
        FROM webos_business.service_charge WHERE reference=item.reference)
      WHEN 'Renewal' THEN jsonb_build_object('Service','Account renewal')
      ELSE '{}'::jsonb END;
    RETURN jsonb_build_object('bill',item.seq::text,'reference',item.reference,'service',item.service,
      'status',item.status,'amount',item.amount::text,'created_at',item.created_at,'finished_at',item.finished_at,
      'refunded',item.refunded IS NOT NULL,'policy',item.policy,'late',item.late,'aged',item.aged,
      'assessed',item.cc::text,'contested',item.contested,'resolution',item.resolution,
      'evidence',jsonb_strip_nulls(coalesce(proof,'{}')),'history',history,
      'customer',CASE WHEN NOT mine THEN (SELECT username FROM webos_identity.account WHERE subject=item.subject) END,
      'legacyOperator',CASE WHEN NOT mine AND item.policy IS NOT NULL AND NOT EXISTS (
        SELECT FROM webos_inference.meter_assessment a JOIN webos_management.billing_event e ON a.operation_id=e.token
          WHERE a.request_id=item.job) THEN (SELECT operator_name FROM webos_inference.meter_assessment WHERE request_id=item.job) END,
      'dispute',mine AND eligible AND item.dispute IS NULL,
      'reverse',allowed AND eligible AND treasury,
      'uphold',allowed AND eligible AND item.contested,
      'assess',allowed AND item.status='held' AND item.execution='generated' AND item.reference LIKE 'inference-hold:%'
        AND EXISTS(SELECT FROM webos_inference.meter_diagnostic diag WHERE request_id=item.job AND diag.reason='unclassified'));
  END IF;

  IF method IS NULL OR method NOT IN ('preview','confirm') OR choice IS NULL
      OR choice NOT IN ('dispute','reverse','uphold','highest_input_v1','waive_v1')
      OR jsonb_typeof(p->'reason') IS DISTINCT FROM 'string'
      OR length(reason) NOT BETWEEN 8 AND 240 OR reason ~ '[[:cntrl:]]'
      OR (p->>'token') IS NULL THEN RAISE EXCEPTION 'Invalid decision'; END IF;
  key_id := (p->>'token')::uuid;
  IF (choice='dispute' AND NOT mine) OR (choice<>'dispute' AND NOT allowed)
    OR (choice='reverse' AND NOT treasury) THEN RAISE insufficient_privilege; END IF;
  SELECT * INTO old_event FROM webos_management.billing_event WHERE token=key_id;
  IF FOUND THEN
    IF method='confirm' AND (old_event.actor,old_event.bill,old_event.action,old_event.explanation,old_event.digest)
        IS NOT DISTINCT FROM (who,item.seq,choice,reason,p->>'digest')
    THEN RETURN jsonb_build_object('saved',true); END IF;
    RAISE EXCEPTION 'Decision already used';
  END IF;
  IF choice IN ('highest_input_v1','waive_v1') THEN
    IF item.job IS NULL OR item.reference<>'inference-hold:'||item.job OR item.status<>'held'
       THEN RAISE EXCEPTION 'Not an open inference hold'; END IF;
    quote := webos_inference.preview_assessment(item.job,choice,reason);
    value := (quote->>'cc')::bigint;
  ELSE
    IF NOT eligible OR (choice='dispute' AND item.dispute IS NOT NULL) OR
       (choice='uphold' AND NOT item.contested) THEN RAISE EXCEPTION 'Not an open charge'; END IF;
    IF choice='reverse' THEN value := item.amount; END IF;
    quote := '{}'::jsonb;
  END IF;
  data := jsonb_build_object('bill',item.seq::text,'token',key_id,'choice',choice,'reason',reason,
    'amount',value::text,'original',item.amount::text,'returned',quote->>'returned',
    'rates',quote->'per_1000','counts',quote->'counts','tariff',quote->>'tariff');
  checksum := encode(sha256(convert_to(jsonb_build_array(who,item.reference,item.dispute,
    data,quote->>'digest')::text,'UTF8')),'hex');
  IF method='preview' THEN RETURN data||jsonb_build_object('digest',checksum); END IF;
  IF p->>'digest' IS DISTINCT FROM checksum THEN RAISE EXCEPTION 'Preview expired'; END IF;
  IF choice IN ('highest_input_v1','waive_v1') THEN
    PERFORM webos_inference.apply_assessment(item.job,choice,reason,quote->>'digest',key_id);
  ELSE
    PERFORM pg_advisory_xact_lock(4833,1);
    IF EXISTS(SELECT FROM webos_ledger.operations WHERE related=item.reference AND kind='reversal')
    THEN RAISE EXCEPTION 'Already reversed'; END IF;
    IF choice='reverse' THEN
      PERFORM webos_ledger.account_command(who,session_id,jsonb_build_object(
        'resource','ledger','operation','reverse','reference',item.reference),false);
    END IF;
  END IF;
  INSERT INTO webos_management.billing_event(token,bill,actor,username,action,explanation,digest,amount)
    VALUES(key_id,item.seq,who,username_at_time,choice,reason,checksum,value);
  RETURN jsonb_build_object('saved',true);
END $$;
REVOKE ALL ON FUNCTION webos_management.billing_review(text,uuid,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION webos_management.billing_review(text,uuid,jsonb) TO webos_live_management;
COMMIT;
