# コトプリズム（KotoPrism）— AI開発用仕様パック v0.3
2026-12-05 / Proposed（実装前）

ひとつの言葉、十人十色。 — One sentence. Many worlds.

## 開発開始
1. AGENTS.md → docs/PRODUCT.md → docs/SPEC.md → docs/TASKS.md → 対象機能仕様・contracts の順で読む。
2. Claude Code は CLAUDE.md、Cursor は .cursor/rules を入口にする。
3. API疎通・一括/個別生成の比較から開始し、各タスクの受入条件を満たしてから次へ進む。
4. 作業終了時に TASKS.md と HANDOFF.md を更新。Gitで同期する。秘密情報はコミットしない。

本パックは実装コードではない。仕様の正本は docs/SPEC.md と参照先の機能仕様・契約。矛盾は勝手に解決せず記録する。MUST=必須、SHOULD=推奨、MAY=任意。

## 名称
表示名: コトプリズム / KotoPrism。リポジトリ・プロジェクトディレクトリ: `kotoprism`。旧称は移行履歴にのみ残す。商標・ドメインは未確認。詳細は docs/adr/0003-branding.md。

## 開発・実行（v0.3 実装）
- 依存: `python3 -m pip install -r requirements.txt`。テスト: `python3 -I -m pytest -q`（AIはモック。ブラウザ試験は実Chrome、無ければskip）。
- UI確認（モックAI・実API不使用）: `python3 -I scripts/dev_mock_server.py 5055` → http://localhost:5055
- 実API: `.env.example` をコピーして `.env` を作り `SAKURA_AI_API_KEY` を設定（Git管理外）。`Config.from_env()` / `t01_probe.py` が `.env` を自動読込（既存の環境変数は上書きしない）。T01プローブは `scripts/t01_probe.py`（既定ドライラン、`--execute --max-calls N` で実行）。
- デプロイ雛形: `deploy/README.md`（未実施）。
