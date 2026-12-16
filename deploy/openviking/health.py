"""Read-only probes for the private worker. Run with the worker's environment."""
import json
import os
from urllib.request import ProxyHandler, Request, build_opener

import psycopg

client = build_opener(ProxyHandler({}))
with client.open('http://127.0.0.1:19133/health', timeout=4) as response:
    health = json.load(response)
if not (health.get('healthy') and health.get('root_api_key_required') and health.get('auth_mode') == 'trusted'):
    raise SystemExit('Private service is unavailable or misconfigured')
probe = Request('http://127.0.0.1:19134/v1/embeddings',
                headers={'Authorization': 'Bearer ' + os.environ['WEBOS_EMBED_KEY'],
                         'Content-Type': 'application/json'},
                data=b'{"model":"BAAI/bge-small-en-v1.5","input":["dimension probe"]}')
with client.open(probe, timeout=15) as response:
    width = len(json.load(response)['data'][0]['embedding'])
with psycopg.connect(os.environ['OV_POSTGRES_DSN'], connect_timeout=4) as db:
    row = db.execute("""SELECT extversion, current_database(), rolsuper OR rolcreatedb OR rolcreaterole
        FROM pg_extension JOIN pg_roles ON rolname=current_user
        WHERE extname='vector' AND extnamespace='public'::regnamespace""").fetchone()
if not row or tuple(map(int, row[0].split('.'))) < (0, 8, 0) or row[2] or width != 384:
    raise SystemExit('Check pgvector version, worker role and embedding width')
print('Trusted service ready, pgvector', row[0], 'database', row[1], 'dimensions', width)
