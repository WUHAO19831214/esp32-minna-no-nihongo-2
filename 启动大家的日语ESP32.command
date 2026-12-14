#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")"
PY="python3"
if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
fi
if [[ "$PWD" == /Volumes/* ]]; then
  mkdir -p "$HOME/Library/Logs/esp-minna-nihongo-2"
  if ! lsof -nP -iTCP:7866 -sTCP:LISTEN >/dev/null 2>&1; then
    nohup "$PY" host/bridge.py \
      >"$HOME/Library/Logs/esp-minna-nihongo-2/bridge.log" \
      2>"$HOME/Library/Logs/esp-minna-nihongo-2/bridge-errors.log" </dev/null &
    sleep 2
  fi
else
  "$PY" host/service.py install
fi
"$PY" host/device.py ensure-start
"$PY" host/bridge.py --once || true
open "http://127.0.0.1:7866"
echo "已启动《大家的日语初级二》ESP32 学习端与独立后台同步服务，并打开网页复读控制台。"
