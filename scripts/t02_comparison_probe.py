#!/usr/bin/env python3
"""T02（比較プロンプト比較）: 同じ個別結果に対して、旧比較(v1)と現行比較(v2)を1回ずつ実行する。
個別生成は本番と同じ（system.md・lens・他キャスト情報なし）。比較だけを差し替えるので、違いは比較プロンプト由来。
1お題 = 個別4 + 比較2 = 6呼出（--baseline-comparison 省略時は現行のみで5呼出）。

既定はドライラン（通信しない）。実API呼出は --execute と --max-calls 指定時のみ。
自動リトライなし。429 を受けたら以降を中止。キーは出力しない。
結果の全文は --out（既定 /tmp）に書き、リポジトリには書かない。
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Config  # noqa: E402
from app.services import experiment as exp  # noqa: E402
from app.services import validation as v  # noqa: E402
from app.services.sakura import SakuraClient, UpstreamError  # noqa: E402

CAST = ["INTJ", "INFP", "ISTJ", "ESTP"]
TOPICS = ["普通にして", "明日までに確認して", "金曜日15時までに3枚の資料をチーム全員にメールで送って", "幸せに暮らしたい"]
CONTEXT = "none"


def axes_view(comparison):
    out = []
    for a in comparison["axes"]:
        groups = {}
        for c in a["cells"]:
            name = c["group"] if c["state"] == "known" else c["state"]
            groups.setdefault(name, []).append({"id": c["id"], "value": c["value"]})
        out.append({"key": a["key"], "label": a["label"], "groups": groups})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true", help="実APIを呼ぶ（明示承認後のみ）")
    ap.add_argument("--max-calls", type=int, default=0, help="呼出上限（承認済み予算）")
    ap.add_argument("--baseline-comparison", help="v1 の比較 comparison.md（省略時は現行 v2 のみ）")
    ap.add_argument("--topic", action="append", help="お題を絞る（複数可。省略時は固定4題）")
    ap.add_argument("--out", default="/tmp/kp_t02_comparison.json")
    a = ap.parse_args()
    topics = a.topic or TOPICS
    variants = {"v2": exp.COMPARISON_SYSTEM}
    if a.baseline_comparison:
        variants = {"v1": Path(a.baseline_comparison).read_text(encoding="utf-8"), **variants}
    planned = len(topics) * (len(CAST) + len(variants))
    print(f"# topics={len(topics)} planned_calls={planned} cast={CAST} context={CONTEXT}", file=sys.stderr)
    if not a.execute:
        for t in topics:
            print(f"[dry-run] {t}: 個別{len(CAST)} + 比較 {'/'.join(variants)}")
        return 0
    if a.max_calls < planned:
        print(f"--max-calls({a.max_calls}) が計画呼出数({planned})未満のため中止", file=sys.stderr)
        return 2

    cfg = Config.from_env()
    if not cfg.api_key:
        print("SAKURA_AI_API_KEY 未設定", file=sys.stderr)
        return 2
    client = SakuraClient(cfg.api_key, cfg.base_url, cfg.model, cfg.temperature, cfg.max_tokens)
    timeout = cfg.upstream_timeout
    records, total, stop = [], 0, False

    def call(system, user):
        nonlocal total
        total += 1
        return client.chat(system, user, timeout)

    for text in topics:
        rec = {"text": text}
        t0 = time.monotonic()
        try:
            def one(cid):
                raw = call(exp.SYSTEM, exp.character_user_prompt(cid, CONTEXT, text))
                return v.validate_character(exp.parse_json(raw), cid, text)

            with ThreadPoolExecutor(max_workers=cfg.max_parallel) as ex:
                chars = [f.result() for f in [ex.submit(one, cid) for cid in CAST]]
            rec["characters"] = {c["id"]: {k: c[k] for k in ("interpretation", "action", "outcome")} for c in chars}
        except UpstreamError as e:
            rec.update(error=e.code)
            stop = e.code == "UPSTREAM_LIMIT"
        except v.InvalidAIOutput as e:
            rec.update(error="INVALID_AI_OUTPUT(character)", cause=str(e))
        if "characters" in rec:
            for var, system in variants.items():
                try:
                    raw = call(system, exp.comparison_user_prompt(CONTEXT, text, chars))
                    rec[var] = {"ok": True, "axes": axes_view(v.validate_comparison(exp.parse_json(raw), CAST, text))}
                except UpstreamError as e:
                    rec[var] = {"ok": False, "error": e.code}
                    if e.code == "UPSTREAM_LIMIT":
                        stop = True
                        break
                except v.InvalidAIOutput as e:
                    rec[var] = {"ok": False, "error": "INVALID_AI_OUTPUT", "cause": str(e)}
        rec["seconds"] = round(time.monotonic() - t0, 1)
        records.append(rec)
        brief = {var: ([(x["label"], len(x["groups"])) for x in rec[var]["axes"]] if rec.get(var, {}).get("ok")
                       else rec.get(var)) for var in variants}
        print(json.dumps({"text": text, "error": rec.get("error"), **brief}, ensure_ascii=False))
        sys.stdout.flush()
        if stop:
            print("429受信: 以降を中止", file=sys.stderr)
            break

    meta = {"model": cfg.model, "temperature": cfg.temperature, "max_tokens": cfg.max_tokens,
            "cast": CAST, "context": CONTEXT, "total_calls": total, "baseline_comparison": a.baseline_comparison}
    Path(a.out).write_text(json.dumps({"meta": meta, "runs": records}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {a.out} total_calls={total}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
