#!/usr/bin/env bash
# Logs in to the running container with the normal OpenSSH client.
# Start it first: docker compose up --build --detach
set -euo pipefail

password="smoke-test-$RANDOM"
askpass=$(mktemp)
trap 'rm -f "$askpass"' EXIT
printf '#!/bin/sh\necho %s\n' "$password" > "$askpass"
chmod +x "$askpass"

# Docker opens the port before Python is ready, so wait for the SSH greeting itself.
for _ in $(seq 30); do
  if (exec 3<>/dev/tcp/127.0.0.1/2222 && read -r -t 2 banner <&3 && [[ $banner == SSH-2.0-* ]]) 2>/dev/null; then
    break
  fi
  sleep 1
done

if output=$(SSH_ASKPASS="$askpass" SSH_ASKPASS_REQUIRE=force ssh -p 2222 \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
  -o NumberOfPasswordPrompts=1 -o ConnectTimeout=10 \
  smoke@127.0.0.1 true 2>&1); then
  echo "FAIL: the honeypot accepted a login"
  exit 1
fi
if [[ "$output" != *"Permission denied"* ]]; then
  echo "FAIL: expected 'Permission denied', got: $output"
  exit 1
fi

docker compose exec -T honeypot sh -c 'cat /data/logs/*.jsonl' | grep -q "$password" \
  || { echo "FAIL: the attempt was not recorded"; exit 1; }
[[ $(docker compose exec -T honeypot id -u) != 0 ]] || { echo "FAIL: running as root"; exit 1; }
echo "OK: login rejected and recorded"
