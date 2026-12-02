#!/usr/bin/env bash
set -euo pipefail
umask 077

case ${1:-} in
    preview | seed | reset) operation=$1 ;;
    *) echo 'Use preview, seed, or reset. Preview and reset accept --cleanup-files.' >&2; exit 64 ;;
esac
shift
args=()
if (( $# )); then
    if [[ "$operation" == seed || $# != 1 || "$1" != --cleanup-files ]]; then
        echo 'Only preview and reset accept --cleanup-files.' >&2
        exit 64
    fi
    args+=("$1")
fi
base=${WEBOS_TEST_ROOT:?Set the installation root for this test site}
driver=/usr/local/libexec/webos-ksu-test-maintenance/reset-test-accounts.py
database="$base/private/account-state/identity/accounts.sqlite3"
python="$base/environment/bin/python"
packages=${WEBOS_TEST_RESET_PACKAGES:-}
if [[ -n ${WEBOS_POSTGRES_RENEWAL_SERVICE:-} ]]; then
    state=${WEBOS_POSTGRES_RENEWAL_STATE:-$base/private/account-state}
    python=${WEBOS_POSTGRES_RENEWAL_PYTHON:-$python}
    if [[ -z "$packages" || "$state" != /* || ! -f "$state/development.json" || "$python" != /* || ! -x "$python" ]]; then
        echo 'Configure the accepted PostgreSQL backend package, gateway state, and Python.' >&2
        exit 78
    fi
    database="$state/identity/accounts.sqlite3"
fi
if [[ -n "$packages" ]] && { (( ${#args[@]} )) || [[ -n ${WEBOS_POSTGRES_RENEWAL_SERVICE:-} ]]; }; then
    if [[ ! "$packages" =~ ^/srv/webos-guest-network/releases/[0-9a-f]{64}/packages$ || ! -d "$packages" || -L "$packages" ]]; then
        echo 'Expected the installed WebOS backend packages.' >&2
        exit 78
    fi
    if [[ -n ${WEBOS_POSTGRES_RENEWAL_SERVICE:-} ]]; then
        driver="${packages%/packages}/reset-test-accounts.py"
    fi
    exec "$python" -I -B -c \
        'import runpy, sys; from pathlib import Path; sys.path[:0] = [sys.argv[1], str(Path(sys.argv[1]).parent)]; sys.argv = sys.argv[2:]; runpy.run_path(sys.argv[0], run_name="__main__")' \
        "$packages" "$driver" "$operation" "$database" "${args[@]}"
fi
exec "$python" -I -B "$driver" "$operation" "$database" "${args[@]}"
