#!/bin/sh
# watch.sh <task output file> <regex> - prints matching new lines until the task exits
n=0
while :; do
  m=$(wc -l < "$1" 2>/dev/null || echo 0)
  [ "$m" -gt "$n" ] && { tail -n +$((n+1)) "$1" | head -n $((m-n)) | grep -E "$2|Error|Traceback"; n=$m; }
  grep -q "exited with code" "$1" 2>/dev/null && { echo "task finished: $(tail -n 1 "$1")"; break; }
  sleep 2
done
