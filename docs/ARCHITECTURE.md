# Architecture v0.3
Browser → HTTPS/Nginx → Gunicorn/Flask → Sakura AI Engine; Flask → SQLite（予算・本文なし指標）。APIキーは.env/本番service環境。外部AIへのフォールバック禁止。
POST /api/v1/perform: {text, context, cast_ids, replay_fingerprint?}。text 1〜200文字、context none/work/daily/family、cast_idsは4件一意（16件は有効化時のみ）。200 {request_id, result, conditions_fingerprint}。fingerprintはモデル/プロンプト版/キャスト版/場面/順序付きID/方式/生成パラメータの正規化JSONのSHA-256（本文なし）。聞き直し時は照合、不一致409 CONDITIONS_CHANGED。400 INVALID_INPUT、429 RATE_LIMIT/BUDGET_EXCEEDED/UPSTREAM_LIMIT、502 INVALID_AI_OUTPUT/UPSTREAM_FAILURE、504 UPSTREAM_TIMEOUT。エラー形式 {error:{code,message},request_id}。GET /healthz はAI呼出なし。
Flaskが全呼出枠を予約し、標準4人を個別生成（最大4並列、実測・上流制限に応じ調整）、結果検証後に比較分析1回。生成全体の締切暫定90秒、各上流45秒以下かつ残時間以内。Gunicorn/Nginxは生成締切より長く設定。失敗時自動リトライなし。予算はSQLite WAL・短いトランザクション・外部通信前commit。
app/routes.py, app/services/{sakura,budget,validation,experiment}.py, app/templates/, app/static/avatars/, tests/, deploy/。モック注入可能。SVG固定テンプレート。systemd/Gunicorn/Nginx TLS、OS更新、SSH鍵、FW、DBバックアップ、ヘルスチェック。公開前に料金・利用条件確認。

名称変更のみで、APIルート・JSON契約・キャストID・生成パラメータ・プロンプト本文は変更しない。プロジェクトルートは `kotoprism/`。デプロイ時のサービス名は `kotoprism` を推奨（既存環境がある場合は移行計画を作成してから変更）。
