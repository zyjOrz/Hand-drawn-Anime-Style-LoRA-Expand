#!/bin/sh
# run.sh "<engine args>" ...  - renders job files one after another (one GPU, one job at a time)
cd "$(dirname "$0")/.." || exit 1
for a in "$@"; do
  venv/Scripts/python.exe -u scripts/engine.py $a 2>&1 | grep --line-buffered -E "loaded|sampled|done|\([0-9]+, [0-9]+\)|Error|Traceback|assert|nothing|File " || exit 1
done
