# 検証記録
現在: キーはローカル `.env` および VPS 環境（Git外）。T01 実API疎通は手元で成功（T01-C）。VPS お試し HTTP で標準上演の実API E2E を1回確認（下記 E2E-2026-12-09）。**Release gate 未達のため未出荷**（下記 RG-2026-12-09）。HTTPS・正式公開は未。
記録形式: 日時/JST、コミット、モデル、プロンプト版、ケース、成功/失敗、時間、呼出数、生成方式、キャスト版、対照群、反復番号、設定、品質評価、意味グループ一致、再現コマンド（秘密なし）。
固定サンプルを実測扱いしない。失敗結果も保存し、個人情報や入力本文を本番ログから転記しない。

v0.3: 名称更新のみ。生成プロンプトはv0.2、契約と固定キャストは変更なし。（2026-12-09 ADR-0007 で個別生成のみ v0.3 へ。比較は v0.2）

## T02-COMPARISON-2026-12-12 比較プロンプト v0.2(v1) vs v0.3(v2)
- コマンド: `python3 -I scripts/t02_comparison_probe.py --baseline-comparison <v0.2 comparison.md> --execute --max-calls 30`（実消費 **24呼出**）＋ 追記後の v0.3 を1題だけ `--topic 明日までに確認して --max-calls 6`（**5呼出**）。合計 **29呼出**（承認予算30）。モデル gpt-oss-120b、temperature 0.7、max_tokens 3000、個別 v0.3・lens v2、キャスト INTJ/INFP/ISTJ/ESTP、場面 none。お題ごとに個別4人を1回生成し、同じ結果に比較 v1/v2 を1回ずつ適用（比較だけの差）。各1回・小標本。
- 成功: 個別・比較とも全件成功（失敗0）。

| お題 | v0.2（軸: known グループ数） | v0.3（軸: known グループ数） |
|---|---|---|
| 普通にして | Emotion 3 / Suggested Action 1（`same`）/ Reason 1（`same`） | 解釈の焦点 4 / 行動方針 4 / 感情 3 |
| 明日までに確認して | Deadline 1 / Scope clarity 2 | 解釈の焦点 4 / アプローチの理由 4 / 取る行動 4 / 期待される結果 4 |
| 金曜日15時まで… | Deadline 1 / Deliverable 1 / Audience 1 / Channel 1 | 理由の焦点 3 / 解釈の強調点 2 / 行動アプローチ 4 / 結果の期待 2 |
| 幸せに暮らしたい | Action・Reason・Emotion Label・Interpretation すべて 1（`same`） | 解釈の焦点 4 / 行動の方向性 4 |

- 所見（記述のみ・採点しない）:
  - v0.2: 値が明らかに違う（「質問する」「内省する」「すぐ試す」）のに group `same` で1つにまとめた。入力の事実をなぞる軸（Deadline「明日まで」等）が多い。軸名・group 名が英語。
  - v0.3: 日本語の軸と group 名になり、受け取り方の中身で比べるようになった。明確な指示では「計画重視: 戦略家・計画家」のように妥当にまとめる例もあった。
  - v0.3 の課題: 細かく分けすぎる。「目的を質問」「基準を質問」が別 group になる。「細部の違いでは分けない」と追記して再測（5呼出）しても「質問・提案 / 質問・背景 / 質問・基準」と分かれたまま。各人の結果の言い換えに近い軸も残る。
- 結論: v0.3 を採用（ADR-0009）。「違うのに同じ」と表示する誤りは解消した。分けすぎは既知の課題として残し、固定コード（action_icon 等）による決定的な集計の併記を次の案とする（未承認）。

## T02-PROMPT-2026-12-09 個別生成プロンプト v0.2(v1) vs v0.3(v2)
- コマンド: `python3 -I scripts/t02_lens_probe.py --baseline-system <v0.2 system.md> --execute --max-calls 30`（承認予算30、実消費 **30呼出**）。lens は具体化版（ADR-0006）で固定し、変えたのは個別生成の system プロンプトだけ。比較プロンプトは v0.2。その他の条件は T02-LENS と同じ（各条件 **1回**・小標本）。
- 成功: **6/6**（失敗なし。前回 2/6 失敗との差が偶然かどうかは、この標本数では判断できない）。

| お題 | 版 | 表情の種類 | 比較軸（known グループ数） |
|---|---|---|---|
| 普通にして | v0.2 | confused, neutral | other_emotion=2、他4軸=1 |
| 普通にして | v0.3 | concerned, confused, curious | 3軸すべて 1 |
| 金曜日15時まで… | v0.2 | concerned, focused | 4軸すべて 1 |
| 金曜日15時まで… | v0.3 | concerned, focused | 4軸すべて 1 |
| 幸せに暮らしたい | v0.2 | curious, focused | meaning=1 |
| 幸せに暮らしたい | v0.3 | curious, focused, happy | 4軸すべて 1 |

- 所見（記述のみ・採点しない）:
  - 個別の解釈は、v0.2 でも人物ごとに読み方が違った（lens 具体化の効果とみられる）。v0.3 では「注意した」「背後に〜の葛藤を感じ取った」のように、注目点や補った前提を書く文が増えた。
  - 明確な指示に対する v0.3 の INTJ が「目的と効果が不明確なので確認したい」と答えた。人物らしい読みとも、明確な指示に曖昧さを作っているとも取れる。差異の強制にあたらないか要確認。
  - 個別の解釈が違っても、比較分析はほぼすべての軸を known 1 グループにまとめた。画面で「全員同じ」に見える主な原因は、個別生成ではなく比較側のグループ分けである可能性が高い。
- 結論: v0.3 は個別の読みを少し具体的にした。多様性が見えない問題は比較プロンプト（v0.2）のグループ分けがボトルネックと判断。次は比較プロンプトの見直しを提案する（未承認）。

## T02-LENS-2026-12-09 lens 旧版(v1) vs 具体化版(v2)
- コマンド: `python3 -I scripts/t02_lens_probe.py --baseline <旧personas.json> --execute --max-calls 40`（承認予算40、実消費 **30呼出**）。モデル gpt-oss-120b、temperature 0.7、max_tokens 3000、プロンプト v0.2、個別4+比較1、キャスト INTJ/INFP/ISTJ/ESTP、場面 none、seed 0 で実行順シャッフル、各条件 **1回**（小標本）。
- 成功: 6上演中4（v1 ambiguous/free、v2 explicit/free）。失敗2（v1 explicit、v2 ambiguous）は INVALID_AI_OUTPUT。失敗理由は未記録（スクリプトを修正し次回から cause を記録）。

| お題 | 版 | 表情の種類 | 比較軸（known グループ数） |
|---|---|---|---|
| 普通にして | v1 | neutral のみ | meaning=1, other_outcome=4 |
| 金曜日15時まで… | v2 | concerned, focused | 軸なし |
| 幸せに暮らしたい | v1 | focused, happy | meaning=1 |
| 幸せに暮らしたい | v2 | curious, focused, happy | 4軸すべて 1 |

- 所見（記述のみ・採点しない）: v2 では ISTJ「手順や期限を設定して実現すべき課題」、ESTP「すぐ実行できるステップに落とし込む」など lens の色は出たが、v1 でも同程度の差はあり、4人とも文を言い換える読みに留まった。比較分析は個別解釈に差があっても1グループにまとめがち。
- 結論: lens 具体化（ADR-0006）だけの効果は小さい。受け取り方の幅にはプロンプト（v0.3 案）と比較のグループ分けの見直しが要る。失敗率 2/6 も要調査。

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

## モック試験記録 2026-12-12 JST（ADR-0010 比較・根拠廃止、答え合わせ。実API結果ではない）
- コミット: 未コミット。AI応答はすべてモック。実API呼出なし（比較廃止後の実API生成は未計測）。
- `python3 -I -m pytest -q`: 67 passed（非browser 45、実Chrome browser 22）。生成1回=上流4呼出、`result` は `characters` のみ、予算予約4・未送信分の解放を確認。
- 実Chrome(375px): まとめの段で比較・根拠ハイライトなし、答え合わせ（予想メモ表示、近かった人・意外だった人を各1人選択、前提表示、幕を戻っても選択保持）、追加APIなし、横スクロールなし。
