#!/bin/bash
# Run after bootstrap.sh, once, with the isolated runtime unpacked into runtime/.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/../../.." && pwd)
[[ $PGHOST == "$PWD/socket" && $PGSERVICEFILE == "$PWD/pg_service.conf" && -S "$PGHOST/.s.PGSQL.$PGPORT" ]]
[[ $WEBOS_TEST_COMPUTE_QUEUE_DATABASE == webos_qa_compute_queue01 && -d credentials && ! -e credentials/lab-worker ]]
export PGDATABASE=$WEBOS_TEST_COMPUTE_QUEUE_DATABASE
unset PGSERVICE PGHOSTADDR
runtime=$PWD/runtime/webos_inference
(cd "$runtime" && sha256sum --check "$root/deploy/openviking/inference.sha256")
[[ $(psql -XAtc "SELECT inet_server_addr() IS NULL AND to_regnamespace('webos_inference') IS NULL AND to_regnamespace('webos_ledger') IS NOT NULL") == t ]]
(
cd "$root/scripts/webos_inference"
for file in schema.sql 00{2..7}_*.sql grants.psql meter_grants.psql load_tariff.psql \
    "$runtime"/008_checkpoint_transfer.sql "$runtime"/010_checkpoint_routes.sql "$runtime"/transfer_grants.psql; do
    psql -Xq -v ON_ERROR_STOP=1 -v role=labinfer -v card="$(cat group-prices-20261210.json)" -f "$file"
done
psql -Xq -v ON_ERROR_STOP=1 -c "UPDATE webos_inference.public_billing_policy SET active_tariff='qwen-groups-20261210-v1' WHERE singleton"
)
for key in lab-dispatch lab-worker inference-router-key; do
    openssl rand -hex 32 >"credentials/$key"
done
