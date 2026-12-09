#!/usr/bin/env bash
# VPS 上で root として実行する初回セットアップ。
# 事前に /opt/kotoprism へコードを置いてから: sudo bash /opt/kotoprism/deploy/bootstrap.sh
set -euo pipefail

APP_USER=kotoprism
APP_ROOT=/opt/kotoprism
DATA_DIR=/var/lib/kotoprism
ENV_DIR=/etc/kotoprism

if [[ "$(id -u)" -ne 0 ]]; then
  echo "root で実行してください: sudo bash deploy/bootstrap.sh" >&2
  exit 1
fi
if [[ ! -f "$APP_ROOT/wsgi.py" ]]; then
  echo "$APP_ROOT にアプリがありません。先にコードを配置してください。" >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
if command -v apt-get >/dev/null 2>&1; then
  apt-get update -y
  apt-get install -y python3 python3-venv python3-pip nginx git curl
elif command -v dnf >/dev/null 2>&1; then
  dnf install -y python3 python3-pip python3-virtualenv nginx git curl || \
    dnf install -y python3 python3-pip nginx git curl
else
  echo "未対応のパッケージマネージャです" >&2
  exit 1
fi

id -u "$APP_USER" >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin "$APP_USER"
mkdir -p "$DATA_DIR" "$ENV_DIR"
chown "$APP_USER:$APP_USER" "$DATA_DIR"
chmod 750 "$DATA_DIR"
chown -R "$APP_USER:$APP_USER" "$APP_ROOT"

sudo -u "$APP_USER" bash -lc "cd '$APP_ROOT' && python3 -m venv .venv && .venv/bin/pip install -U pip && .venv/bin/pip install -r requirements.txt"

ENV_FILE="$ENV_DIR/kotoprism.env"
if [[ ! -f "$ENV_FILE" ]]; then
  SECRET=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
  umask 077
  cat >"$ENV_FILE" <<EOF
SAKURA_AI_API_KEY=
SAKURA_AI_BASE_URL=https://api.ai.sakura.ad.jp/v1
SAKURA_AI_MODEL=gpt-oss-120b
MONTHLY_REQUEST_LIMIT=2700
DAILY_REQUEST_LIMIT=90
CLIENT_DAILY_LIMIT=10
RATE_LIMIT_SECRET=${SECRET}
GENERATION_MODE=individual
ENABLE_FULL_CAST=false
EXPERIMENT_REQUEST_LIMIT=200
EOF
  chown root:"$APP_USER" "$ENV_FILE"
  chmod 640 "$ENV_FILE"
  echo "作成: $ENV_FILE （SAKURA_AI_API_KEY を入れて systemctl restart kotoprism）" >&2
fi

install -m 644 "$APP_ROOT/deploy/kotoprism.service" /etc/systemd/system/kotoprism.service

if [[ -d /etc/nginx/sites-available ]]; then
  install -m 644 "$APP_ROOT/deploy/nginx-http-ip.conf" /etc/nginx/sites-available/kotoprism
  ln -sfn /etc/nginx/sites-available/kotoprism /etc/nginx/sites-enabled/kotoprism
  rm -f /etc/nginx/sites-enabled/default
else
  install -m 644 "$APP_ROOT/deploy/nginx-http-ip.conf" /etc/nginx/conf.d/kotoprism.conf
fi

systemctl daemon-reload
nginx -t
systemctl enable nginx kotoprism
systemctl restart nginx
systemctl restart kotoprism || true
systemctl --no-pager --full status nginx || true
systemctl --no-pager --full status kotoprism || true
echo "bootstrap 完了。キー設定後: systemctl restart kotoprism && curl -sS http://127.0.0.1/healthz"
