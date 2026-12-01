#!/usr/bin/env bash
# Stops the API, the frontend, and the database container.
set -uo pipefail
cd "$(dirname "$0")"

stop_pid_file() {
  local file="$1" name="$2"
  if [ -f "$file" ]; then
    local pid; pid=$(cat "$file")
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" && echo "Stopped $name (pid $pid)"
    fi
    rm -f "$file"
  fi
}

stop_pid_file logs/backend.pid "API"
stop_pid_file logs/frontend.pid "frontend"

# Fallback for servers started without a pid file.
pkill -f "uvicorn backend.app.main:app" 2>/dev/null && echo "Stopped leftover API process"
pkill -f "streamlit run frontend/app.py" 2>/dev/null && echo "Stopped leftover frontend process"

if docker info >/dev/null 2>&1; then
  docker compose down && echo "Database stopped"
else
  echo "Docker is not reachable; database was not stopped."
fi
