#!/usr/bin/env bash
# Run every folder's offline unit tests, one pytest process per folder (folders reuse module names such as lib.py).
# Tests that need the original contest code expect forex/fetch_original.sh to have run.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
PY=${PYTHON:-python}
fail=0
for d in forex/audit forex/rerun forex/others forex/lab/common forex/lab/atlas forex/lab/searchA forex/lab/searchB forex/lab/searchC \
         forex/demo-logger equity/etf equity/stocks; do
  printf '%-22s ' "$d"
  if out=$(cd "$d" && "$PY" -m pytest -q -p no:cacheprovider tests 2>&1); then echo "$out" | tail -1
  else echo "FAILED"; echo "$out" | tail -30; fail=1; fi
done
exit $fail
