---
name: verify-release
description: Verify release gates and collect reproducible evidence without exposing secrets.
---
技術チェックは `./scripts/release.sh`（pytest + 秘密検査）。git/VPS は `--ship` / `--deploy`（`.cursor/commands/release.md`）。
ACCEPTANCE.md の Release gate（HTTPS・BR-002・実機等）は別判定。モック/実APIを区別。未実施は未実施と記録。EVIDENCE/HANDOFFを更新。
