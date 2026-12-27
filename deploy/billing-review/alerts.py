"""Local MailCraft digest. A reminder never changes a bill."""
import json
import os
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path
import smtplib
import subprocess
import time


def notify(counts, now, state, address):
    previous = json.loads(state.read_text()) if state.exists() else {}
    stamp = counts['fingerprint']
    if not stamp:
        if previous:
            state.unlink()
        return 'clear'
    if previous and now - previous['sent'] < (86400 if previous['fingerprint'] == stamp else 3600):
        return 'suppressed'
    msg = EmailMessage()
    msg['To'] = address
    msg['From'] = 'WebOS Billing <postmaster@ksu.codes>'
    msg['Date'] = formatdate(localtime=False)
    msg['Message-ID'] = make_msgid(domain='ksu.codes')
    msg['Subject'] = 'WebOS billing review needed'
    msg.set_content(f"""Reservations at least 30 minutes old: {counts['aged']}
Open disputes: {counts['disputed']}
Late evidence: {counts['late']}

Open ksu.codes and choose System Tools, Account Management, Billing review.
Check whether long jobs are still running before taking action.
This notice has no effect on balances.""")
    with smtplib.SMTP('127.0.0.1', 25, timeout=12) as mail:
        mail.send_message(msg)
    tmp = state.with_suffix('.new')
    tmp.write_text(json.dumps(dict(fingerprint=stamp, sent=now)))
    tmp.replace(state)
    return 'submitted'


if __name__ == '__main__':
    rows = subprocess.check_output(['/usr/bin/psql','-XAtq','-w','-v','ON_ERROR_STOP=1',
        '-d','webos_live','-c','SELECT webos_management.billing_alert_counts()'], timeout=20)
    print(notify(json.loads(rows), time.time(), Path(os.environ['STATE_DIRECTORY'])/'last.json',
                 os.environ['ALERT_RECIPIENT']))
