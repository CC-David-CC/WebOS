"""Local stdin fixture for refund_browser.py. For pg_virtualenv only."""
import json
import os
import sys
import psycopg
from psycopg.types.json import Jsonb

if not os.environ.get('PGPORT') or os.environ['PGPORT']=='5432' or os.environ.get('PGDATABASE')!='postgres':
    raise RuntimeError('Use the disposable PostgreSQL regression cluster')
with psycopg.connect(autocommit=True) as db:
    assert db.execute("select current_database(),current_setting('cluster_name')").fetchone()==('postgres','16/regress')
    db.execute("select webos_ledger.reserve_charge('gpu:fixture','meterqa',1000,'Test compute job')")
    db.execute("select webos_ledger.finish_charge('gpu:fixture','meterqa','posted')")
    print('ready',flush=True)
    for line in sys.stdin:
        user,op,args=json.loads(line)
        assert user in ('treasurer','meterqa')
        with db.transaction():
            if op=='billing-review':
                db.execute('SET LOCAL ROLE webos_live_management')
                q=db.execute("select webos_management.billing_review(%s,md5(%s)::uuid,%s)",
                             (user,user,Jsonb(args['review'])))
            else:
                assert op=='statement'
                q=db.execute("select webos_ledger.account_command(%s,md5(%s)::uuid,%s,false)",
                             (user,user,Jsonb(dict(args,operation=op))))
            response=q.fetchone()[0]
        print(json.dumps(response),flush=True)
