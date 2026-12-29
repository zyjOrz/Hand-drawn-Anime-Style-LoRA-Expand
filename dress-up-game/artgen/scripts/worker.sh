#!/bin/sh
# Runs queued render batches one at a time: jobs/queue/NN_name holds the engine arguments. Stops when idle for 25 min.
cd "$(dirname "$0")/.." || exit 1
mkdir -p jobs/queue; idle=0
while [ $idle -lt 750 ]; do
  f=$(ls jobs/queue 2>/dev/null | sort | head -n 1)
  if [ -z "$f" ]; then idle=$((idle+1)); sleep 2; continue; fi
  idle=0; a=$(cat "jobs/queue/$f"); rm "jobs/queue/$f"; echo "=== $f"
  sh scripts/run.sh "$a"; echo "=== finished $f"
done
