#!/usr/bin/env bash
# Starts the database, API and frontend, opens the browser, and streams logs.
# Press Ctrl+C to stop everything.
set -euo pipefail
cd "$(dirname "$0")"

API_PORT=8000
UI_PORT=8501
mkdir -p logs

[ -d .venv ] || { echo "Missing .venv. Create it and install requirements.txt first."; exit 1; }
[ -f .env ] || { echo "Missing .env. Copy .env.example and fill it in."; exit 1; }

set -a; . ./.env; set +a
DB_PORT="${POSTGRES_PORT:-5433}"

port_busy() { (exec 3<>/dev/tcp/127.0.0.1/"$1") 2>/dev/null; }

for p in "$API_PORT" "$UI_PORT"; do
  if port_busy "$p"; then
    echo "Port $p is already in use. Run ./stop_app.sh first."
    exit 1
  fi
done

echo "[1/4] Checking Docker..."
if ! docker info >/dev/null 2>&1; then
  echo "Docker is not reachable. Start Docker Desktop and try again."
  exit 1
fi

echo "[2/4] Starting database..."
docker compose up -d >/dev/null

for i in $(seq 1 60); do
  port_busy "$DB_PORT" && break
  sleep 1
  if [ "$i" -eq 60 ]; then echo "Database did not start on port $DB_PORT."; exit 1; fi
done

API_PID=""; UI_PID=""; TAIL_PID=""
cleanup() {
  trap - INT TERM EXIT
  echo
  echo "Stopping API and frontend..."
  [ -n "$TAIL_PID" ] && kill "$TAIL_PID" 2>/dev/null || true
  [ -n "$API_PID" ] && kill "$API_PID" 2>/dev/null || true
  [ -n "$UI_PID" ] && kill "$UI_PID" 2>/dev/null || true
  wait 2>/dev/null || true
  rm -f logs/backend.pid logs/frontend.pid
  echo "Stopped. The database is still running (use ./stop_app.sh to stop it too)."
}
trap cleanup INT TERM EXIT

echo "[3/4] Starting API and frontend..."
.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port "$API_PORT" \
  > logs/backend.out 2>&1 &
API_PID=$!
echo "$API_PID" > logs/backend.pid

.venv/bin/streamlit run frontend/app.py --server.headless true --server.port "$UI_PORT" \
  > logs/frontend.out 2>&1 &
UI_PID=$!
echo "$UI_PID" > logs/frontend.pid

for i in $(seq 1 90); do
  api=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$API_PORT/status" || true)
  ui=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$UI_PORT" || true)
  [ "$api" = 200 ] && [ "$ui" = 200 ] && break
  sleep 1
done

echo "[4/4] Ready"
echo "  App:      http://localhost:$UI_PORT"
echo "  API docs: http://127.0.0.1:$API_PORT/docs"
echo "  Press Ctrl+C to stop. Logs below:"
echo "----------------------------------------"

if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://localhost:$UI_PORT" >/dev/null 2>&1 || true
fi

tail -n 0 -F logs/backend.out logs/frontend.out &
TAIL_PID=$!

wait "$API_PID" "$UI_PID" 2>/dev/null || true
