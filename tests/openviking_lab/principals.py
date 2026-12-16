from cryptography.hazmat.primitives.asymmetric import ec
from webos_accounts import Config, jose
from webos_accounts.postgres import PostgresAccountsService
from webos_storage.postgres_tree import PostgresTreeStore
from webos_storage.policy import Principal
import os, secrets, uuid, time
from pathlib import Path

if os.environ.get(
    "WEBOS_TEST_COMPUTE_QUEUE_DATABASE"
) != "webos_qa_compute_queue01" or not os.getenv("PGHOST", "").startswith("/"):
    raise RuntimeError("Isolated local test cluster required")
os.umask(0o077)
issuer = PostgresAccountsService(
    Config(Path("issuer"), Path("public"), origin=os.environ["WEBOS_TEST_ORIGIN"]),
    pg_service="issuer",
)
users = {}
for name in ("alice", "bobby"):
    key = jose.public_jwk(ec.generate_private_key(ec.SECP256R1()))
    path = Path("credentials") / name
    new = not path.exists()
    if new:
        path.write_text(secrets.token_urlsafe(24))
    info = issuer.enter(
        dict(
            operation="register" if new else "signin",
            username=name,
            password=path.read_text(),
        ),
        key,
        "/api/v1/auth",
    )["identity"]
    users[name] = Principal(
        sub=info["sub"],
        sid=info["sid"],
        key=key,
        kind="registered",
        deadline=int(time.time()) + 3600,
    )
volume = Path("volume")
new = not volume.exists()
if new:
    volume.write_text(str(uuid.uuid4()))
store = PostgresTreeStore(
    "tree-state",
    "tree-data",
    issuer=issuer,
    service="labfiles",
    instance_id=volume.read_text(),
    new_volume=new,
    initial_folders=("Documents",),
)
for name, p in users.items():
    store.ensure_user(p)
    code = "PEBBLE-742" if name == "alice" else "INDIGO-913"
    raw = (
        "Books are kept on oak shelves.\n\nThe kitchen is yellow.\n\nBirds migrate in winter.\n\nAnnual rainfall increased.\n\nThe project access code is "
        + code
        + ".\n\nTake the evening train."
    ).encode()
    if not Path("seeded").exists():
        store.put(p, "Documents/brief.md", raw)
    assert store.read(p, "Documents/brief.md", maximum_bytes=1024)["bytes"] == raw
Path("seeded").touch()
