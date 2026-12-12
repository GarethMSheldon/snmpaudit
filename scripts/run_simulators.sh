#!/usr/bin/env bash
# Start one simulated SNMP agent per dummy device on 127.0.0.1 (UDP 1161 and up).
# One-time setup:  python3 -m venv .sim && .sim/bin/pip install snmpsim cryptography
# Then:            scripts/run_simulators.sh          (Ctrl-C stops all agents)
# Audit one:       python -m snmpaudit audit 127.0.0.1 -p 1162
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SIM_BIN="${SIM_BIN:-$ROOT/.sim/bin}"
DATA="$ROOT/examples/dummy/snmpsim"
PORT=1161
for dir in "$DATA"/*/; do
  name=$(basename "$dir")
  echo "$name -> 127.0.0.1:$PORT  (community: public)"
  "$SIM_BIN/snmpsim-command-responder" --process-user=nobody --process-group=nogroup \
      --data-dir="$dir" --agent-udpv4-endpoint=127.0.0.1:"$PORT" &
  PORT=$((PORT + 1))
done
echo "agents running; Ctrl-C to stop"
wait
