#!/bin/bash
# Run once in an empty private directory on a fresh, disposable local cluster.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
[[ $PGHOST = "$PWD/"* && ${WEBOS_TEST_COMPUTE_QUEUE_DATABASE:-} == webos_qa_compute_queue01 &&
   $WEBOS_TEST_ORIGIN == http://127.0.0.1:38141 && ! -e credentials && ! -e pg_service.conf ]]
export PGDATABASE=postgres
[[ $(psql -XAtc "SELECT count(*) FROM pg_database WHERE NOT datistemplate") == 1 ]]
mkdir -m 700 credentials state tree-state tree-data issuer public
touch public/index.html
for db in webos_qa_compute_queue01 webui_test webos_test; do createdb "$db"; done
for role in issuer management ledger compute renewal mail webos_qa_compute_queue_role labfiles labinfer lab; do
    createuser -S -D -R -l "$role"
    db=webos_qa_compute_queue01
    if [[ $role = lab ]]; then db=webos_test; fi
    printf '[%s]\nhost=%s\nport=%s\nuser=%s\ndbname=%s\n' "$role" "$PGHOST" "$PGPORT" "$role" "$db" >>pg_service.conf
done
for key in ai-chat-key open-webui-key chat-dispatch; do openssl rand 32 >"credentials/$key"; done
python "$here/seed.py"
source ./binding
export PGDATABASE=$WEBOS_TEST_COMPUTE_QUEUE_DATABASE
a=$root/platform/accounts/migrations/postgres
l=$root/platform/ledger/migrations/postgres
for file in a001 a002 ./account.sql a003 a004 a005 a006 a007 a008 l{001..010} a{009..013} l011 a{014..017} l012 a018 \
    "$here/treasury.sql" "$a/enable_credit_renewal.psql" "$root"/scripts/webos_compute/migrations/00*.psql \
    "$root"/platform/storage/migrations/postgres/0{01..11}_*; do
    case "$file" in
        a*) files=("$a"/"${file#a}"_*); file=${files[0]};;
        l*) files=("$l"/"${file#l}"_*); file=${files[0]};;
    esac
    psql -Xq -v ON_ERROR_STOP=1 -v origin="$WEBOS_TEST_ORIGIN" -v thumbprint="$thumb" -v owner_subject="$owner" \
        -v runtime_role=issuer -v management_role=management -v ledger_role=ledger -v compute_role=compute \
        -v renewal_role=renewal -v issuer_role=issuer -v mail_role=mail -v queue_role=webos_qa_compute_queue_role \
        -v files_role=labfiles -v storage_role=labfiles -f "$file" >/dev/null
done
for file in "$root"/deploy/ai-chat/document-access.sql "$root"/deploy/openviking/00*.sql; do
    psql -Xq -d webos_test -v ON_ERROR_STOP=1 -v chat_role=lab -f "$file" >/dev/null
done
