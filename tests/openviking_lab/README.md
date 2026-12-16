# Local integration exercise

Use only synthetic data. These fixtures expose a local test desktop, issue test credentials and bypass the normal browser proof at the lab boundary. They require a disposable local PostgreSQL instance, loopback-only listeners, a protected working directory and a dedicated user. Never put this harness in a viewer package. It uses the real Accounts service, Files tree, WebOS launch handlers, both chat backends and the retrieval worker. The model endpoint here substitutes llama.cpp for the fleet and has no wallet access.

## Recreate

Run from the assembly with a Python 3.12 gateway environment containing the backend requirements, pytest, Playwright and Chromium. Use node 24 for the assembly and LibreChat, node 22 for WebUI. Install the submodules in the parent tree including runtime, accounts, storage and ledger. Build the clients and browser command fixture.

```sh
export ROOT=$PWD QA=$PWD/tests/openviking_lab
export LAB=$(mktemp -d)
umask 077
npm ci
export WEBOS_TEST_VIEWER="$LAB/viewer"
node scripts/build_viewer.mjs --profile files-preview --ai-chat enabled --open-webui enabled --output "$WEBOS_TEST_VIEWER"
(cd apps/ai-chat && npm ci && npm run frontend)
(cd apps/open-webui && npm ci && node --max-old-space-size=12288 node_modules/vite/bin/vite.js build)
(cd apps/wordcraft && CARGO_BUILD_JOBS=4 CARGO_TARGET_DIR="$LAB/word-build" cargo build --locked --manifest-path apps/wordcraft-cli/Cargo.toml)
export WEBOS_WORDCRAFT_MCP="$LAB/word-build/debug/wordcraft-cli"
export PYTHONPATH="$ROOT/scripts:$ROOT/platform/accounts/src:$ROOT/platform/runtime/src:$ROOT/platform/storage/src:$ROOT/platform/ledger/src"
cd "$LAB"
mkdir -m 700 socket
export PGHOST=$PWD/socket PGPORT=55433 PGDATABASE=postgres PGSERVICEFILE=$PWD/pg_service.conf
export WEBOS_TEST_COMPUTE_QUEUE_DATABASE=webos_qa_compute_queue01 WEBOS_TEST_ORIGIN=http://127.0.0.1:38141
initdb -D data --no-locale -E UTF8 --auth-local=trust --auth-host=reject
pg_ctl -D data -l postgres.log -o "-k $PGHOST -h '' -p $PGPORT" -w start
bash "$QA/bootstrap.sh"
cp "$QA/test.html" .
export WEBOS_CHAT_STATE=$PWD/state WEBOS_CHAT_ROUTES=$QA/routes.json
export WEBOS_CHAT_DISPATCH_SOCKET=$PWD/local.sock CREDENTIALS_DIRECTORY=$PWD/credentials
export WEBOS_CHAT_FILES_PGSERVICE=lab TEST_CHAT_FILES_SERVICE=lab
```

Follow deploy/openviking/README.md for the private worker and keys. The bootstrap already applied the chat migrations. Use a fresh tenant for each independent lab. Serve the test model on 127.0.0.1 port 19135. The tested local model was Qwen/Qwen3-1.7B-GGUF, Q8_0, revision 90862c4b9d2787eaed51d12237eafdfe7c5f6077. Start the lab gateway with `python "$QA/gateway.py"` in the private working directory. It issues new test sessions on each start.

Run each client in a separate environment without worker credentials. Use the WebOS packaging instructions in the respective forks. Use MongoDB 8 on 127.0.0.1 port 27471, a fresh weboslab database, fresh LibreChat secrets, HOST=127.0.0.1, PORT=23080, DOMAIN_CLIENT and DOMAIN_SERVER set to http://127.0.0.1:38141/ai-chat, WEBOS_CHAT_GATEWAY_KEY_FILE pointing at credentials/ai-chat-key, and CONFIG_PATH pointing at apps/ai-chat/webos/ai-chat.yaml. Run node api/server/index.js from apps/ai-chat.

Serve the slim Open WebUI backend with uvicorn on 127.0.0.1 port 5187 from apps/open-webui/backend. Use webui_test on the private socket, an independent WEBUI_SECRET_KEY and a new DATA_DIR. Configure WebOS session mode with WEBOS_SESSION_SECRET equal to the hex encoding of credentials/open-webui-key, WEBOS_APP_ORIGIN=http://127.0.0.1:5187, WEBOS_PARENT_ORIGIN=http://127.0.0.1:38141, WEBOS_SESSION_EXCHANGE=http://127.0.0.1:38141/internal-open-webui/session, OPENAI_API_BASE_URLS=http://127.0.0.1:38141/v1, OPENAI_API_CONFIGS='{"0":{"webos":true}}', OPENAI_API_KEYS=unused and WEBOS_ASSISTANT=1. Use offline mode with BYPASS_EMBEDDING_AND_RETRIEVAL=true. Disable signup, Ollama, persistent configuration, title, follow-up suggestion and tag generation. Do not point either client at a real meter.

Run once per clean history in the lab directory. The profile and revoke steps use the most recent WebUI chat. Run the tool exercise afterwards.

```sh
python "$QA/send.py" ai-chat alice
python "$QA/send.py" open-webui alice
python "$QA/send.py" ai-chat bobby
python "$QA/reopen.py" profile
# Restart the gateway, OpenViking and Open WebUI against the retained volumes.
python "$QA/reopen.py" revoke forget
python "$QA/followup.py"
python "$QA/empty.py"
python "$QA/commands.py"
python "$QA/word-reopen.py"
# Serve a matching packaged wordcraft/ folder on loopback port 19067.
python "$QA/word-browser.py"
TEST_OPENVIKING=1 python -m pytest -s "$ROOT/tests/test_assistant_integration.py" "$ROOT/tests/test_document_access.py"
python "$ROOT/tests/assistant_desktop_browser.py"
```

The Weather check needs provider access. The tool follow-up uses scripted SSE and a controlled handler. The command exercise mounts the actual Calculator and Files command implementations against an in-memory one-file account listing. The parent window launcher is simulated. The DOCX test fulfills the pending ticket from a test principal and reads the saved document with a second sign-in and a new WordCraft browser. No model-generated file write is needed for that test.

## Regression commands

Run at the assembly root with the appropriate Python environment. For database-dependent checks provide the repository's test environment variables. Give the queue suite a fresh clone with two enabled, funded QA users, no active jobs and its scoped roles. Reusing a queue containing interrupted jobs can change its recovery ordering.

```sh
python -m pytest -q tests/{test_document_access,test_ai_chat_sampling,test_open_webui_signin,test_wordcraft_chat,test_wordcraft_reference,test_wordcraft_save_choice,test_compute_queue,test_compute_queue_postgres,test_inference*,test_weather_cache,test_assistant_integration}.py platform/ledger/tests
node --test apps/ai-chat/webos/tests/launch.test.mjs apps/open-webui/webos/*.test.mjs tests/open-webui-package.test.mjs apps/files/tests/*.test.mjs
python apps/open-webui/webos/commands.py
python apps/open-webui/webos/smoke.py
python apps/open-webui/webos/accounts.py
(cd platform/openviking && pytest -o addopts='' -q tests/storage/test_pgvector_adapter.py tests/storage/test_pgvector_connection_pools.py)
python scripts/package_viewer_backend.py --pinned-components --output "$LAB/package" --archive "$LAB/backend.tar.gz"
```

For the fork tests, set OV_PGVECTOR_TEST_DSN to a separate disposable database with vector installed. For the WebUI fixture scripts unset external PostgreSQL and PYTHONPATH overrides. Separately exercise tests/inference_api.py with TEST_INFERENCE_SERVICE and a synthetic funded/unfunded pair in TEST_INFERENCE_ACCOUNTS. Apply scripts/webos_inference/schema.sql, migrations 002 through 007, grants, meter_grants and the supplied group tariff. Run tests/inference_public_billing_policy.psql, tests/inference_meter.psql with an unencumbered synthetic actor and tests/inference_receipt_recovery.py's check_checkpoint_recovery with private test slot keys. Meter tests require the storage sponsorship migrations through 058. Keep these tests on their own clone.
