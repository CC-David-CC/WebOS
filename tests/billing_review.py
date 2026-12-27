"""In a disposable fixture only. Use the fixture() from inference_assessment.py."""
from hashlib import md5
from psycopg.types.json import Jsonb

assert os.environ['TEST_INFERENCE_SERVICE'] == 'billingtest'
assert os.environ['PGPORT'] != '5432'


def call(user, method, scope='review', **fields):
    with store.connect() as db:
        db.execute('SET LOCAL ROLE webos_live_management')
        return db.execute('SELECT webos_management.billing_review(%s,%s::uuid,%s) AS response',
                          (user, md5(user.encode()).hexdigest(), Jsonb(dict(method=method, scope=scope, **fields)))
                          ).fetchone()['response']


def denied(user, method, **fields):
    try:
        call(user, method, **fields)
    except psycopg.Error as error:
        assert error.sqlstate in ('42501','P0001','P0002'), error
    else:
        raise AssertionError('unexpected authorization')


def confirm(user, choice, bill, scope='review', **kwargs):
    fields = dict(bill=bill, choice=choice, scope=scope, token=str(uuid4()), reason='Check this synthetic receipt', **kwargs)
    quote = call(user, 'preview', **fields)
    assert quote['bill'] == bill
    denied(user, 'confirm', **fields, digest='a'*64)
    fields['digest'] = quote['digest']
    denied(user, 'confirm', **(fields | {'reason': 'Changed after preview'}))
    for _ in range(2):
        assert call(user, 'confirm', **fields) == {'saved': True}
    return quote


job = str(fixture()[0])
denied('stranger','list')
denied('meterqa','list')
bill = call('reviewer', 'list', queue='held')['items'][0]['bill']
denied('stranger', 'detail', scope='mine', bill=bill)
assert call('reviewer','detail',bill=bill)['assess']
paid = confirm('reviewer',policy,bill)
charge = call('meterqa','list',scope='mine',queue='decisions')['items'][0]
assert charge['amount']==paid['amount'] and int(charge['amount'])>0
bill=charge['bill']
assert call('reviewer','detail',bill=bill)['history'][0]['operator']=='reviewer'
assert call('meterqa','detail',scope='mine',bill=bill)['history'][0]['operator'] is None
args = dict(bill=bill, reason='Test charge review',token=str(uuid4()))
denied('reviewer','preview',choice='reverse',**args)
denied('meterqa','preview',scope='mine',choice='reverse',**args)
stale = call('treasurer','preview',choice='reverse',**args)
confirm('meterqa','dispute',bill,'mine')
denied('treasurer','confirm',choice='reverse',digest=stale['digest'],**args)
assert call('reviewer','list',queue='attention')['items'][0]['contested']
confirm('treasurer','reverse',bill)
assert call('meterqa','detail',scope='mine',bill=bill)['refunded']
assert sql("SELECT count(*) n FROM webos_ledger.operations WHERE kind='reversal'")['n']==1
assert not call('reviewer','list',queue='attention')['items']
fixture()
confirm('reviewer','waive_v1',call('reviewer','list',queue='held')['items'][0]['bill'])
for prefix, service in [('gpu','Compute'),('mail','Mail'),('checkpoint-move','Checkpoint transfer'),
                        ('renewal','Renewal'),('business-opening','Business')]:
    ref = prefix+':'+str(uuid4())
    sql("select webos_ledger.reserve_charge(%s,'meterqa',10,'Synthetic service')",ref)
    sql("select webos_ledger.finish_charge(%s,'meterqa','posted')",ref)
    bill=call('reviewer','list',service=service,search=ref)['items'][0]['bill']
    assert call('reviewer','detail',bill=bill)['service']==service
    denied('reviewer','preview',choice='highest_input_v1',**(args|{'bill':bill}))
confirm('meterqa','dispute',bill,'mine')
confirm('reviewer','uphold',bill)
assert call('meterqa','detail',scope='mine',bill=bill)['resolution']=='uphold'
sql("delete from webos_management.am_membership where subject='reviewer' returning role")
denied('reviewer','list')
sql("update webos_identity.account set generation=generation+1 where subject='meterqa' returning subject")
denied('meterqa','list',scope='mine')
print('PASS scoped permissions, sessions, stale preview, waiver, assessment, dispute, reversal, uphold and six services')
