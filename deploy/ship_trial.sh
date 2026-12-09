#!/usr/bin/env bash
# お試し VPS へ一発デプロイ（ローカルターミナルで実行）。
# 使い方: ./deploy/ship_trial.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

HOST="${VPS_HOST:-153.126.183.159}"
USER="${VPS_USER:-ubuntu}"
KEY="${VPS_KEY:-$ROOT/.deploy/kotoprism_vps}"
ENV_LOCAL="${ENV_LOCAL:-$ROOT/.env}"

if [[ ! -f "$KEY" ]]; then
  echo "秘密鍵がありません: $KEY" >&2
  exit 1
fi
if [[ ! -f "$ENV_LOCAL" ]]; then
  echo "ローカル .env がありません（SAKURA_AI_API_KEY 用）: $ENV_LOCAL" >&2
  exit 1
fi

SSH=(ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new)
export VPS_HOST="$HOST" VPS_USER="$USER" VPS_KEY="$KEY"

echo "==> SSH check"
"${SSH[@]}" "${USER}@${HOST}" 'echo connected; whoami; hostname'

echo "==> sync"
bash "$ROOT/deploy/sync_to_vps.sh"

echo "==> bootstrap"
"${SSH[@]}" "${USER}@${HOST}" 'sudo bash /opt/kotoprism/deploy/bootstrap.sh'

echo "==> write API key into /etc/kotoprism/kotoprism.env (value not printed)"
# extract key without printing
API_KEY="$(python3 - <<'PY'
from pathlib import Path
for line in Path(".env").read_text(encoding="utf-8").splitlines():
    if line.startswith("SAKURA_AI_API_KEY=") and not line.strip().startswith("#"):
        print(line.split("=", 1)[1].strip().strip("'").strip('"'), end="")
        break
PY
)"
if [[ -z "$API_KEY" ]]; then
  echo "SAKURA_AI_API_KEY が .env に空です" >&2
  exit 1
fi

# pipe key over ssh; do not echo
printf '%s' "$API_KEY" | "${SSH[@]}" "${USER}@${HOST}" 'sudo python3 - <<'"'"'PY'"'"'
import pathlib, sys
key = sys.stdin.read().strip()
path = pathlib.Path("/etc/kotoprism/kotoprism.env")
text = path.read_text(encoding="utf-8")
lines = []
found = False
for line in text.splitlines():
    if line.startswith("SAKURA_AI_API_KEY="):
        lines.append("SAKURA_AI_API_KEY=" + key)
        found = True
    else:
        lines.append(line)
if not found:
    lines.append("SAKURA_AI_API_KEY=" + key)
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("env updated; key_len=", len(key))
PY'

# clear local var
API_KEY=""

echo "==> restart + healthz"
"${SSH[@]}" "${USER}@${HOST}" 'sudo systemctl restart kotoprism && sleep 1 && sudo systemctl --no-pager --full status kotoprism | head -20 && curl -sS http://127.0.0.1/healthz && echo && curl -sS -o /dev/null -w "http_root=%{http_code}\n" http://127.0.0.1/'

echo
echo "Done. Open: http://${HOST}/"
echo "Note: trial HTTP only (not release-gate HTTPS)."
