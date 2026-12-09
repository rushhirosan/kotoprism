---
description: >-
  Run release checks (pytest, secret scan), optional git commit (manual or auto
  from diffs), push to origin main, and Sakura VPS deploy.
  Use when shipping, before deploy, or when the user says リリース / デプロイ /
  release / preflight / ship / さくら.
---

# Release pipeline（コトプリズム）

プロジェクトルートでシェルを実行する。**push は常に `origin main`（ローカルも `main` 必須）。**

`--ship` / `--deploy` は **さくらの VPS お試し反映**（同期・restart・healthz）まで。  
ACCEPTANCE の Release gate（HTTPS / BR-002 / 実機など）合格・本番公開とは別。未達なら NO-GO のまま EVIDENCE に残す。

## チェックのみ（コミット・プッシュ・デプロイしない）

```bash
./scripts/release.sh
```

1. `python3 -I -m pytest tests/ -q --ignore=tests/browser`（実Chromeは固まり得るため既定除外。含めるなら `RELEASE_BROWSER=1`）
2. 追跡ファイルの簡易シークレット検出（GitHub PAT、秘密鍵、Google API キー風など）

## 一発：自動コミット + push main + さくら VPS

```bash
./scripts/release.sh --ship
```

- チェック後 `git add -A` → 自動コミット → `git push origin main` → `./deploy/deploy_vps.sh`
- 自動コミット件名は変更ファイルベース（本文にパス一覧）
- **意図を履歴に残したいとき**は `--ship` ではなく `--commit` を使う

## 意図・背景を明確にしたいとき（推奨）

```bash
./scripts/release.sh --commit "fix(api): raise max_tokens so comparison JSON is not truncated" --push --deploy
```

`--ship` と `--commit` は同時に使えない。

## 手動コミットメッセージのみ

```bash
./scripts/release.sh --commit "feat: your message" --push
./scripts/release.sh --commit "feat: your message" --push --deploy
```

## デプロイだけ（チェック通過後）

```bash
./scripts/release.sh --deploy
```

初回ブートストラップや API キー投入が必要なときだけ:

```bash
./deploy/ship_trial.sh
```

## 前提

- **さくら VPS**: `.deploy/kotoprism_vps`、手元で `sudo` 可能な SSH（`VPS_HOST` / `VPS_USER` 既定は `153.126.183.159` / `ubuntu`）
- **push**: `origin` の **main**。別ブランチならマージしてから
- **禁止（AGENTS）**: `.env` / 鍵のコミット、未許可の実API大量呼出、モック成功を実API成功と報告しない

## エージェント向けメモ

- 「チェックして」→ `./scripts/release.sh`
- 「リリースして / ship」→ ユーザー明示があるときだけ `--ship` または `--commit "…" --push --deploy`
- エージェント環境から VPS の sudo が通らないことがある → 失敗時は手元ターミナルで同コマンドを案内
- Release gate の正式判定は `.claude/skills/verify-release` と `docs/ACCEPTANCE.md` / `docs/EVIDENCE.md`
