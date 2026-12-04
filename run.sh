#!/usr/bin/env bash
# Start the slides locally and open them in Chrome. Press Ctrl+C to stop.
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")"
port="${PORT:-3030}"
url="http://localhost:${port}/"

port_open() { (exec 3<>"/dev/tcp/localhost/${port}") 2>/dev/null; }

if port_open; then
  echo "Port ${port} is already in use. Try: PORT=3040 ./run.sh" >&2
  exit 1
fi

[[ -x node_modules/.bin/slidev ]] || npm ci

node_modules/.bin/slidev slides.md --port "$port" --open false &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
trap 'exit 0' INT TERM

# Wait up to 60 seconds for the server.
for _ in {1..300}; do
  port_open && break
  kill -0 "$server" 2>/dev/null || exit 1
  sleep 0.2
done
port_open || { echo "The server did not start." >&2; exit 1; }

google-chrome --new-window "$url" >/dev/null 2>&1 &

wait "$server"
