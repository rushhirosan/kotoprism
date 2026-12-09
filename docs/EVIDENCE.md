# 検証記録
現在: キーはローカル `.env` および VPS 環境（Git外）。T01 実API疎通は手元で成功（T01-C）。VPS お試し HTTP で標準上演の実API E2E を1回確認（下記 E2E-2026-12-09）。**Release gate 未達のため未出荷**（下記 RG-2026-12-09）。HTTPS・正式公開は未。
記録形式: 日時/JST、コミット、モデル、プロンプト版、ケース、成功/失敗、時間、呼出数、生成方式、キャスト版、対照群、反復番号、設定、品質評価、意味グループ一致、再現コマンド（秘密なし）。
固定サンプルを実測扱いしない。失敗結果も保存し、個人情報や入力本文を本番ログから転記しない。

v0.3: 名称更新のみ。生成プロンプトはv0.2、契約と固定キャストは変更なし。

## INV-2026-12-09 INVALID_AI_OUTPUT 実測
- 症状: UI「AIの出力を正しく受け取れませんでした」。
- 再現: (A) 個別 `content` が `[]` / `{"result":[]}` (B) evidence が入力非一致 (C) 比較が `max_tokens=1500` で `finish_reason=length` 切断（usage completion=1500、JSON途中）。
- 対応: ADR-0004 json_object、ADR-0005 正規化、user文明確化、`max_tokens` 既定3000。再測: お題「普通にして」/日常/標準4で連続3上演成功（calls=5ずつ）。モック pytest 当該緑。

## E2E-2026-12-09 VPS 実API 標準上演（お試し HTTP）
- 環境: `http://153.126.183.159/`（nginx + gunicorn `kotoprism.service`）。HTTPS なし。実API（モックではない）。
- 条件: お題「普通にして」、場面=日常、標準4人（計画家/戦略家/理想家/行動家）。個別生成+比較。プロンプト版 v0.2 想定。
- 結果: UI ステータス「上演の準備ができました。」。ACT1〜4 と「すべて表示」まで閲覧可。幕切替で追加通信なし。
- ACT2〜4: 4人とも生成文・表情ラベル・根拠/行動アイコン/仮想結果が表示された（文言は非決定的）。
- 比較: `axes` 空 → UI は「この言葉からは、比べられる軸が見つかりませんでした。」（空軸の正常表示）。品質上は比較が薄い可能性あり（T02/比較プロンプト確認候補）。
- 注意: お試し IP 公開のみ。Release gate / BR-002 / 実機スマホは未クリア。入力本文はログ転記しない。

## RG-2026-12-09 Release gate（/release --ship）— NO-GO
判定: **出荷しない**。ACCEPTANCE の Release gate を未実施扱い禁止の原則で確認。モック成功を実API成功と混同しない。

| ゲート項目 | 結果 | 根拠 |
|---|---|---|
| 全必須AC合格 | 未達 | T02〜T06/T08 未完。モックACの一部は通過、実機スマホ・VoiceOver・実API上演一式は未 |
| 実API成功 | 部分 | T01-C 単独JSON成功。VPSで標準上演E2E 1回成功（E2E-2026-12-09。比較は軸空）。T02未 |
| 検証記録 | 部分 | T01-C / モック記録あり。公開デモ用の再現手順・URLなし |
| 予算上限テスト | 部分 | モックで AC-017/018/035 相当。本番キーでの上限実測・JST境界未 |
| HTTPS | 未実施 | VPS/証明書未 |
| スマホ | 未実施 | 実機未。Chrome 375pxはモック時に実施（本環境では browser 19 skipped） |
| 注意書き | 実装あり | `index.html` に送信先・非診断・全員一致の注意。公開URLでの確認は未 |
| BR-001 表記 | 概ねOK | タイトル/メタ/ホーム/README にコトプリズム・KotoPrism。旧称は履歴扱い |
| BR-002 名称確認 | 未実施 | 商標・キャスト利用条件の調査結果なし（TBD） |
| 秘密検査 | OK（作業ツリー） | `.env` は ignore。`.env.example` のキー空。追跡ファイルに高信頼シークレットパターンなし |
| 公開デモ | 未実施 | 公開URLなし |
| 再現手順 | 部分 | README / T01 手順あり。本番デプロイ再現は deploy 雛形のみ |

- ローカル検証 2026-12-09: `python3 -I -m pytest -q` → **51 passed, 19 skipped**（browser skip。モック）。実APIはこのゲート実行では再呼出していない。
- `--ship` 要求に対する対応: **公開・VPSデプロイ・本登録は行わない**。ブロッカー解消後に再判定。

## T01-C 実API疎通（手元ターミナル） 2026-12-08 JST
- 前段: SSL `CERTIFICATE_VERIFY_FAILED` → `Install Certificates.command`（Python 3.14）で解消後に再実行。
- コマンド: `zsh scripts/run_t01_local.sh`（内部は `python3 -I scripts/t01_probe.py --execute --max-calls 5`。`.env` 読込。キー非出力）
- コミット基準: 作業ツリーに dotenv 組込あり（当時 HEAD `8baeb4e` + 未コミット変更）。プロンプト版 v0.2。モデル要求/返却 `gpt-oss-120b`。base `https://api.ai.sakura.ad.jp/v1`。キャスト固定 `ISTJ`、合成文のみ。
- 呼出数: 5（P1〜P5）。自動リトライなし。rate limit 応答ヘッダは観測されず。

| step | HTTP | 秒 | usage (prompt/completion/total) | 備考 |
|---|---|---|---|---|
| P1_plain_json | 200 | 2.92 | 863/434/1297 | content は character JSON としてパース可。`has_reasoning_field=true` |
| P2_response_format_json_schema | 400 | 1.44 | — | `BadRequestError`: `Grammar error: Unimplemented keys: ["uniqueItems"]`。**json_schema は現状不可** |
| P3_response_format_json_object | 200 | 2.10 | 863/472/1335 | `json_object` は受理。JSON パース可。reasoning あり |
| P4_reasoning_effort_low | 200 | 1.84 | 863/178/1041 | 受理。completion が plain より少ない |
| P5_plain_json_repeat | 200 | 2.10 | 863/496/1359 | P1 と同条件再実行。JSON パース可（文言は同一でない＝非決定的） |

- 結論: 単独 JSON 疎通は成功。実装方針は引き続き **プロンプト指示 + クライアント検証**。任意で `response_format=json_object`。`json_schema`（当スキーマの `uniqueItems`）は使わない。仕様本文の勝手な変更はせず、必要なら ADR で「構造化は json_object またはプロンプトのみ」を提案。
- 再現: 証明書導入済の手元で同上コマンド。エージェント環境からはプロキシにより未達（T01-B）。

## T01-B 実API試行（エージェント環境・未達） 2026-12-08 JST
- コマンド: `python3 -I scripts/t01_probe.py --execute --max-calls 5`
- 結果: プロキシ CONNECT 403 / DNS 失敗。上流未到達（枠消費なし扱い）。**実API成功ではない**。

## T01-A 公式仕様確認（文書調査のみ・実API未呼出） 2026-12-05 JST
- 出典: https://manual.sakura.ad.jp/api/cloud/portal/openapis/ai-engine-inference-api.json 、https://ai.sakura.ad.jp/sakura-ai/ai-engine/ （取得はサブエージェント経由。OpenAPI末尾約8,365文字は要約のみで原文未確認）
- 確認: base `https://api.ai.sakura.ad.jp`、chatは `/v1/chat/completions`、Bearer認証。必須 model/messages。対応パラメータ: max_tokens, temperature(0〜2, 既定1), tools, tool_choice, stream, reasoning_effort, chat_template_kwargs。「モデルによって非対応パラメータあり」と注記。
- 仕様に記載なし: response_format / json_schema / top_p / seed / `/models`。→ **実測は T01-C**: `json_object` 可、`json_schema`（uniqueItems 含むスキーマ）は 400。
- モデル: 公式ページ gpt-oss-120b、llm-jp-3.1-8x13b-instruct ほか（プレビュー多数）。実測返却 ID は `gpt-oss-120b`。
- 無料枠: Chat Completions 月3,000リクエスト（全体合算か各モデルかは表記が曖昧）。gpt-oss-120b 有料単価 入力0.15円/出力0.75円 per 1万トークン。超過時はレート制御。429は混雑時にも発生し得る（数分待機の案内）。RPM/TPM数値、レスポンスヘッダの利用量情報は公式で確認できず（T01-Cでも rate ヘッダなし）。

## モック試験記録 2026-12-05 JST（実API結果ではない）
- コミット: 未コミット。AI応答はすべてモック（tests/conftest.py MockClient）。モデル/プロンプト版: 実呼出なし（プロンプトv0.2を組立てて検証）。
- `python3 -I -m pytest -q`: 67 passed（API/契約/予算/安全 51件、実Chromeブラウザ16件 + T05追加3件を含む）。
- 実Chrome(375px)で確認: 横スクロールなし、XSS文字列はテキスト表示、幕切替/比較/しるしで追加APIなし、予想メモ非送信、連打1回、エラー時に入力・旧結果保持、reduced-motionで停止、CSPエラーなし。スクリーンショットはローカル(/tmp)のみで未保存。
- 失敗と修正: ページャが hidden を無視して表示される不具合を発見・修正。モックの根拠文が入力と不一致で検証が拒否（検証が正しく動作）→ モック側を修正。
- 未計測: 実API成功率・応答時間・呼出数・品質・意味グループ一致率（T01/T02）、実機スマホ、スクリーンリーダー、コントラスト比、HTTPS、VPS。
