#!/usr/bin/env bash
set -euo pipefail
docker compose build
docker compose up -d
for _attempt in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8080/health >/dev/null; then
    printf '%s\n' 'SafePost is healthy at http://127.0.0.1:8080'
    exit 0
  fi
  sleep 2
done
docker compose ps
docker compose logs --tail=100 app model sandbox-daemon
exit 1

