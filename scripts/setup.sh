#!/bin/sh
# Creates throwaway keys and data folders. Safe to run again.
set -eu
cd "$(dirname "$0")/.."
mkdir -p keys data/outbound data/sent data/failed
for name in host client wrong; do
  [ -f "keys/$name" ] || ssh-keygen -q -t ed25519 -N "" -f "keys/$name" -C "$name"
done
echo "sftp $(cut -d' ' -f1,2 keys/host.pub)" > keys/known_hosts
echo "HOST_UID=$(id -u)" > .env
