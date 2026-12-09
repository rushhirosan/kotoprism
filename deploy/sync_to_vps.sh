#!/usr/bin/env bash
# ローカルから VPS へコード同期（.env / .deploy / .git は送らない）。
# 使い方:
#   VPS_HOST=153.126.183.159 VPS_USER=ubuntu ./deploy/sync_to_vps.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST="${VPS_HOST:?VPS_HOST を指定}"
USER="${VPS_USER:?VPS_USER を指定（例: ubuntu / rocky / root）}"
KEY="${VPS_KEY:-$ROOT/.deploy/kotoprism_vps}"
REMOTE_TMP="${REMOTE_TMP:-/tmp/kotoprism-src}"

SSH=(ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new)
RSYNC=(rsync -az --delete
  --exclude '.git/'
  --exclude '.env'
  --exclude '.env.*'
  --exclude '.deploy/'
  --exclude '.venv/'
  --exclude '__pycache__/'
  --exclude '.pytest_cache/'
  --exclude '*.sqlite*'
  -e "ssh -i $KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
)

SSH_SUDO=("${SSH[@]}")
[[ -t 0 ]] && SSH_SUDO+=(-t)  # sudo のパスワード入力に端末が必要

echo "sync -> ${USER}@${HOST}:${REMOTE_TMP}"
"${RSYNC[@]}" "$ROOT/" "${USER}@${HOST}:${REMOTE_TMP}/"
"${SSH_SUDO[@]}" "${USER}@${HOST}" "sudo mkdir -p /opt/kotoprism && sudo rsync -a --delete --exclude .venv/ --exclude '*.sqlite*' ${REMOTE_TMP}/ /opt/kotoprism/ && if id kotoprism >/dev/null 2>&1; then sudo chown -R kotoprism:kotoprism /opt/kotoprism; else sudo chown -R root:root /opt/kotoprism; fi"
echo "同期完了。初回は: sudo bash /opt/kotoprism/deploy/bootstrap.sh"
