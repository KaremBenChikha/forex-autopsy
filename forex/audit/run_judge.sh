#!/usr/bin/env bash
# Run the author's judge, unmodified, on one strategy and one data folder.
# usage: run_judge.sh <label> <strategy.py> <data_dir> [judge args...]
# Runs from results/<label>/ so judge_log.csv and results/ never land in the cloned repo.
# Needs the original repo in forex/repo (run forex/fetch_original.sh first). PYTHON defaults to python3.
set -euo pipefail
B=$(cd "$(dirname "$0")/.." && pwd)
label=$1; strat=$(realpath "$2"); data=$(realpath "$3"); shift 3
mkdir -p "$B/results/$label"; cd "$B/results/$label"
"${PYTHON:-python3}" -I "$B/repo/judge.py" run "$strat" --data "$data" --out . "$@" 2>&1 | tee run.log
