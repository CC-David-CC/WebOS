"""Create a private local cluster configuration after probing the embedding worker."""
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.request import Request, urlopen, build_opener, ProxyHandler

workspace = Path(sys.argv[1]).resolve()
workspace.mkdir(mode=0o700, parents=True, exist_ok=True)
if workspace.stat().st_mode & 0o077:
    raise SystemExit('Use a private workspace with mode 0700')
base = 'http://127.0.0.1:19134/v1'
key = os.environ['WEBOS_EMBED_KEY']
model = 'BAAI/bge-small-en-v1.5'
request = Request(base + '/embeddings', data=json.dumps(dict(model=model, input=['dimension probe'])).encode(),
                  headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
with build_opener(ProxyHandler({})).open(request, timeout=12) as response:
    width = len(json.load(response)['data'][0]['embedding'])
if width != 384:
    raise SystemExit('Unexpected embedding dimension')
config = dict(
    server=dict(host='127.0.0.1', port=19133, auth_mode='trusted', root_api_key=os.environ['WEBOS_OV_KEY']),
    storage=dict(workspace=str(workspace / 'agfs'), vectordb=dict(
        backend='pgvector', dimension=width, name='context',
        pgvector=dict(dsn_env='OV_POSTGRES_DSN', index_type='flat'))),
    embedding=dict(dense=dict(provider='openai', model=model, api_base=base, api_key=key, dimension=width)),
    # Trusted mode validates VLM configuration at boot. This embedding-only listener
    # has no completion handler, so accidental generation fails locally.
    vlm=dict(provider='openai', api_base=base, model='disabled', api_key=secrets.token_hex(32)))
with os.fdopen(os.open(workspace / 'ov.conf', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as out:
    json.dump(config, out)
print(f'Configured {model} ({width} dimensions)')
