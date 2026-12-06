# デプロイ手順（さくらのVPS / 未実施・雛形）
実際のVPS契約・ドメイン・証明書・公開は未実施。以下は雛形であり、公開前に料金・利用条件・名称確認(BR-002)を行う。
1. 専用ユーザー `kotoprism`、`/opt/kotoprism`（git clone, `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`）、`/var/lib/kotoprism`。
2. `/etc/kotoprism/kotoprism.env`（root:kotoprism 0640、**Git外**）: `SAKURA_AI_API_KEY`, `SAKURA_AI_MODEL`, `RATE_LIMIT_SECRET`(長い乱数), `MONTHLY_REQUEST_LIMIT` 等。
3. `deploy/kotoprism.service` を `/etc/systemd/system/` へ、`systemctl enable --now kotoprism`。
4. `deploy/nginx.conf` のドメインを置換し、Let's Encrypt等でTLS。`nginx -t`。
5. FW(80/443/SSH鍵のみ)、OS自動更新、SQLite(`budget.sqlite`)バックアップ、`GET /healthz` 監視。
6. 検証: HTTPSで動作、ブラウザからAPIキーが見えない(AC-021)、ログに本文・生IPなし(AC-020)、予算上限(AC-017/018/035)、実API(T01)。
注意: `TRUST_PROXY=true` はNginx経由のときだけ。直接公開では必ず false。
