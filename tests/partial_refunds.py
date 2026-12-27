"""Run after the synthetic billing_review.py fixture, never on a live ledger."""
import time

assert os.environ['TEST_INFERENCE_SERVICE'] == 'billingtest' and os.environ['PGPORT'] != '5432'
sql("update webos_identity.account set generation=generation-1 where subject='meterqa' returning subject")
sql("insert into webos_management.am_membership values('reviewer','administrator') returning role")


def wallets():
    return {row['bucket']: row['balance'] for row in db_rows(
        "select bucket,balance from webos_ledger.wallets where subject='meterqa' or bucket='treasury'")}


def db_rows(query, *parameters):
    with store.connect() as db:
        return db.execute(query, parameters).fetchall()


def charge(ref, amount, payer='meterqa'):
    sql("select webos_ledger.reserve_charge(%s,%s,%s,'Synthetic service')",ref,payer,amount)
    sql("select webos_ledger.finish_charge(%s,%s,'posted')",ref,payer)
    return call('reviewer','list',search=ref)['items'][0]['bill']


def details():
    return call('meterqa','detail',scope='mine',bill=bill)


def quote(amount):
    f=dict(bill=bill, reason='Synthetic refund review',token=str(uuid4()), choice='partial',refundAmount=amount)
    return f | dict(digest=call('treasurer','preview',**f)['digest'])


def legacy_reversal(ref):
    return sql("""select webos_ledger.account_command('treasurer',md5('treasurer')::uuid,
      jsonb_build_object('resource','ledger','operation','reverse','reference',%s::text),false)""",ref)


def assert_blocked(ref):
    try:
        legacy_reversal(ref)
    except psycopg.Error as error:
        assert error.sqlstate=='P4801',error
    else:
        raise AssertionError('legacy reversal refunded a partially refunded charge')


def race(fields):
    barrier = Barrier(len(fields))
    def run(f):
        barrier.wait(timeout=5)
        try:
            return call('treasurer','confirm',**f)['saved']
        except psycopg.Error as error:
            assert error.sqlstate=='P0001',error
            return False
    with ThreadPoolExecutor(max_workers=len(fields)) as pool:
        return sorted(pool.map(run,fields))


ref='gpu:'+str(uuid4())
before=wallets()
bill=charge(ref,1000)
original=details()
assert original['net']=='1000' and original['refundedAmount']=='0'
args=dict(bill=bill,reason='Synthetic refund review',token=str(uuid4()),choice='partial')
denied('reviewer','preview',refundAmount='200',**args)
denied('meterqa','preview',scope='mine',refundAmount='200',**args)
for bad in [0,5,False,None,'','0','01','-1','2.0','1e2','1000','1001','9999999999999999999']:
    denied('treasurer','preview',refundAmount=bad,**args)
confirm('meterqa','dispute',bill,'mine')
first=quote('200')
stale=quote('150')
denied('treasurer','confirm',**(first|dict(refundAmount='201')))
assert race([first,first])==[True,True]
denied('treasurer','confirm',**(first|dict(refundAmount='201')))
denied('treasurer','confirm',**stale)
assert_blocked(ref)
assert details()['net']=='800' and not details()['contested']
assert race([quote('150'),quote('150')])==[False,True]
detail=details()
assert (detail['net'],detail['refundedAmount'],detail['amount'])==('650','350','1000')
assert not detail['refunded'] and detail['resolution']=='partial'
assert len({e['posting'] for e in detail['history'] if e['action']=='partial'})==2
assert wallets()['trial']==before['trial']-650
denied('treasurer','preview',refundAmount='651',**args)
assert confirm('treasurer','reverse',bill)['amount']=='650'
assert details()['refunded'] and details()['net']=='0' and wallets()==before
assert_blocked(ref)
denied('treasurer','preview',refundAmount='1',**args)
denied('treasurer','preview',choice='reverse',bill=bill,token=str(uuid4()),reason='No more credits')
for person,treasury,direction in [('meterqa',False,1),('treasurer',True,-1)]:
    statement=sql("select webos_ledger.statement(%s,%s,%s,100,null,false) result",person,treasury,treasury)['result']
    postings=[r for r in statement['entries'] if r.get('related')==ref]
    assert len(postings)==3 and sum(int(r['delta']) for r in postings)==direction*1000
    assert next(r for r in statement['entries'] if r['reference']==ref)['refundedAmount']=='1000'
print('PASS 1000 - 200 - 150 - 650, retries, races, stale and unauthorized requests, Treasury and payer statements')

# Fund a regular wallet and spend all except 700 trial credits before a mixed bill.
sql("insert into webos_ledger.wallet values ('regular:meterqa','meterqa','regular') returning id")
sql("""with credit as (insert into webos_ledger.operations(reference,subject,kind,amount,description,status,created_at,finished_at)
    values('grant:qa','meterqa','grant',1000,'Fixture','posted',1,1) returning seq)
    insert into webos_ledger.movements(operation,source,destination,amount)
    select seq,'treasury','regular:meterqa',1000 from credit returning operation""")
charge('gpu:'+str(uuid4()),int(wallets()['trial'])-700)
before=wallets()
bill=charge('mail:'+str(uuid4()),1000)
q=confirm('treasurer','partial',bill,refundAmount='200')
assert q['wallets']=={'regular':'200'}
q=confirm('treasurer','partial',bill,refundAmount='150')
assert q['wallets']=={'regular':'100','trial':'50'} and q['net']=='650'
assert wallets()['regular']==before['regular'] and wallets()['trial']==50
assert confirm('treasurer','reverse',bill)['wallets']=={'trial':'650'}
assert wallets()==before
bill=charge('renewal:'+str(uuid4()),2)
confirm('treasurer','partial',bill,refundAmount='1')
assert not call('treasurer','detail',bill=bill)['partial']
confirm('treasurer','reverse',bill)
assert wallets()==before
time.sleep(1.1)
period=sql("""select webos_ledger.period_statement('meterqa',md5('meterqa')::uuid,null,false,1,
    2500000000,null,null,null) report""")['report']
assert sum(int(e['settled']) for e in period['entries'] if e['type']=='refund')==2002
print('PASS regular and trial splits, one-credit boundary, period report, unchanged total supply')

# The old Treasury workflow still works on an untouched bill and invalidates
# a pending partial preview. The reserve itself can never be refunded.
ref='checkpoint-move:'+str(uuid4())
sql("select webos_ledger.reserve_charge(%s,'meterqa',10,'Test transfer')",ref)
bill=call('reviewer','list',search=ref)['items'][0]['bill']
denied('treasurer','preview',**(args|dict(bill=bill,refundAmount='5')))
sql("select webos_ledger.finish_charge(%s,'meterqa','posted')",ref)
pending=quote('5')
legacy_reversal(ref)
denied('treasurer','confirm',**pending)
assert details()['refunded'] and details()['net']=='0'
for prefix in ('business-opening','checkpoint-move'):
    bill=charge(prefix+':'+str(uuid4()),10)
    assert confirm('treasurer','partial',bill,refundAmount='4')['net']=='6'
    confirm('treasurer','reverse',bill)
assert wallets()==before
sql("""with credit as (insert into webos_ledger.operations(reference,subject,kind,amount,description,status,created_at,finished_at)
    values('grant:inference','meterqa','grant',10000000,'Fixture','posted',1,1) returning seq)
    insert into webos_ledger.movements(operation,source,destination,amount)
    select seq,'treasury','regular:meterqa',10000000 from credit returning operation""")
before=wallets()
job=str(fixture()[0])
confirm('reviewer',policy,call('reviewer','list',search='inference-hold:'+job)['items'][0]['bill'])
bill=call('reviewer','list',search='gpu:'+job)['items'][0]['bill']
gross=int(details()['amount'])
assert confirm('treasurer','partial',bill,refundAmount='1')['net']==str(gross-1)
assert sql("select cc from request where id=%s",job)['cc']==gross
confirm('treasurer','reverse',bill)
assert wallets()==before
print('PASS full-reversal race, held funds, business, transfer and original inference evidence')
