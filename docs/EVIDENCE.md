# 検証記録
現在: 未実施。APIキー未提供、実API未検証、VPS未契約・未公開。
記録形式: 日時/JST、コミット、モデル、プロンプト版、ケース、成功/失敗、時間、呼出数、生成方式、キャスト版、対照群、反復番号、設定、品質評価、意味グループ一致、再現コマンド（秘密なし）。
固定サンプルを実測扱いしない。失敗結果も保存し、個人情報や入力本文を本番ログから転記しない。

v0.3: 名称更新のみ。生成プロンプトはv0.2、契約と固定キャストは変更なし。外部環境の実装状況・実API・商標の新規検証は行っていない。

## T01-A 公式仕様確認（文書調査のみ・実API未呼出） 2026-12-05 JST
- 出典: https://manual.sakura.ad.jp/api/cloud/portal/openapis/ai-engine-inference-api.json 、https://ai.sakura.ad.jp/sakura-ai/ai-engine/ （取得はサブエージェント経由。OpenAPI末尾約8,365文字は要約のみで原文未確認）
- 確認: base `https://api.ai.sakura.ad.jp`、chatは `/v1/chat/completions`、Bearer認証。必須 model/messages。対応パラメータ: max_tokens, temperature(0〜2, 既定1), tools, tool_choice, stream, reasoning_effort, chat_template_kwargs。「モデルによって非対応パラメータあり」と注記。
- 仕様に記載なし: response_format / json_schema / top_p / seed / `/models`。構造化JSON出力は公式仕様上は保証されない（サーバーが受理するかは**未検証**）→ 暫定はプロンプト指示＋クライアント側検証。
- モデル: 公式ページ gpt-oss-120b、llm-jp-3.1-8x13b-instruct ほか（プレビュー多数）。モデル一覧はコントロールパネル確認。
- 無料枠: Chat Completions 月3,000リクエスト（全体合算か各モデルかは表記が曖昧）。gpt-oss-120b 有料単価 入力0.15円/出力0.75円 per 1万トークン。超過時はレート制御。429は混雑時にも発生し得る（数分待機の案内）。RPM/TPM数値、レスポンスヘッダの利用量情報は公式で確認できず。
- 未実施: 実API疎通、実モデルID、JSON出力実測、応答時間、利用量。固定値・上記は実測ではない。

## モック試験記録 2026-12-05 JST（実API結果ではない）
- コミット: 未コミット。AI応答はすべてモック（tests/conftest.py MockClient）。モデル/プロンプト版: 実呼出なし（プロンプトv0.2を組立てて検証）。
- `python3 -I -m pytest -q`: 67 passed（API/契約/予算/安全 51件、実Chromeブラウザ16件 + T05追加3件を含む）。
- 実Chrome(375px)で確認: 横スクロールなし、XSS文字列はテキスト表示、幕切替/比較/しるしで追加APIなし、予想メモ非送信、連打1回、エラー時に入力・旧結果保持、reduced-motionで停止、CSPエラーなし。スクリーンショットはローカル(/tmp)のみで未保存。
- 失敗と修正: ページャが hidden を無視して表示される不具合を発見・修正。モックの根拠文が入力と不一致で検証が拒否（検証が正しく動作）→ モック側を修正。
- 未計測: 実API成功率・応答時間・呼出数・品質・意味グループ一致率（T01/T02）、実機スマホ、スクリーンリーダー、コントラスト比、HTTPS、VPS。
