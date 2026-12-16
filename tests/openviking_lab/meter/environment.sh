# Source from the private test directory for inference, the gateway and test commands.
export LAB=$PWD
export PYTHONPATH="$LAB/runtime:$PYTHONPATH"
export CREDENTIALS_DIRECTORY=$LAB/credentials RUNTIME_DIRECTORY=$LAB/state STATE_DIRECTORY=$LAB/state
export WEBOS_INFERENCE_ROLE=standalone WEBOS_INFERENCE_PGSERVICE=labinfer
export WEBOS_INFERENCE_METER_MANIFEST=$QA/meter/meter-manifest.json WEBOS_INFERENCE_WORKER_GROUPS=$QA/meter/worker-groups.json
export WEBOS_INFERENCE_METER_PORT=19138 WEBOS_INFERENCE_HTTP_PORT=19137 WEBOS_INFERENCE_UPSTREAM=http://127.0.0.1:19136/v1
export WEBOS_CHAT_STATE=$LAB/state WEBOS_CHAT_ROUTES=$QA/meter/realroutes.json WEBOS_CHAT_DISPATCH_SOCKET=$LAB/state/dispatch.sock WEBOS_CHAT_FILES_PGSERVICE=lab
