#!/usr/bin/env bash
# Fetch the original contest repo (MIT, Revelio-Trading) at the exact commit we audited, into forex/repo/.
# We do not vendor it: this script is the only way its files enter the working tree, and forex/repo/ is git-ignored.
set -euo pipefail
URL=https://github.com/Revelio-Trading/ai-trading-contest
COMMIT=bdf40d952466ffe3e8c5e3dfae5415b045bd054f
DEST="$(cd "$(dirname "$0")" && pwd)/repo"
if [ ! -d "$DEST/.git" ]; then git clone --quiet "$URL" "$DEST"; fi
git -C "$DEST" fetch --quiet origin "$COMMIT" 2>/dev/null || true
git -C "$DEST" -c advice.detachedHead=false checkout --quiet "$COMMIT"
echo "original repo at $(git -C "$DEST" rev-parse HEAD) in $DEST"
