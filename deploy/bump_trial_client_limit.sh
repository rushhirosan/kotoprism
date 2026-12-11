#!/usr/bin/env bash
# お試し VPS の CLIENT_DAILY_LIMIT を上げて再起動（手元ターミナルで実行）。
# 使い方: ./deploy/bump_trial_client_limit.sh [新上限]
# 既定 40（生成1回=5呼出 → 約8回/日）。日次全体上限(90)より小さく保つ。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

HOST="${VPS_HOST:-153.126.183.159}"
USER="${VPS_USER:-ubuntu}"
KEY="${VPS_KEY:-$ROOT/.deploy/kotoprism_vps}"
NEW_LIMIT="${1:-40}"

if [[ ! "$NEW_LIMIT" =~ ^[0-9]+$ ]] || [[ "$NEW_LIMIT" -lt 5 ]]; then
  echo "上限は 5 以上の整数にしてください: $NEW_LIMIT" >&2
  exit 1
fi
if [[ ! -f "$KEY" ]]; then
  echo "秘密鍵がありません: $KEY" >&2
  exit 1
fi

SSH=(ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new)

echo "==> set CLIENT_DAILY_LIMIT=${NEW_LIMIT} on ${USER}@${HOST}"
"${SSH[@]}" -t "${USER}@${HOST}" "sudo python3 - <<'PY'
from pathlib import Path
limit = '${NEW_LIMIT}'
p = Path('/etc/kotoprism/kotoprism.env')
lines, found = [], False
for line in p.read_text(encoding='utf-8').splitlines():
    if line.startswith('CLIENT_DAILY_LIMIT='):
        lines.append('CLIENT_DAILY_LIMIT=' + limit)
        found = True
    else:
        lines.append(line)
if not found:
    lines.append('CLIENT_DAILY_LIMIT=' + limit)
p.write_text('\\n'.join(lines) + '\\n', encoding='utf-8')
print('CLIENT_DAILY_LIMIT=' + limit)
PY
sudo systemctl restart kotoprism
sleep 1
systemctl is-active kotoprism
curl -sS http://127.0.0.1/healthz
echo"

echo
echo "Done. Open: http://${HOST}/"
echo "Note: 既に今日消費した枠はそのまま。上限だけ上がるので残り枠 = 新上限 - 消費済み。"
