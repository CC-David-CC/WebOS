-- One-time upgrade after billing_review.sql. Keep original charges and full
-- reversals intact. Use a separate operation for each incremental refund.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='30s';
SELECT pg_advisory_xact_lock(4820,0);
SELECT pg_advisory_xact_lock(4833,1);

ALTER TABLE webos_ledger.operations
    DROP CONSTRAINT operations_kind_check,
    DROP CONSTRAINT operations_check3,
    DROP CONSTRAINT operations_related_key,
    ADD CONSTRAINT operations_kind_check CHECK
      (kind IN ('issue','grant','hold','reversal','retire','transfer','refund')),
    ADD CONSTRAINT operations_check3 CHECK
      ((kind IN ('reversal','refund')) = (related IS NOT NULL)),
    ADD CONSTRAINT positive_refund CHECK (kind<>'refund' OR (amount>0 AND transfer_fee=0));
CREATE UNIQUE INDEX one_full_reversal ON webos_ledger.operations(related) WHERE kind='reversal';
CREATE INDEX charge_corrections ON webos_ledger.operations(related) WHERE related IS NOT NULL;

ALTER TABLE webos_management.billing_event
    DROP CONSTRAINT billing_event_bill_action_key,
    DROP CONSTRAINT billing_event_action_check,
    ADD CONSTRAINT billing_event_action_check CHECK
      (action IN ('dispute','uphold','reverse','partial','highest_input_v1','waive_v1')),
    ADD COLUMN posting bigint UNIQUE REFERENCES webos_ledger.operations(seq),
    ADD CONSTRAINT partial_link CHECK (action<>'partial' OR (posting IS NOT NULL AND amount>0));
CREATE UNIQUE INDEX billing_unique_action ON webos_management.billing_event(bill,action)
    WHERE action<>'partial';

-- The legacy Ledger controller can only reverse an untouched charge. Both
-- controllers take the same ledger lock before reading the remaining credit.
CREATE FUNCTION webos_ledger.guard_correction() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,webos_ledger,pg_temp AS $$
DECLARE
    original operations%ROWTYPE;
    paid numeric;
BEGIN
    PERFORM pg_advisory_xact_lock(4833,1);
    SELECT * INTO STRICT original FROM operations WHERE reference=NEW.related
      AND kind='hold' AND status='posted' AND subject=NEW.subject FOR UPDATE;
    SELECT coalesce(sum(amount),0) INTO paid FROM operations WHERE related=NEW.related;
    IF NEW.amount+paid>original.amount OR (NEW.kind='reversal' AND paid>0) THEN
        RAISE EXCEPTION 'A refund already exists. Review the remaining charge in Account Management.'
            USING ERRCODE='P4801';
    END IF;
    RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION webos_ledger.guard_correction() FROM PUBLIC;
CREATE TRIGGER guard_correction BEFORE INSERT ON webos_ledger.operations
    FOR EACH ROW WHEN (NEW.kind IN ('refund','reversal')) EXECUTE FUNCTION webos_ledger.guard_correction();

-- Match the original trial-first spending policy in reverse. With mixed
-- funding the retained charge still consumes trial credits first.
CREATE FUNCTION webos_management.refund_plan(original bigint, requested bigint)
RETURNS TABLE(wallet_id text, bucket_name text, portion bigint)
LANGUAGE sql STABLE SET search_path=pg_catalog,pg_temp AS $$
    WITH outstanding AS (
        SELECT a.wallet,w.bucket,a.amount-coalesce((
            SELECT sum(m.amount) FROM webos_ledger.operations c
            JOIN webos_ledger.movements m ON m.operation=c.seq
            WHERE c.related=o.reference AND m.destination=a.wallet),0) AS left_cc
        FROM webos_ledger.operations o
        JOIN webos_ledger.allocations a ON a.operation=o.seq
        JOIN webos_ledger.wallet w ON w.id=a.wallet AND w.subject=o.subject
        WHERE o.seq=original AND o.status='posted' AND o.kind='hold'
    ), plan AS (
        SELECT wallet,bucket,least(left_cc,requested-coalesce(sum(left_cc) OVER (
            ORDER BY bucket='trial',wallet ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),0)) AS part
        FROM outstanding
    )
    SELECT wallet,bucket,part::bigint FROM plan WHERE part>0
$$;
REVOKE ALL ON FUNCTION webos_management.refund_plan(bigint,bigint) FROM PUBLIC;

-- Enforce totals and per-wallet bounds in the deferred ledger checks.
CREATE OR REPLACE FUNCTION webos_ledger.check_operation(op_id bigint) RETURNS void
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'webos_ledger', 'pg_temp'
    AS $$
DECLARE
    op operations%ROWTYPE;
    charged operations%ROWTYPE;
    legs bigint;
    treasury_legs bigint;
    moved numeric;
    valid boolean;
BEGIN
    SELECT * INTO op FROM operations WHERE seq=op_id;
    IF NOT FOUND THEN RETURN; END IF;
    SELECT count(*),count(*) FILTER (WHERE m.destination='treasury'),coalesce(sum(m.amount),0),coalesce(bool_and(CASE op.kind
        WHEN 'issue' THEN m.source IS NULL AND m.destination='treasury'
        WHEN 'grant' THEN m.source='treasury' AND dest.subject=op.subject
        WHEN 'transfer' THEN src.subject=op.subject AND src.bucket='regular' AND
            ((dest.bucket='regular' AND dest.subject<>op.subject AND m.amount=op.amount)
             OR (m.destination='treasury' AND m.amount=op.transfer_fee))
        WHEN 'hold' THEN src.subject=op.subject AND m.destination='treasury'
        WHEN 'refund' THEN m.source='treasury' AND dest.subject=op.subject
        WHEN 'reversal' THEN m.source='treasury' AND dest.subject=op.subject
        WHEN 'retire' THEN src.subject=op.subject AND src.bucket='trial' AND m.destination='treasury' END IS TRUE),true)
      INTO legs,treasury_legs,moved,valid FROM movements m LEFT JOIN wallet src ON src.id=m.source
      JOIN wallet dest ON dest.id=m.destination WHERE m.operation=op_id;
    IF NOT valid OR (op.kind IN ('issue','grant') AND (legs<>1 OR moved<>op.amount))
      OR (op.kind='transfer' AND (treasury_legs<>(CASE WHEN op.transfer_fee>0 THEN 1 ELSE 0 END)
          OR legs<>1+treasury_legs OR moved<>op.amount+op.transfer_fee))
      OR (op.kind='retire' AND (legs<>(CASE WHEN op.amount=0 THEN 0 ELSE 1 END) OR moved<>op.amount
          OR NOT EXISTS(SELECT FROM retired WHERE subject=op.subject)))
      OR (op.kind<>'hold' AND EXISTS(SELECT FROM allocations WHERE operation=op_id)) THEN
        RAISE EXCEPTION 'Inconsistent credit operation legs' USING ERRCODE='23514';
    END IF;
    IF op.kind='refund' THEN
        SELECT * INTO charged FROM operations WHERE reference=op.related;
        IF NOT FOUND OR charged.kind<>'hold' OR charged.status<>'posted'
          OR charged.subject IS DISTINCT FROM op.subject OR moved<>op.amount OR legs=0
          OR EXISTS(
              SELECT m.destination FROM operations c JOIN movements m ON m.operation=c.seq
              LEFT JOIN allocations a ON a.operation=charged.seq AND a.wallet=m.destination
              WHERE c.related=op.related GROUP BY m.destination
              HAVING sum(m.amount)>coalesce(max(a.amount),0))
        THEN RAISE EXCEPTION 'Refund exceeds original wallet funding' USING ERRCODE='23514'; END IF;
        RETURN;
    END IF;
    IF op.kind='hold' THEN
        IF op.amount<>(SELECT coalesce(sum(amount),0) FROM allocations WHERE operation=op_id)
          OR EXISTS(SELECT FROM allocations a JOIN wallet w ON w.id=a.wallet WHERE a.operation=op_id
                    AND w.subject IS DISTINCT FROM op.subject)
          OR (op.status<>'posted' AND legs<>0) THEN
            RAISE EXCEPTION 'Inconsistent credit hold' USING ERRCODE='23514';
        END IF;
        IF op.status<>'posted' THEN RETURN; END IF;
        charged=op;
    ELSIF op.kind='reversal' THEN
        SELECT * INTO charged FROM operations WHERE reference=op.related;
        IF NOT FOUND OR charged.kind<>'hold' OR charged.status<>'posted' OR charged.amount<>op.amount
          OR charged.subject IS DISTINCT FROM op.subject THEN
            RAISE EXCEPTION 'Inconsistent credit reversal' USING ERRCODE='23514';
        END IF;
    ELSE RETURN;
    END IF;
    IF EXISTS(
        WITH expected AS (SELECT wallet,amount FROM allocations WHERE operation=charged.seq),
        actual AS (SELECT CASE WHEN op.kind='hold' THEN source ELSE destination END AS wallet,amount
                     FROM movements WHERE operation=op_id)
        (TABLE expected EXCEPT ALL TABLE actual) UNION ALL (TABLE actual EXCEPT ALL TABLE expected)
    ) THEN RAISE EXCEPTION 'Credit legs differ from the original wallet allocation' USING ERRCODE='23514'; END IF;
END $$;

CREATE OR REPLACE FUNCTION webos_ledger.statement_with_transfer_fees(actor text, is_operator boolean, treasury_view boolean, page_limit integer, before_seq bigint, transfers boolean) RETURNS jsonb
    LANGUAGE plpgsql STABLE
    SET search_path TO 'pg_catalog', 'webos_ledger', 'pg_temp'
    AS $$
DECLARE
    balances jsonb;
    page jsonb;
    continuation bigint;
BEGIN
    IF treasury_view AND NOT is_operator THEN
        RAISE EXCEPTION 'Treasury permission is required.' USING ERRCODE='P4801';
    END IF;
    IF page_limit NOT BETWEEN 1 AND 200 OR before_seq NOT BETWEEN 1 AND 9007199254740991 THEN
        RAISE EXCEPTION 'Invalid statement page.' USING ERRCODE='P4801';
    END IF;
    SELECT jsonb_build_object('available',coalesce(sum(balance-held),0)::text,'balance',coalesce(sum(balance),0)::text,
        'held',coalesce(sum(held),0)::text,'trial',coalesce(sum(balance) FILTER(WHERE bucket='trial'),0)::text,
        'transferable',coalesce(sum(balance-held) FILTER(WHERE bucket='regular'),0)::text)
    INTO balances FROM wallets WHERE subject IS NOT DISTINCT FROM CASE WHEN treasury_view THEN NULL ELSE actor END;

    WITH visible AS (
        SELECT o AS op, o.seq, CASE WHEN treasury_view THEN
            (SELECT sum(CASE WHEN destination='treasury' THEN amount ELSE -amount END)
               FROM movements m WHERE m.operation=o.seq AND (m.source='treasury' OR m.destination='treasury'))
          WHEN sponsor.beneficiary=actor THEN 0
          ELSE CASE o.kind WHEN 'grant' THEN o.amount WHEN 'reversal' THEN o.amount WHEN 'refund' THEN o.amount WHEN 'retire' THEN -o.amount
            WHEN 'transfer' THEN CASE WHEN o.subject=actor THEN -o.amount-o.transfer_fee ELSE o.amount END
            WHEN 'hold' THEN CASE WHEN o.status='posted' THEN -o.amount ELSE 0 END ELSE 0 END END AS delta
        FROM operations o LEFT JOIN webos_business.sponsored_charge c ON c.reference=coalesce(o.related,o.reference)
        LEFT JOIN webos_business.service_sponsorship sponsor ON sponsor.id=c.sponsorship
        WHERE (before_seq IS NULL OR o.seq<before_seq) AND
          ((treasury_view AND EXISTS(SELECT FROM movements m WHERE m.operation=o.seq AND
               (m.source='treasury' OR m.destination='treasury')))
           OR (NOT treasury_view AND (o.subject=actor OR sponsor.beneficiary=actor OR (o.kind='transfer' AND EXISTS
               (SELECT FROM movements m WHERE m.operation=o.seq AND m.destination='regular:'||actor)))))
        ORDER BY o.seq DESC LIMIT page_limit+1
    ), ranked AS (SELECT *,row_number() OVER(ORDER BY seq DESC) AS position FROM visible)
    SELECT coalesce(jsonb_agg(receipt(op) || jsonb_build_object('delta',delta::text,
        'refundedAmount',CASE WHEN (op).kind='hold' THEN
            (SELECT sum(c.amount)::text FROM operations c WHERE c.related=(op).reference) END,
        'description',
        CASE WHEN (op).kind='transfer' AND treasury_view THEN 'Transfer fee received'
             WHEN (op).kind='transfer' THEN CASE WHEN delta<0 THEN 'Transfer sent' ELSE 'Transfer received' END
             ELSE (op).description END) ORDER BY seq DESC) FILTER(WHERE position<=page_limit),'[]'::jsonb),
        CASE WHEN count(*)>page_limit THEN max(seq) FILTER(WHERE position=page_limit) END
    INTO page,continuation FROM ranked;
    RETURN balances || jsonb_build_object('treasuryAllowed',is_operator,'entries',page,'nextBefore',continuation)
      || coalesce((SELECT jsonb_build_object('renewalSponsor',jsonb_build_object('id',s.id,
                    'payer',s.payer_name,'canCharge',webos_business.sponsor_can_charge(s,200)))
                   FROM webos_business.renewal_sponsor c JOIN webos_business.service_sponsorship s ON s.id=c.sponsorship
                   WHERE NOT treasury_view AND c.beneficiary=actor),'{}'::jsonb)
      || CASE WHEN treasury_view THEN '{"totalSupply":"9000000000000000000"}'::jsonb
              WHEN transfers THEN jsonb_build_object('transferMinimum','1','transferFee',transfer_price()::text) ELSE '{}'::jsonb END;
END $$;

CREATE OR REPLACE FUNCTION webos_invoice.refund_correction(reference text) RETURNS jsonb
    LANGUAGE plpgsql SECURITY DEFINER
    SET search_path TO 'pg_catalog'
    AS $$
DECLARE who text:=webos_invoice.refund_actor('read'); original webos_ledger.operations; reversal webos_ledger.operations;
    beneficiary text;
BEGIN
    SELECT * INTO original FROM webos_ledger.operations o
       WHERE (o.reference,o.kind,o.status)=(refund_correction.reference,'hold','posted');
    IF NOT FOUND THEN RAISE EXCEPTION 'Settled charge unavailable to this account' USING ERRCODE='42501'; END IF;
    SELECT s.beneficiary INTO beneficiary FROM webos_business.sponsored_charge c
       JOIN webos_business.service_sponsorship s ON s.id=c.sponsorship WHERE c.reference=original.reference;
    beneficiary:=coalesce(beneficiary,original.subject);
    IF NOT (webos_invoice.refund_rep(original.subject,who) OR webos_invoice.refund_rep(beneficiary,who)
          OR EXISTS(SELECT FROM webos_ledger.treasury WHERE operator=who)) THEN
        RAISE EXCEPTION 'Settled charge unavailable to this account' USING ERRCODE='42501'; END IF;
    SELECT * INTO reversal FROM webos_ledger.operations o
       WHERE (o.related,o.kind,o.status)=(original.reference,'reversal','posted');
    RETURN jsonb_build_object('original',webos_ledger.receipt(original),
       'originalFee',original.transfer_fee::text,'payer',webos_business.wallet_name(original.subject),
       'beneficiary',webos_business.wallet_name(beneficiary),
       'correction',CASE WHEN reversal.seq IS NOT NULL THEN webos_ledger.receipt(reversal) END,
       'refunds',(SELECT coalesce(jsonb_agg(webos_ledger.receipt(c) ORDER BY c.seq),'[]')
            FROM webos_ledger.operations c WHERE c.related=original.reference AND c.kind='refund'),
       'funding',(SELECT coalesce(jsonb_agg(jsonb_build_object('source',m.source,'bucket',w.bucket,'paid',m.amount::text,
                   'restored',coalesce((SELECT sum(x.amount) FROM webos_ledger.movements x
                       JOIN webos_ledger.operations c ON c.seq=x.operation
                       WHERE (c.related,x.source,x.destination)=(original.reference,'treasury',m.source)),0)::text)
                   ORDER BY m.source),'[]')
            FROM webos_ledger.movements m JOIN webos_ledger.wallet w ON w.id=m.source
            WHERE (m.operation,m.destination)=(original.seq,'treasury')));
END $$;

CREATE OR REPLACE VIEW webos_management.billing_item AS
SELECT h.seq,h.subject,h.reference,h.amount,h.created_at,h.status,h.finished_at,
  CASE WHEN r.id IS NOT NULL OR h.reference LIKE 'inference-hold:%' THEN 'Inference'
       WHEN h.reference LIKE 'gpu:%' THEN 'Compute'
       WHEN h.reference LIKE 'checkpoint-move:%' THEN 'Checkpoint transfer'
       WHEN h.reference LIKE 'mail:%' THEN 'Mail'
       WHEN h.reference LIKE 'business-opening:%' THEN 'Business'
       WHEN h.reference LIKE 'renewal:%' THEN 'Renewal' ELSE 'Other' END service,
  r.id AS job,r.input_tokens,r.output_tokens,r.status AS execution,
  a.policy,a.cc,a.unknown_tokens,coalesce(a.review_required,false) late,
  CASE WHEN credits.returned=h.amount THEN credits.last_id END AS refunded,
  d.token AS dispute, coalesce(decision.action,CASE WHEN credits.returned>0 THEN 'partial' END) AS resolution,
  d.token IS NOT NULL AND decision.token IS NULL AND coalesce(credits.returned,0)<h.amount
    AND NOT EXISTS (SELECT FROM webos_management.billing_event e
      WHERE e.bill=h.seq AND e.action='partial' AND e.recorded>=d.recorded) AS contested,
  h.status='held' AND h.created_at <= extract(epoch FROM statement_timestamp())-1800 AS aged,
  coalesce(credits.returned,0)::bigint AS returned_cc
FROM webos_ledger.operations h
LEFT JOIN webos_inference.request r ON (r.owner=h.subject OR r.owner IS NULL) AND r.id=CASE
  WHEN h.reference ~ '^(gpu|inference-hold):[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'
  THEN split_part(h.reference,':',2)::uuid END
LEFT JOIN webos_inference.assessed_usage a ON a.request_id=r.id
  AND ((a.cc=0 AND h.status='released') OR (a.cc>0 AND h.status='posted'))
LEFT JOIN (
    SELECT related,sum(amount) AS returned,max(seq) AS last_id FROM webos_ledger.operations
    WHERE related IS NOT NULL GROUP BY related
) credits ON credits.related=h.reference
LEFT JOIN webos_management.billing_event d ON d.bill=h.seq AND d.action='dispute'
LEFT JOIN webos_management.billing_event decision ON decision.bill=h.seq AND decision.action IN ('reverse','uphold')
WHERE h.kind='hold';

REVOKE ALL ON webos_management.billing_item FROM PUBLIC,webos_live_management;

CREATE OR REPLACE FUNCTION webos_management.billing_review(who text, session_id uuid, p jsonb)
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
  remaining bigint;
  posting_id bigint;
  wallets jsonb;
  now_s bigint;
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
     p-ARRAY['scope','method','queue','service','search','before','bill','choice','reason','token','digest','refundAmount']<>'{}'
     OR coalesce(p->>'scope','mine') NOT IN ('mine','review')
     OR length(search)>200 OR coalesce(p->>'before','0') !~ '^[0-9]{1,18}$'
     OR queue NOT IN ('all','attention','held','decisions','disputes','posted')
  THEN RAISE EXCEPTION 'Invalid review request'; END IF;

  IF method='list' THEN
    SELECT coalesce(jsonb_agg(to_jsonb(page) ORDER BY page.sort_key DESC),'[]') INTO data FROM (
      SELECT h.seq AS sort_key,h.seq::text AS bill,h.service,h.amount::text,h.status,h.created_at,
        h.policy,h.returned_cc::text AS "refundedAmount",
        (h.amount-h.returned_cc)::text AS net,h.refunded IS NOT NULL AS refunded,h.contested,h.aged,h.late,h.resolution,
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
  remaining := item.amount-item.returned_cc;
  eligible := item.status='posted' AND remaining>0 AND item.resolution IS DISTINCT FROM 'uphold';
  IF method='detail' THEN
    SELECT coalesce(jsonb_agg(jsonb_build_object('action',e.action,'time',e.recorded,
        'reason',e.explanation,'operator',CASE WHEN NOT mine THEN e.username END,
        'amount',e.amount::text,'posting',e.posting::text) ORDER BY e.recorded),'[]')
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
      'refundedAmount',item.returned_cc::text,'net',remaining::text,
      'refunded',item.refunded IS NOT NULL,'policy',item.policy,'late',item.late,'aged',item.aged,
      'assessed',item.cc::text,'contested',item.contested,'resolution',item.resolution,
      'evidence',jsonb_strip_nulls(coalesce(proof,'{}')),'history',history,
      'customer',CASE WHEN NOT mine THEN (SELECT username FROM webos_identity.account WHERE subject=item.subject) END,
      'legacyOperator',CASE WHEN NOT mine AND item.policy IS NOT NULL AND NOT EXISTS (
        SELECT FROM webos_inference.meter_assessment a JOIN webos_management.billing_event e ON a.operation_id=e.token
          WHERE a.request_id=item.job) THEN (SELECT operator_name FROM webos_inference.meter_assessment WHERE request_id=item.job) END,
      'dispute',mine AND eligible AND item.dispute IS NULL,
      'reverse',allowed AND eligible AND treasury,
      'partial',allowed AND eligible AND treasury AND remaining>1,
      'uphold',allowed AND eligible AND item.contested,
      'assess',allowed AND item.status='held' AND item.execution='generated' AND item.reference LIKE 'inference-hold:%'
        AND EXISTS(SELECT FROM webos_inference.meter_diagnostic diag WHERE request_id=item.job AND diag.reason='unclassified'));
  END IF;

  IF method IS NULL OR method NOT IN ('preview','confirm') OR choice IS NULL
      OR choice NOT IN ('dispute','reverse','partial','uphold','highest_input_v1','waive_v1')
      OR jsonb_typeof(p->'reason') IS DISTINCT FROM 'string'
      OR length(reason) NOT BETWEEN 8 AND 240 OR reason ~ '[[:cntrl:]]'
      OR (p->>'token') IS NULL THEN RAISE EXCEPTION 'Invalid decision'; END IF;
  key_id := (p->>'token')::uuid;
  IF (choice='dispute' AND NOT mine) OR (choice<>'dispute' AND NOT allowed)
    OR (choice IN ('reverse','partial') AND NOT treasury) THEN RAISE insufficient_privilege; END IF;
  IF choice='partial' THEN
    IF jsonb_typeof(p->'refundAmount') IS DISTINCT FROM 'string'
       OR p->>'refundAmount' !~ '^[1-9][0-9]{0,18}$'
    THEN RAISE EXCEPTION 'Enter a positive whole number of CC'; END IF;
    IF (p->>'refundAmount')::numeric>=item.amount THEN RAISE EXCEPTION 'Invalid refund amount'; END IF;
    value := (p->>'refundAmount')::bigint;
  ELSIF p ? 'refundAmount' THEN RAISE EXCEPTION 'Unexpected refund amount'; END IF;
  SELECT * INTO old_event FROM webos_management.billing_event WHERE token=key_id;
  IF FOUND THEN
    IF method='confirm' AND (choice<>'partial' OR old_event.amount=value)
       AND (old_event.actor,old_event.bill,old_event.action,old_event.explanation,old_event.digest)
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
    IF choice IN ('partial','reverse') THEN
      IF choice='reverse' THEN value := remaining;
      ELSIF value>=remaining THEN RAISE EXCEPTION 'Partial refund must be below remaining charge'; END IF;
      IF EXISTS(SELECT FROM webos_ledger.retired WHERE subject=item.subject)
        OR NOT EXISTS(SELECT FROM webos_ledger.wallets WHERE id='treasury' AND balance-held>=value)
      THEN RAISE EXCEPTION 'Unavailable payer or treasury'; END IF;
      SELECT jsonb_object_agg(bucket_name,portion::text) INTO wallets
        FROM webos_management.refund_plan(item.seq,value) HAVING sum(portion)=value;
      IF wallets IS NULL THEN RAISE EXCEPTION 'Original funding unavailable'; END IF;
    END IF;
    quote := '{}'::jsonb;
  END IF;
  data := jsonb_build_object('bill',item.seq::text,'token',key_id,'choice',choice,'reason',reason,
    'wallets',wallets,'refundedAmount',item.returned_cc::text,
    'net',CASE WHEN wallets IS NOT NULL THEN (remaining-value)::text END,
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
    IF (SELECT coalesce(sum(amount),0) FROM webos_ledger.operations WHERE related=item.reference)
        <>item.returned_cc THEN RAISE EXCEPTION 'Charge changed since preview'; END IF;
    IF choice='reverse' AND item.returned_cc=0 THEN
      PERFORM webos_ledger.account_command(who,session_id,jsonb_build_object(
        'resource','ledger','operation','reverse','reference',item.reference),false);
      SELECT seq INTO STRICT posting_id FROM webos_ledger.operations
        WHERE related=item.reference AND kind='reversal';
    ELSIF choice IN ('partial','reverse') THEN
      PERFORM FROM webos_ledger.treasury WHERE operator=who FOR SHARE;
      IF NOT FOUND THEN RAISE insufficient_privilege; END IF;
      IF EXISTS(SELECT FROM webos_ledger.retired WHERE subject=item.subject)
        OR NOT EXISTS(SELECT FROM webos_ledger.wallets WHERE id='treasury' AND balance-held>=value)
      THEN RAISE EXCEPTION 'Unavailable payer or treasury'; END IF;
      now_s := floor(extract(epoch FROM clock_timestamp()));
      INSERT INTO webos_ledger.operations(reference,subject,kind,amount,description,status,created_at,finished_at,related)
        VALUES('refund:'||item.seq||':'||key_id,item.subject,'refund',value,
          'Refund for bill #'||item.seq,'posted',now_s,now_s,item.reference)
        RETURNING seq INTO posting_id;
      INSERT INTO webos_ledger.movements(operation,source,destination,amount)
        SELECT posting_id,'treasury',wallet_id,portion FROM webos_management.refund_plan(item.seq,value)
        WHERE (wallets->>bucket_name)::bigint=portion;
    END IF;
  END IF;
  INSERT INTO webos_management.billing_event(token,bill,actor,username,action,explanation,digest,amount,posting)
    VALUES(key_id,item.seq,who,username_at_time,choice,reason,checksum,value,posting_id);
  RETURN jsonb_build_object('saved',true);
END $$;
REVOKE ALL ON FUNCTION webos_management.billing_review(text,uuid,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION webos_management.billing_review(text,uuid,jsonb) TO webos_live_management;
COMMIT;
