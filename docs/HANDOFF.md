# 引き継ぎ
状態: 仕様v0.3。T01実測済。**/release --ship は NO-GO**（EVIDENCE RG-2026-12-09）。未出荷。
開始: git pull → AGENTS.md → TASKS.md → 対象仕様。
終了: 実装・テスト結果・変更ファイル・未解決事項・次のタスクをここに記録し、秘密を除外してcommit/push。

名称: コトプリズム / KotoPrism、プロジェクト名 kotoprism。v0.2の実装要件と契約は維持。プロンプト版は個別生成 v0.3（ADR-0007）。比較分析は廃止（ADR-0010）。公開前に商標・利用条件・ドメインを確認する。

## 2026-12-13 作業記録（記事デモ画像・GIF差し替え）
- 実施: UI変更後の画面をモックで撮影し `docs/media/` に配置。`docs/article-draft.md` のプレースホルダを差し替え（home-hero / demo-stage.gif / cast-select / chips-row / stage-5-summary）。実APIではない旨を草稿に明記。
- テスト: 撮影用の一時モックのみ。pytest 未実行（原稿・メディア）。
- 未実施: Zennアップロード、実APIデモ動画、VPS反映確認、commit。
- 次: 所有者が画像を確認 → 必要なら commit。

## 2026-12-13 作業記録（標準4人の初期値: グリッド先頭行）
- 実施: 所有者承認（ADR-0011）。初期選択を INTJ/INFP/ISTJ/ESTP → ISTJ/ISTP/ISFJ/ISFP（計画家・職人・守護者・表現者＝表示順先頭行）に変更。変更: `app/static/app.js`, `docs/specs/01-input.md`, `docs/adr/0011-default-cast-first-row.md`, `tests/conftest.py`, `scripts/t02_*.py`。
- テスト: 非 browser 45 passed。browser 未実行。
- 未実施: VPS 反映、commit。
- 次: 手元で表示確認 → commit / ship。

## 2026-12-13 作業記録（メッセージ例: ‹ › とチップの縦位置）
- 実施: ‹ › がスクロールバー込みの列全体に中央寄せされチップよりずれて見えていたのを修正。`align-items:flex-start` ＋ `margin-top:6px`（チップの padding-top と同値）でチップ本体（44px）に揃えた。変更: `app/static/style.css`。
- テスト: モック http://127.0.0.1:5077 で getBoundingClientRect 比較（prev/chip の top・中心差 0）。pytest 未実行（CSSのみ）。
- 未実施: VPS 反映、commit。
- 次: 必要なら手元で表示確認 → commit。

## 2026-12-12 作業記録（T09: Zenn記事草稿）
- 実施: `docs/article-draft.md` を追加。構成は blind-canvas 入賞記事型（要点→デモ→動機→選択の理由→構成図→失敗と実測→安全→振り返り→再現）。フックは「違いを強制しない／比較分析をやめた」。事実は EVIDENCE / ADR にロック。未達（HTTPS・BR-002・デモ画像・比較廃止後のVPS再測）は未達のまま。
- 未実施: 画像、Zenn公開、応募。
- 次: デモ撮影と VPS 最新反映の確認 → 所有者がタイトル案を選ぶ → 公開承認。

## 2026-12-12 作業記録（メッセージ例: 明確な指示を5題・タグなし）
- 実施: 「明確な指示」タグを外し、明確な指示の例を既存1＋追加4＝5題にした（画面は計16題）。実験用固定12題は変更なし（ACCEPTANCEに注記）。
- テスト: 未実行（文言・チップのみ）。
- 次: 手元で表示確認 → 必要なら commit。

## 2026-12-12 作業記録（比較・根拠の廃止、しるし→答え合わせ。ADR-0010）
- 実施: 所有者承認。比較分析の呼出をやめ、生成1回=個別4呼出（`CALLS_PER_PERFORM=4`）。`result.schema.json` から `comparison` を削除、`PROMPT_VERSION="char-v0.3"`（fingerprint が変わる）。画面から比較と「根拠」（evidence ハイライト）を外し、最後の幕を「まとめ」に。しるしを「答え合わせ」（予想メモ＋予想に近かった人／意外だった人を1人ずつ選び、受け取り方と前提を表示、端末内のみ）に置き換え。入力の呼び名を「お題」→「伝えるメッセージ」。比較プロンプト・契約・`validate_comparison` は実験スクリプト用に残す。仕様（SPEC/02/03/04/05/ACCEPTANCE/PRODUCT）と CLAUDE.md を更新。
- テスト: pytest 67 passed（browser 含む、モック）。実APIは未実行。
- 未実施: VPS 反映（手元で `./deploy/deploy_vps.sh`）、commit。
- 次: 実APIで1回生成して表示確認（4呼出、要承認）→ VPS 反映。

## 2026-12-12 作業記録（文言: 「上演」「再演」をやめる）
- 実施: 所有者の要望で、劇の言葉「上演」「再演」を画面・コード・現行仕様から外した（意味・挙動・API・ACは変更なし）。ボタン「みんなに聞いてみる」、見出し「聞く相手を選ぶ」「発見と聞き直し」「言い換えて聞き直す」「これまでの結果」、再生ボタン「↻ もう一度見る」。人数は16人モードで変わるため、文言に人数を入れない。仕様上の用語は 上演→生成、再演→聞き直し。ADR・EVIDENCE・CHANGELOG・過去の作業記録は履歴として残す。
- テスト: 下記の pytest を参照。
- 次: 比較プロンプトのグループ分けの見直し（提案・承認待ち）。

## 2026-12-12 作業記録（入力UI: ‹ › ボタンがチップに重なる不具合）
- 実施: ‹ › をスクロール列の上に重ねる配置をやめ、列の左右に並べる形へ。スクロールできるときだけ左右の枠を確保し、端では `visibility:hidden` で隠す（列の幅が動かない）。`hidden` 属性はグローバルの `[hidden]{display:none !important}` と衝突するため使わず、`can-left`/`can-right`/`scrollable` クラスで制御。変更: `app/templates/index.html`, `app/static/app.js`, `app/static/style.css`。
- テスト: pytest 75 passed（モック）。390px でモック表示を目視し、先頭・途中位置ともボタンとチップが重ならないことを確認。
- 未実施: VPS 反映、commit。
- 次: 比較プロンプトのグループ分けの見直し（提案・承認待ち）。

## 2026-12-15 作業記録（T09: 記事草稿の用語整理）
- 実施: `docs/article-draft.md` の読者向け本文を言い換え。予算→コストに統一、呼出→リクエスト、実測注記・lens・指紋をかみ砕き。コード識別子（`budget` 等）は維持。
- 未実施: Zenn公開、画像反映、VPS最新確認、BR-002、commit。
- 次: 公開前チェックリスト → 所有者承認後に公開。

## 2026-12-14 作業記録（T09: 記事草稿の差分一文）
- 実施: `docs/article-draft.md` 冒頭に、討論・勝敗型の多視点アプリとの違いを示す一文を追加（日常のあいまいな言葉／違いを演出せない実験場）。
- 未実施: Zenn公開、画像、VPS最新確認、BR-002。
- 次: 公開前チェックリスト（デモGIF・VPS反映・HTTPS方針）→ 所有者承認後に公開。

## 2026-12-13 作業記録（メッセージ例: ‹ › 常時表示）
- 実施: 横スクロールの ‹ › を常時表示し、端では disabled（見えなくなる visibility:hidden を廃止）。先頭の左空きを解消。変更: `app/static/app.js`, `app/static/style.css`。
- テスト: 非 browser 45 passed。browser 未実行。375px で先頭は ‹ disabled / › 有効を目視確認。
- 未実施: browser テスト、VPS 反映、commit。
- 次: 比較プロンプトのグループ分けの見直し（提案・承認待ち）。

## 2026-12-11 作業記録（入力UI: お題の例を1行に）
- 実施: お題の例を折り返しから横スクロール1行へ（スナップ、両端フェード、‹ › ボタン、ヒント文）。明確な指示の1題に「明確な指示」タグを付けて末尾へ移動（固定12題の文言は変更なし）。変更: `app/templates/index.html`, `app/static/app.js`, `app/static/style.css`。
- テスト: 非 browser 53 passed。browser はこのPCに playwright がなく未実行。375px/900px でモック表示を目視し、ページ横スクロールなし・ボタンの出し分け・チップ選択で入力欄に入ることを確認。
- 未実施: browser テスト、VPS 反映、commit。
- 次: 比較プロンプトのグループ分けの見直し（提案・承認待ち）。

## 2026-12-12 作業記録（比較: プロンプト v0.3・グループ表示）
- 実施: ADR-0009（所有者承認）。`prompts/comparison.md` を v0.3 にし、`PROMPT_VERSION="char-v0.3+cmp-v0.3"`（fingerprint が変わる）。比較表示を意味グループ単位（グループ名・人数・メンバーと要約）にした。`scripts/t02_comparison_probe.py` を追加し、同じ個別結果に比較 v0.2/v0.3 を適用して実API比較（29呼出、EVIDENCE T02-COMPARISON-2026-12-12）。
- 結果: v0.2 の「違うのに same」「入力をなぞる軸」「英語ラベル」は解消。v0.3 は分けすぎる傾向が残る。
- テスト: 76 passed（browser 含む、モック）。
- 未実施: VPS 反映、commit。
- 次: 分けすぎ対策として、action_icon など固定コードによる決定的な集計を比較に併記する案を所有者に提案（未承認）。

## 2026-12-10 作業記録（舞台UI: 上演として見せる）
- 実施: ADR-0008（所有者承認）。上演すると舞台の画面へ切り替わり（戻るで入力へ）、選んだ4人が1行ずつ並ぶ。幕は ACT1→2→3→4→比較 と自動で進み、行ごとに吹き出しと表情がずれて切り替わる。ACT1 は「聞いている」点の動きだけ。比較の段で各行がまとめに変わり、比較が出る。操作は一時停止/再生・結果まで・進み具合のタブ・← →。reduced-motion では自動で進めない。積み上げ表示・スクロール表示の案は不採用。
- テスト: browser 22 passed、非 browser 53 passed（モック）。375×780 で4行が1画面に収まることをスクリーンショットで確認（台詞はダミー）。実機スマホは未確認。
- 未実施: VPS 反映（手元で `./deploy/deploy_vps.sh`）、commit。
- 次: 比較プロンプトのグループ分けの見直し（提案・承認待ち）。

## 2026-12-09 作業記録（多様性: 個別生成プロンプト v0.3）
- 実施: ADR-0007（所有者承認）。`prompts/system.md` を v0.3 にし、`PROMPT_VERSION="v0.3"`（fingerprint が変わる）。`t02_lens_probe.py` に `--baseline-system` を追加し、lens 固定でプロンプトの v0.2 と v0.3 を実APIで比べた（30呼出、6/6成功、EVIDENCE T02-PROMPT-2026-12-09）。pytest 52 passed（browser 除外）。
- 結果: 個別の読みは人物ごとに違い、v0.3 では注目点がやや具体的になった。比較はほぼ全軸を1グループにまとめた。明確な指示に INTJ が「目的が不明確」と答えた例があり、要確認。
- 未実施: VPS 反映（手元で `./deploy/deploy_vps.sh`）、commit。
- 次: 比較プロンプトのグループ分けの見直しを所有者に提案 → 承認後、同じスクリプトで比較側だけを変えて再測。

## 2026-12-09 作業記録（多様性: lens 具体化）
- 課題: 4人の受け取り方がほぼ同じになり、多様性を見る目的を満たしにくい。
- 実施: ADR-0006（所有者承認）で 16人の lens に共通4項目を追加。`scripts/t02_lens_probe.py` を追加し旧 lens と実API比較（30呼出、EVIDENCE T02-LENS-2026-12-09）。pytest 52 passed（browser 除外）。
- 結果: lens だけの効果は小さい。比較は1グループにまとめがち。上演失敗 2/6（理由未記録→スクリプト修正済）。
- 未実施: VPS 反映（手元で `./deploy/deploy_vps.sh`）、プロンプト v0.3、比較のグループ分け見直し、失敗原因の調査。
- 次: プロンプト v0.3 と比較プロンプトの見直しを所有者に提案 → 承認後に同スクリプトで再測。

## 2026-12-09 作業記録（VPS 502: .venv 消失）
- 19:36 手元 deploy で新コード反映後、`kotoprism.service` が 203/EXEC（`.venv/bin/gunicorn` なし）で停止 → nginx 502。
- 原因: `sync_to_vps.sh` の remote `rsync --delete` が `.venv` を消していた。
- 修正: remote rsync に `--exclude .venv/ --exclude '*.sqlite*'`、`deploy_vps.sh` は `.venv` がなければ再作成。
- 次: 手元で `./deploy/deploy_vps.sh` → healthz 200 を確認。

## 2026-12-09 作業記録（VPS で INVALID_AI_OUTPUT 継続）
- 原因: VPS `/opt/kotoprism` が旧コード（max_tokens=1500、json_object/正規化なし）。新コードは `/tmp/kotoprism-src` 止まり。
- 修正: `sync_to_vps.sh` が対話端末で `ssh -t` を使うようにした（sudo パスワード入力のため）。
- 次: 手元で `./deploy/deploy_vps.sh` を実行して VPS 再試演。

## 2026-12-09 作業記録（/release --ship）
- 実行: `./scripts/release.sh --ship` → pytest 51 passed（browser 除外）、秘密検査OK、commit `cdd898b`、`git push origin main` 成功。
- VPS: `sync_to_vps.sh` の sudo が対話不可で失敗（コードは remote `/tmp` まで）。手元で `./deploy/deploy_vps.sh` が必要。
- release.sh: 実Chrome固まり対策で `--ignore=tests/browser` を既定化（`RELEASE_BROWSER=1` で含む）。
- 次: 手元 VPS 反映 → http://153.126.183.159/ 確認。Release gate は引き続き NO-GO。

## 2026-12-09 作業記録（/release コマンド）
- 追加: `.cursor/commands/release.md`、`scripts/release.sh`（pytest+秘密検査、`--ship`/`--push`/`--deploy`）、`deploy/deploy_vps.sh`（sync+restart）。
- `--ship` = 自動コミット → `origin main` → さくら VPS お試し反映。Release gate 合格とは別。
- 次: ユーザーが `/release` または `./scripts/release.sh --ship` で運用。

## 2026-12-09 作業記録（INVALID_AI_OUTPUT 続き）
- 追加原因: (1) `{"result":[]}` など形崩れ (2) 根拠の非一致引用 (3) **比較が max_tokens=1500 で `finish_reason=length` 切断** → JSON不正。
- 対応: ADR-0004/0005、出力正規化、user組み立て明確化、`max_tokens` 既定 3000。実API連続3上演成功（ローカル）。pytest 45 passed（当該）。
- 試用: http://127.0.0.1:5056/ 。VPSは `./deploy/sync_to_vps.sh` + `sudo systemctl restart kotoprism` が必要。
- 次: VPS反映・再試演。

## 2026-12-09 作業記録（INVALID_AI_OUTPUT）
- 原因: 個別生成の並行呼出で、まれに `content` が `[]` になり契約検証で上演全体が 502。
- 対応: ADR-0004、`response_format=json_object`、非オブジェクト拒否、ログに契約違反短文。pytest 51 passed。ローカル `5056` に反映済。
- VPS反映: 手元で `./deploy/sync_to_vps.sh` → `sudo systemctl restart kotoprism`（または `ship_trial.sh`）。上限上げは別途 `bump_trial_client_limit.sh 40`。
- 次: VPSへ同期して再試演。比較空軸は別途。

## 2026-12-09 作業記録（クライアント日次上限・お試し）
- 症状: VPS で `RATE_LIMIT`（本日の利用回数の上限）。`CLIENT_DAILY_LIMIT=10` かつ上演=5呼出 → 実質2回/日。
- 対応: ローカル `.env` を `CLIENT_DAILY_LIMIT=40` に変更（Git外）し、ローカル予算DBをクリア。実APIは `python3 -I scripts/dev_server.py 5056`。
- VPS: エージェントから sudo 不可のため `deploy/bump_trial_client_limit.sh` を追加。手元で `./deploy/bump_trial_client_limit.sh 40`（sudo 対話あり）。仕様の暫定値10は未変更（お試しenvのみ）。
- 次: 手元で VPS 上限上げ → 続きの試演。比較空軸の確認は別途。

## 2026-12-09 作業記録（VPS 実API 標準上演 E2E）
- `http://153.126.183.159/` で実API上演: お題「普通にして」/日常/標準4人。ACT1〜4・比較・すべて表示まで確認。
- 個別4人の解釈・行動・結果は表示成功。比較は軸なし（空軸メッセージ）。詳細 EVIDENCE E2E-2026-12-09。
- 次: 比較が空になりやすいケースの確認（T02/比較側）、HTTPS、実機スマホ、BR-002。Release gate は引き続き NO-GO。

## 2026-12-09 作業記録（VPS SSH成功・デプロイ手順）
- SSH成功: Ubuntu 26.04 / ユーザー `ubuntu` / `153.126.183.159`（公開鍵）。
- 追加: `deploy/ship_trial.sh`（sync+bootstrap+APIキー投入の一発）。エージェント環境からは outbound SSH 不可のため、**手元ターミナルで実行が必要**。
- 実行: `cd .../kotoprism && ./deploy/ship_trial.sh` → `http://153.126.183.159/`
- Release gate / HTTPS は未。お試し HTTP 暫定。

## 2026-12-09 作業記録（release gate / --ship）
- 実施: ACCEPTANCE Release gate 点検、`pytest` 51 passed / 19 skipped、秘密検査（`.env` 非追跡）、BR-001 表記ざっと確認。
- 判定: **NO-GO・未出荷**。主ブロッカー: HTTPS/公開デモ未、BR-002未、T02未、実APIでの標準上演E2E未、実機スマホ未、安全フィルタ未。
- 次（出荷に必要な順の目安）: (1) T02計画承認→実測 (2) 実APIで標準上演E2Eを記録 (3) BR-002 (4) VPS+HTTPS (5) 実機スマホ (6) 再ゲート。

## 2026-12-08 作業記録（.env 組み込み・T01 実測）
- 追加/変更: `load_dotenv`、`dev_server.py`、`run_t01_local.sh`、`tests/test_config.py`、`t01_probe` の Flask 非依存読込。
- キー: `.env` の `SAKURA_AI_API_KEY`（Git外）。
- T01-C（手元）: P1/P3/P4/P5=200 で JSON 可。P2 `json_schema`=400（`uniqueItems` 未実装）。モデル `gpt-oss-120b`。SSL は Certificates.command 後に成功。詳細は EVIDENCE。
- 方針（変更提案のみ・未適用）: 構造化はプロンプト+検証を維持。`json_object` は使えるが必須化は ADR 待ち。`json_schema` は使わない。
- 未解決: T02 呼出計画の承認、エージェントからさくらAPI不可、VPS未、安全フィルタ TBD。
- 次: T02 計画表（個別4+比較1=5 / 一括案の呼出数・成功条件）を提示して承認 → 実測。

## 2026-12-05 作業記録（T01途中）
- 実装状況確認: 実装コードなし（docs/contracts/prompts/dataのみ、git未コミット）。
- 完了: 公式API仕様確認（EVIDENCE T01-A）。scripts/t01_probe.py 追加（既定ドライラン、--execute と --max-calls が必要、自動リトライなし、429で中断、キー非出力）。ドライラン実行のみ、実API未呼出。テストなし。
- 発見: 公式仕様に response_format がない。SPEC/ARCHITECTUREの「構造化出力」は未保証。T01で受理可否を実測し、結果次第でADR/仕様差分を提案（勝手に変更しない）。
- 未解決: APIキー未提供、実API呼出予算の承認待ち（案: 5呼出）。
- 次: 承認後 `SAKURA_AI_API_KEY=... python3 -I scripts/t01_probe.py --execute --max-calls 5` → EVIDENCE追記 → T02計画表（呼出数カウント）提示。

## 2026-12-05 作業記録（T03 バックエンド、APIキー取得後に実API検証する前提で先行）
- 追加: app/{__init__,config,routes}.py, app/services/{sakura,budget,validation,experiment}.py, tests/, requirements.txt。POST /api/v1/perform と GET /healthz。個別4＋比較1、上流呼出前に5枠を原子的予約、未送信枠のみ解放、自動リトライなし、締切90秒/上流45秒。
- テスト: `python3 -I -m pytest -q` → 42 passed（**すべてモック。実API成功ではない**）。カバー: AC-001/005/006/019相当/023/024/025、AC-017/018/035の予算(SQLite)、fingerprint再演(409)。
- 未実施: 実API疎通(T01)、入力UI(AC-002連打防止/003/004はフロント側=T04前後)、AC-007/008/020の実検証(ログ検査は簡易のみ)、危険出力のフィルタ方針(仕様未定、要TBD)、JST境界・DB異常時の保守的消費(T06)。
- 注意: validation は comparison.schema の cells min4 に従う。response_format非対応前提で、プロンプトのJSON指示＋クライアント検証のみ(T01でP2/P3を実測後に判断)。パース許容はコードフェンス除去のみ。
- 次: (1)キー取得後 T01実行 (2)T02計画表提示・承認 (3)T04 UI(16SVG/4幕/比較)。

## 2026-12-05 作業記録（T04 フロントエンド）
- 追加: app/templates/index.html, app/static/{avatars.js,app.js,style.css,favicon.svg}, GET /（表示名とアバター定義のみ埋込。lens/4文字コードは画面に出さない）, CSP等ヘッダ, scripts/dev_mock_server.py（モックAIで起動、実API非使用）, tests/browser/test_ui.py。
- 内容: 16体の固定SVG（4形状×4小物×色、色なしでも識別）、6表情＋日本語ラベル、6行動アイコン、4幕＋比較、すべて表示、キーボード(←→/ボタン)、reduced-motion、根拠ハイライト/「根拠なし（推測）」、全員一致表示（採点なし）、エラー時に入力・旧結果を保持、予想は送信しない、連打防止。AI出力はtextContentのみ。
- テスト: `python3 -I -m pytest -q` → 58 passed（うちブラウザ16件は実Chrome＋モックAI応答。Chrome無しならskip）。375px横スクロールなし(ホーム/各幕/一括)、XSS文字列がテキスト表示、幕切替で追加APIなし、CSPエラーなし。スクリーンショットで目視し、ページャのhidden不具合を修正。
- 未実施/注意: 実機スマホ、VoiceOver等の音声確認、色コントラストの計測、最終アバターデザイン判断(TBD)、16人モードUI（ENABLE_FULL_CAST=false。ページ切替は実装済・未実機検証）。4文字IDはAPI/DOM内部値として存在（画面表示はしない。公開前にBR-002で確認）。AC-009〜012,026〜027,029〜031のうち上記未実施分は合格扱いにしない。
- 次: キー取得後T01(実API)→T02計画表承認。UI側ではT05（発見カード・同条件再演UI）。

## 2026-12-05 作業記録（T05/T06/T08雛形。APIキーは後回し・Cursorで実施予定）
- T05: 「意外な視点」しるし（端末内、生成済みreason表示、追加APIなし）、予想メモの端末内表示、言い換え再演（replay_fingerprint送信、旧結果はAIへ送らない）、複数回の閲覧切替と前後の並置（同一軸keyのみ、意味同一は断定しない、新規/消失表示）、409時は同条件再演と称さず新規実験を案内し旧結果を保持。
- T06: same-originチェック、ログから本文/例外メッセージ/鍵/生IPを除外（型名のみ）、TRUST_PROXY（既定false、XFF偽装で上限回避不可）、CSP・nosniff。DBは日次HMAC識別子のみ。
- T08雛形: wsgi.py, deploy/{gunicorn.conf.py,kotoprism.service,nginx.conf,README.md}。**VPS・TLS・ドメインは未実施、未検証**（gunicorn実起動も未確認）。
- テスト: `python3 -I -m pytest -q` → 67 passed（モックAI。実API結果ではない）。
- 未実施: T01/T02（実API）、T07（SHOULD。共有・アンケートは未実装でAC-016は対象外）、実機スマホ/VoiceOver、安全フィルタ(TBD追記)、JST月日境界テスト、DB異常時の挙動テスト、HTTPS・公開、T09記事。
- Cursorで実API検証する際: `.env`/環境変数にキー → `python3 -I scripts/t01_probe.py --execute --max-calls 5`（承認済み予算5呼出）→ EVIDENCE追記。P2/P3でresponse_formatが受理されても、勝手に仕様変更せずADR提案。T02は呼出計画表の承認が別途必要。
