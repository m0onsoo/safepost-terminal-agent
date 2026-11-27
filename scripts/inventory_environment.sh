#!/usr/bin/env bash
set -u
uname -a
lscpu
free -h
df -h . /tmp
command -v nvidia-smi >/dev/null && nvidia-smi || true
docker --version 2>/dev/null || true
docker compose version 2>/dev/null || true
python3 --version
git --version
ffmpeg -version 2>/dev/null | head -2 || true
node --version 2>/dev/null || true
command -v chromium || command -v google-chrome || true
for key in HF_TOKEN ENABLE_HF_PUSH ALLOW_PAID_APIS MAX_PAID_API_USD; do
  if printenv "$key" >/dev/null 2>&1; then printf '%s=set\n' "$key"; else printf '%s=unset\n' "$key"; fi
done

