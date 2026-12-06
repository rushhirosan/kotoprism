# 引き継ぎ
状態: 仕様v0.3（名称更新）。本パックには実装コード・実API検証結果は含まれない。別環境での進捗は未確認。未着手ならT01、既存実装があれば状態を確認して再開。APIキーは各PCで別途設定。
開始: git pull → AGENTS.md → TASKS.md → 対象仕様。
終了: 実装・テスト結果・変更ファイル・未解決事項・次のタスクをここに記録し、秘密を除外してcommit/push。

名称: コトプリズム / KotoPrism、プロジェクト名 kotoprism。v0.2の実装要件と契約は維持。プロンプト版はv0.2のまま。公開前に商標・利用条件・ドメインを確認する。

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
