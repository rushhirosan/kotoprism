#!/usr/bin/env bash
# お試し/運用中 VPS へコード反映（同期 → 依存更新 → restart → healthz）。
# 初回セットアップや API キー投入は ship_trial.sh を使う。
# 使い方: ./deploy/deploy_vps.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

HOST="${VPS_HOST:-153.126.183.159}"
USER="${VPS_USER:-ubuntu}"
KEY="${VPS_KEY:-$ROOT/.deploy/kotoprism_vps}"

if [[ ! -f "$KEY" ]]; then
  echo "秘密鍵がありません: $KEY" >&2
  exit 1
fi

SSH=(ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new)
export VPS_HOST="$HOST" VPS_USER="$USER" VPS_KEY="$KEY"

echo "==> sync"
bash "$ROOT/deploy/sync_to_vps.sh"

echo "==> pip + restart + healthz"
# sudo が対話必要なら手元ターミナルで実行（エージェント環境では失敗しうる）
"${SSH[@]}" -t "${USER}@${HOST}" \
  "sudo bash -lc 'set -euo pipefail
    cd /opt/kotoprism
    if [[ ! -x .venv/bin/pip ]]; then
      echo \"==> .venv を作成\"
      sudo -u kotoprism python3 -m venv .venv
      sudo -u kotoprism .venv/bin/pip install -q -U pip
    fi
    sudo -u kotoprism .venv/bin/pip install -q -r requirements.txt
    systemctl restart kotoprism
    sleep 1
    systemctl is-active kotoprism
    curl -sS http://127.0.0.1/healthz
    echo
    curl -sS -o /dev/null -w \"http_root=%{http_code}\\n\" http://127.0.0.1/
  '"

echo
echo "Done. Open: http://${HOST}/"
echo "Note: trial HTTP only（Release gate / HTTPS とは別）。"
