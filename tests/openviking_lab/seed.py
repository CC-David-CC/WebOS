from webos_accounts.service import Service, Config
from webos_accounts import jose
from pathlib import Path
import secrets, json, os, uuid, time

s = Service(
    Config(Path("issuer"), Path("public"), origin=os.environ["WEBOS_TEST_ORIGIN"])
)
pw = secrets.token_urlsafe(20)
Path("owner.json").write_text(json.dumps(dict(username="qaowner", password=pw)))
sub = "user:" + str(uuid.uuid4())
Path("binding").write_text("owner=" + sub + "\nthumb=" + jose.thumbprint(s.jwk) + "\n")
Path("account.sql").write_text(
    "INSERT INTO webos_identity.account(subject,username,password_hash,created) VALUES ('%s','qaowner','%s',%d);"
    % (sub, s.passwords.hash(pw), int(time.time()))
)
