#!/bin/zsh
# 手元ターミナル用: エージェントのサンドボックス外で T01 を実行し、要約を書き出す。
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-/tmp/t01_out.jsonl}"
SUM="${2:-/tmp/t01_summary.json}"
python3 -I scripts/t01_probe.py --execute --max-calls 5 2>"${OUT}.err" | tee "$OUT"
python3 - <<PY
import json, re
from pathlib import Path
lines = Path("$OUT").read_text(encoding="utf-8").splitlines()
rows = []
for line in lines:
    if not line.strip():
        continue
    o = json.loads(line)
    c = o.get("content")
    looks = None
    if isinstance(c, str):
        try:
            json.loads(c)
            looks = True
        except Exception:
            m = re.search(r"\{[\s\S]*\}", c)
            looks = False
            if m:
                try:
                    json.loads(m.group(0))
                    looks = True
                except Exception:
                    looks = False
    rows.append({
        "step": o.get("step"),
        "status": o.get("status"),
        "seconds": o.get("seconds"),
        "model_returned": o.get("model_returned"),
        "usage": o.get("usage"),
        "error": o.get("error"),
        "has_reasoning_field": o.get("has_reasoning_field"),
        "rate_headers": o.get("rate_headers"),
        "content_looks_json": looks,
        "raw_prefix": (o.get("raw") or "")[:200],
    })
Path("$SUM").write_text(json.dumps({"calls": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print("wrote", "$SUM", "calls", len(rows))
PY
