from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from alerts import notify

with TemporaryDirectory() as folder, patch('alerts.smtplib.SMTP') as smtp:
    send = smtp.return_value.__enter__.return_value.send_message
    state = Path(folder)/'state'
    rows = dict(aged=2, disputed=1, late=0, fingerprint=None)
    def check(t):
        return notify(rows, t, state, 'test@example.invalid')
    assert check(0)=='clear' and not send.called
    rows['fingerprint']='synthetic'
    assert check(10)=='submitted'
    msg=send.call_args.args[0]
    assert 'synthetic' not in str(msg) and '30 minutes old: 2' in msg.get_content()
    assert check(3700)=='suppressed'
    assert check(86410)=='submitted'
    rows['fingerprint']='changed'
    assert check(86411)=='suppressed'
    send.side_effect=OSError
    try:
        check(91111)
    except OSError:
        pass
    else:
        raise AssertionError('expected failed submission')
    send.side_effect=None
    assert check(91112)=='submitted'
    rows['fingerprint']=None
    assert check(91113)=='clear' and not state.exists()
    print('PASS empty queue, aggregate mail, throttle, daily reminder, failed delivery retry and reset')
