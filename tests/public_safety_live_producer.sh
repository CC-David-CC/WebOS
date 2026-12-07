#!/bin/bash
# Run the installed Portal admin command for one explicitly named training proof.
set -euo pipefail
host=box-webhost
python_path=${PUBLIC_SAFETY_QA_REMOTE_PYTHON:?Set the installed Python executable}
admin_path=${PUBLIC_SAFETY_QA_REMOTE_PORTAL_ADMIN:?Set the installed Portal admin.py path}
[[ "$python_path" =~ ^/[A-Za-z0-9_./-]+$ && "$admin_path" =~ ^/[A-Za-z0-9_./-]+/admin\.py$ ]]
if [[ ${1:-} == --preflight ]]; then
  ssh -o BatchMode=yes -o ConnectTimeout=10 "$host" bash -s -- "$python_path" "$admin_path" <<'REMOTE'
set -euo pipefail
test -x "$1" && test -r "$2"
sudo -n -u postgres env "PYTHONPATH=${2%/*}/feed-lib" "$1" -B "$2" --help >/dev/null
REMOTE
  exit
fi
[[ $# == 3 && "$1" =~ ^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$ && "$2" == kiosk ]]
[[ "$3" =~ ^Campus\ kiosk\ ([a-f0-9]{8})$ ]]
tag=${BASH_REMATCH[1]}
ssh -o BatchMode=yes -o ConnectTimeout=10 "$host" bash -s -- "$python_path" "$admin_path" "$1" "$tag" <<'REMOTE'
set -euo pipefail
python_path=$1
admin_path=$2
exercise=$3
tag=$4
if [[ "$(sudo -n -u postgres psql -XqAt -v ON_ERROR_STOP=1 -d webos_live -c "SELECT a.mode FROM police.agency a JOIN police.exercise e ON e.id=a.exercise WHERE a.exercise='$exercise' AND e.name='Campus qualification $tag'")" != training ]]; then
  echo 'The exact Campus training agency was not found.' >&2
  exit 1
fi
exec sudo -n -u postgres env "PYTHONPATH=${admin_path%/*}/feed-lib" "$python_path" -B "$admin_path" --dsn dbname=webos_live producer "$exercise" kiosk "Campus kiosk $tag"
REMOTE
