# デプロイ手順（さくらのVPS）

公開前に料金・利用条件・名称確認(BR-002)を行う。Release gate 未達のまま本番扱いしない。

## 対象サーバー（例）

- ホスト名: `ik1-327-23905.vs.sakura.ne.jp`
- IPv4: `153.126.183.159`
- プラン: 1G / 石狩第1 / お試し可
- お試し中は帯域制限・OP25Bあり。**ドメインなしなら暫定 HTTP**（`nginx-http-ip.conf`）。HTTPS はドメイン取得後。

## 事前（コントロールパネル）

1. サーバーを **起動**
2. [SSHキー管理](https://secure.sakura.ad.jp/vps/ssh-keys) にローカル公開鍵を登録  
   - リポジトリ外 `.deploy/kotoprism_vps.pub`（`ssh-keygen` で作成）
3. 管理ユーザー名を控える（例: `ubuntu` / `rocky`）

## 初回デプロイ（ローカル → VPS）

```bash
# 1) コード同期（.env は送らない）
VPS_HOST=153.126.183.159 VPS_USER=管理ユーザー名 ./deploy/sync_to_vps.sh

# 2) セットアップ
ssh -i .deploy/kotoprism_vps 管理ユーザー名@153.126.183.159 \
  'sudo bash /opt/kotoprism/deploy/bootstrap.sh'

# 3) APIキー投入（値はチャットに貼らない）
ssh -i .deploy/kotoprism_vps 管理ユーザー名@153.126.183.159
sudoeditor /etc/kotoprism/kotoprism.env   # SAKURA_AI_API_KEY=...
sudo systemctl restart kotoprism
curl -sS http://127.0.0.1/healthz
```

ブラウザ: `http://153.126.183.159/`（お試し HTTP）。

## 本番向け（ドメイン後）

1. `/etc/kotoprism/kotoprism.env` に `SAKURA_AI_API_KEY`, `RATE_LIMIT_SECRET`, 上限など。
   お試しでクライアント日次上限だけ上げる場合: 手元で `./deploy/bump_trial_client_limit.sh 40`（sudo 対話あり）。
2. `deploy/kotoprism.service` → `systemctl enable --now kotoprism`
3. `deploy/nginx.conf` のドメインを置換し Let's Encrypt。`TRUST_PROXY=true` は Nginx 経由時のみ。
4. FW(80/443/SSH鍵のみ)、OS更新、SQLite バックアップ、`GET /healthz` 監視。
5. 検証: HTTPS、キー非露出(AC-021)、ログに本文・生IPなし(AC-020)、予算、実API。

## 日常のリリース（git + VPS）

Cursor の `/release`（`.cursor/commands/release.md`）または:

```bash
./scripts/release.sh                 # pytest + 秘密検査
./scripts/release.sh --ship          # 自動コミット → push main → VPS 反映
./scripts/release.sh --deploy        # VPS のみ（チェック後）
```

VPS 反映本体は `deploy/deploy_vps.sh`（sync → pip → restart → healthz）。  
Release gate（HTTPS 等）合格とは別。お試し HTTP 前提。

## ファイル

| ファイル | 用途 |
|---|---|
| `bootstrap.sh` | パッケージ・venv・systemd・nginx（HTTP IP） |
| `sync_to_vps.sh` | ローカル同期 |
| `deploy_vps.sh` | 日常デプロイ（sync+restart） |
| `ship_trial.sh` | 初回一発（bootstrap+APIキー） |
| `bump_trial_client_limit.sh` | お試し CLIENT_DAILY_LIMIT |
| `nginx-http-ip.conf` | お試し HTTP |
| `nginx.conf` | HTTPS 本番雛形 |
| `kotoprism.service` | Gunicorn |
| `gunicorn.conf.py` | 1GB向け workers=1 |
