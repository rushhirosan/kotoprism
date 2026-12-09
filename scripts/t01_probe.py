#!/usr/bin/env python3
"""T01: さくらのAI Engine 疎通・構造化JSON検証プローブ。

既定はドライラン（通信しない・呼出計画のみ表示）。
実API呼出は --execute 指定時のみ。自動リトライなし。上限 --max-calls を超えない。
キーは環境変数 SAKURA_AI_API_KEY のみ。入力は固定の合成文のみ（個人情報なし）。
結果は stdout に JSON Lines（キー・Authorization は出力しない）。
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_dotenv():
    """app パッケージを import せずに .env を読む（Flask 非依存）。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("kp_config", ROOT / "app" / "config.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    mod.load_dotenv()


SYSTEM = (ROOT / "prompts" / "system.md").read_text(encoding="utf-8")
SCHEMA = json.loads((ROOT / "contracts" / "character.schema.json").read_text(encoding="utf-8"))
PERSONAS = {p["id"]: p for p in json.loads((ROOT / "data" / "personas.json").read_text(encoding="utf-8"))}

TEXT = "なるべく早く対応して"  # 固定12題の1つ
CAST = "ISTJ"


def user_message():
    p = PERSONAS[CAST]
    payload = {"id": CAST, "lens": p["lens"], "context": "none", "text": TEXT}
    return (
        "次のJSONデータを分析対象として、指定スキーマに適合するJSONのみを返してください。\n"
        f"schema: {json.dumps(SCHEMA, ensure_ascii=False)}\n"
        f"data: {json.dumps(payload, ensure_ascii=False)}"
    )


def base_body(model, **extra):
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user_message()},
        ],
        "max_tokens": 1500,
        "temperature": 0.7,
    }
    body.update(extra)
    return body


def plan(model):
    return [
        ("P1_plain_json", "プロンプトのみでJSON（response_format無し）", base_body(model)),
        ("P2_response_format_json_schema", "response_format=json_schema の受理可否",
         base_body(model, response_format={"type": "json_schema", "json_schema": {
             "name": "character", "schema": SCHEMA, "strict": True}})),
        ("P3_response_format_json_object", "response_format=json_object の受理可否",
         base_body(model, response_format={"type": "json_object"})),
        ("P4_reasoning_effort_low", "reasoning_effort=low の受理可否・速度",
         base_body(model, reasoning_effort="low")),
        ("P5_plain_json_repeat", "P1と同条件の再実行（形式安定性）", base_body(model)),
    ]


def call(base_url, key, body, timeout):
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode(), time.monotonic() - t0
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode(errors="replace"), time.monotonic() - t0
    except Exception as e:  # タイムアウト・接続失敗も明示的に記録（握りつぶさない）
        return None, {}, f"{type(e).__name__}: {e}", time.monotonic() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true", help="実APIを呼ぶ（明示承認後のみ）")
    ap.add_argument("--max-calls", type=int, default=0, help="呼出上限（承認済み予算）")
    ap.add_argument("--timeout", type=float, default=45)
    a = ap.parse_args()

    load_dotenv()
    base_url = os.environ.get("SAKURA_AI_BASE_URL", "https://api.ai.sakura.ad.jp/v1")
    model = os.environ.get("SAKURA_AI_MODEL", "gpt-oss-120b")
    steps = plan(model)
    print(f"# model={model} base_url={base_url} planned_calls={len(steps)}", file=sys.stderr)

    if not a.execute:
        for sid, desc, _ in steps:
            print(f"[dry-run] {sid}: {desc}")
        return 0
    if a.max_calls < len(steps):
        print(f"--max-calls({a.max_calls}) が計画呼出数({len(steps)})未満のため中止", file=sys.stderr)
        return 2
    key = os.environ.get("SAKURA_AI_API_KEY", "")
    if not key:
        print("SAKURA_AI_API_KEY 未設定（.env または環境変数）", file=sys.stderr)
        return 2

    for sid, desc, body in steps:
        status, headers, text, sec = call(base_url, key, body, a.timeout)
        rec = {"step": sid, "desc": desc, "status": status, "seconds": round(sec, 2),
               "rate_headers": {k: v for k, v in headers.items()
                                if k.lower().startswith(("x-ratelimit", "retry-after"))}}
        try:
            j = json.loads(text)
            rec["model_returned"] = j.get("model")
            rec["usage"] = j.get("usage")
            msg = (j.get("choices") or [{}])[0].get("message", {})
            rec["content"] = msg.get("content")
            rec["has_reasoning_field"] = any(k.startswith("reasoning") for k in msg)
            rec["error"] = j.get("error")
        except (ValueError, AttributeError):
            rec["raw"] = text[:500]
        print(json.dumps(rec, ensure_ascii=False))
        sys.stdout.flush()
        if status == 429:  # 連続送信しない
            print("429受信: 以降の呼出を中止", file=sys.stderr)
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
