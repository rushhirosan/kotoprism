#!/usr/bin/env python3
"""T02（lens / プロンプト比較）: 旧版(v1)と現行(v2)で同じお題を生成し、受け取り方の広がりを比べる。
v1 は --baseline（personas.json）と --baseline-system（個別生成 system.md）で差し替えた条件。
一要因だけ変えたいときは片方だけ指定する。

既定はドライラン（通信しない）。実API呼出は --execute と --max-calls 指定時のみ。
自動リトライなし。429 を受けたら以降を中止。キーは出力しない。
生成は本番と同じ Generator（個別4 + 比較1 = 5呼出）を使い、lens だけを差し替える。
結果の全文は --out（既定 /tmp）に書き、リポジトリには書かない。
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Config  # noqa: E402
from app.services import experiment as exp  # noqa: E402
from app.services import validation as v  # noqa: E402
from app.services.experiment import GenerationError, Generator, SentCounter  # noqa: E402
from app.services.sakura import SakuraClient  # noqa: E402

CALLS_PER_RUN = 5
CAST = ["ISTJ", "ISTP", "ISFJ", "ISFP"]  # 標準4人（01-input の初期値 / ADR-0011）
TOPICS = [  # 固定12題から 曖昧 / 明確 / 自由
    ("ambiguous", "普通にして"),
    ("explicit", "金曜日15時までに3枚の資料をチーム全員にメールで送って"),
    ("free", "幸せに暮らしたい"),
]
CONTEXT = "none"


def load_personas(path):
    return {p["id"]: p for p in json.loads(Path(path).read_text(encoding="utf-8"))}


def summarize(result):
    chars = result["characters"]
    axes = result["comparison"]["axes"]
    return {
        "emotions": sorted({c["emotion"] for c in chars}),
        "action_icons": sorted({c["action_icon"] for c in chars}),
        "axes": [
            {"key": a["key"],
             "groups": len({c["group"] for c in a["cells"] if c["state"] == "known"}),
             "unknown": sum(c["state"] != "known" for c in a["cells"])}
            for a in axes
        ],
        "interpretations": {c["id"]: c["interpretation"] for c in chars},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true", help="実APIを呼ぶ（明示承認後のみ）")
    ap.add_argument("--max-calls", type=int, default=0, help="呼出上限（承認済み予算）")
    ap.add_argument("--baseline", help="v1 の personas.json（省略時は現行）")
    ap.add_argument("--baseline-system", help="v1 の個別生成 system.md（省略時は現行）")
    ap.add_argument("--seed", type=int, default=0, help="実行順シャッフルの seed")
    ap.add_argument("--out", default="/tmp/kp_t02_lens.json")
    a = ap.parse_args()
    if not a.baseline and not a.baseline_system:
        ap.error("--baseline か --baseline-system のどちらかが必要です")

    current = (load_personas(ROOT / "data" / "personas.json"), exp.SYSTEM)
    variants = {
        "v1": (load_personas(a.baseline) if a.baseline else current[0],
               Path(a.baseline_system).read_text(encoding="utf-8") if a.baseline_system else current[1]),
        "v2": current,
    }
    runs = [(var, kind, text) for var in variants for kind, text in TOPICS]
    random.Random(a.seed).shuffle(runs)
    planned = len(runs) * CALLS_PER_RUN
    print(f"# runs={len(runs)} planned_calls={planned} cast={CAST} context={CONTEXT}", file=sys.stderr)

    if not a.execute:
        for var, kind, text in runs:
            print(f"[dry-run] {var} {kind} {text}")
        return 0
    if a.max_calls < planned:
        print(f"--max-calls({a.max_calls}) が計画呼出数({planned})未満のため中止", file=sys.stderr)
        return 2

    cfg = Config.from_env()
    if not cfg.api_key:
        print("SAKURA_AI_API_KEY 未設定", file=sys.stderr)
        return 2
    client = SakuraClient(cfg.api_key, cfg.base_url, cfg.model, cfg.temperature, cfg.max_tokens)
    records, total = [], 0
    for var, kind, text in runs:
        v.PERSONAS, exp.SYSTEM = variants[var]
        counter = SentCounter()
        t0 = time.monotonic()
        rec = {"variant": var, "topic": kind, "text": text}
        try:
            result = Generator(cfg, client).run(text, CONTEXT, CAST, counter)
            rec.update(ok=True, **summarize(result))
        except GenerationError as e:
            # cause は契約違反の短文（AI本文を含まない）
            rec.update(ok=False, error=e.code, cause=str(e.__cause__) if e.__cause__ else None)
        total += counter.n
        rec.update(calls=counter.n, seconds=round(time.monotonic() - t0, 1))
        records.append(rec)
        print(json.dumps({k: rec[k] for k in rec if k != "interpretations"}, ensure_ascii=False))
        sys.stdout.flush()
        if rec.get("error") == "UPSTREAM_LIMIT":
            print("429受信: 以降の生成を中止", file=sys.stderr)
            break

    meta = {"model": cfg.model, "temperature": cfg.temperature, "max_tokens": cfg.max_tokens,
            "cast": CAST, "context": CONTEXT, "seed": a.seed, "total_calls": total,
            "baseline": a.baseline, "baseline_system": a.baseline_system}
    Path(a.out).write_text(json.dumps({"meta": meta, "runs": records}, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    print(f"wrote {a.out} total_calls={total}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
