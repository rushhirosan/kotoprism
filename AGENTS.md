# Common instructions for Claude Code / Cursor
必読: docs/PRODUCT.md, docs/SPEC.md, docs/TASKS.md, docs/ACCEPTANCE.md, docs/TBD.md, docs/HANDOFF.md。対象spec・contractを追加で読む。
- 既存コードを確認し、1タスクずつ実装。MUST/ACを根拠にテストを追加。勝手に仕様や固定データを変更しない。
- 仕様変更はADRと関連仕様・契約・テストを同時更新。未決事項を事実扱いしない。
- キーや入力をログ/commitしない。外部AIを勝手に追加しない。自動リトライ禁止。実APIは明示許可された試験のみ。
- モックの成功を実API成功と報告しない。テスト未実行は明示。
- 作業終了時にTASKS/HANDOFF/EVIDENCEを更新。次のタスクを明記。

- 差異を強制しない。全員一致も正常。個別生成に他キャストの設定や回答を渡さない。比較分析は元回答を変更しない。固定アバターのみ使用しAI生成HTML/SVG禁止。
- さくらのAI Engineを中核、さくらのVPSを公開基盤とする。方式変更は実測とADRを伴う。全上流呼出を予算管理する。

- 製品名はコトプリズム（KotoPrism）、リポジトリ名は kotoprism。旧称は履歴に限る。名称変更を理由にAPI契約・キャストID・機能範囲・プロンプト本文を変更しない。公開前に名称の利用条件を確認する。
