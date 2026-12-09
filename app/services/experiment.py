"""上演の生成フロー: 個別4人（他キャスト情報を渡さない）→ 比較分析1回。"""
import hashlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import validation as v
from .sakura import UpstreamError

PROMPT_VERSION = "v0.3"  # ADR-0007: 個別生成 v0.3 / 比較 v0.2
ROOT = v.ROOT
SYSTEM = (ROOT / "prompts" / "system.md").read_text(encoding="utf-8")
COMPARISON_SYSTEM = (ROOT / "prompts" / "comparison.md").read_text(encoding="utf-8")
CHARACTER_SCHEMA = (ROOT / "contracts" / "character.schema.json").read_text(encoding="utf-8")
COMPARISON_SCHEMA = (ROOT / "contracts" / "comparison.schema.json").read_text(encoding="utf-8")
CAST_VERSION = hashlib.sha256((ROOT / "data" / "personas.json").read_bytes()).hexdigest()[:12]


class GenerationError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def fingerprint(cfg, context, cast_ids):
    """本文を含まない正規化JSONのSHA-256。"""
    cond = {"model": cfg.model, "prompt_version": PROMPT_VERSION, "cast_version": CAST_VERSION,
            "context": context, "cast_ids": list(cast_ids), "mode": cfg.generation_mode,
            "params": {"temperature": cfg.temperature, "max_tokens": cfg.max_tokens}}
    return hashlib.sha256(json.dumps(cond, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def character_user_prompt(cast_id, context, text):
    """個別生成: 当人の設定と入力のみ。他キャストの設定・出力は含めない（AC-025）。"""
    data = {"id": cast_id, "lens": v.PERSONAS[cast_id]["lens"], "context": context, "text": text}
    # 「分析」だけだと {"result":[]} を返す事例があるため、返す形を明示（system.md v0.2 は維持）
    return (
        "data の人物視点で、schema のキーをすべて持つ JSON オブジェクトを1つだけ返してください。"
        "配列や result/data での包みは禁止。evidence は text の完全一致部分文字列のみ（なければ []）。\n"
        f"schema: {CHARACTER_SCHEMA}\ndata: {json.dumps(data, ensure_ascii=False)}"
    )


def comparison_user_prompt(context, text, characters):
    data = {"context": context, "text": text, "results": characters}
    return (
        "data の仮想結果を比較し、schema に適合する JSON オブジェクトを1つだけ返してください。"
        "配列や result での包みは禁止。軸がなければ {\"axes\":[]}。evidence は text の完全一致部分文字列のみ。\n"
        f"schema: {COMPARISON_SCHEMA}\ndata: {json.dumps(data, ensure_ascii=False)}"
    )


def parse_json(raw):
    s = (raw or "").strip()
    if not s:
        raise v.InvalidAIOutput("AI出力が空です")
    if s.startswith("```"):  # コードフェンスのみ許容。それ以外の不正は破棄
        s = s.strip("`")
        s = s[4:] if s.lower().startswith("json") else s
        s = s.strip()
    try:
        obj = json.loads(s)
    except ValueError:
        # 前後の余分な文字がある場合、最初のオブジェクトだけ試す（比較応答のゆらぎ）
        a, b = s.find("{"), s.rfind("}")
        if a < 0 or b <= a:
            raise v.InvalidAIOutput("AI出力がJSONではありません") from None
        try:
            obj = json.loads(s[a : b + 1])
        except ValueError:
            raise v.InvalidAIOutput("AI出力がJSONではありません") from None
    if not isinstance(obj, dict):
        raise v.InvalidAIOutput("AI出力がJSONオブジェクトではありません")
    return obj


class Generator:
    def __init__(self, cfg, client):
        self.cfg, self.client = cfg, client

    def _call(self, system, user, deadline, counter):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise UpstreamError("UPSTREAM_TIMEOUT", "deadline exceeded")
        counter.add()  # 送信した呼出は失敗も消費扱い
        return self.client.chat(system, user, min(self.cfg.upstream_timeout, remaining))

    def run(self, text, context, cast_ids, counter):
        deadline = time.monotonic() + self.cfg.total_deadline
        try:
            def one(cid):
                raw = self._call(SYSTEM, character_user_prompt(cid, context, text), deadline, counter)
                return v.validate_character(parse_json(raw), cid, text)

            with ThreadPoolExecutor(max_workers=self.cfg.max_parallel) as ex:
                futures = [ex.submit(one, cid) for cid in cast_ids]
                characters = [f.result() for f in futures]
            raw = self._call(COMPARISON_SYSTEM, comparison_user_prompt(context, text, characters), deadline, counter)
            comparison = v.validate_comparison(parse_json(raw), cast_ids, text)
            return v.validate_result({"characters": characters, "comparison": comparison})
        except UpstreamError as e:
            raise GenerationError(e.code, "AIサービスの呼出に失敗しました。手動で再試行してください") from None
        except v.InvalidAIOutput as e:
            # e は契約違反の短文のみ（AI本文を含まない）。ログ用に code へ載せず message は固定。
            raise GenerationError("INVALID_AI_OUTPUT", "AI出力が不正でした。手動で再試行してください") from e


class SentCounter:
    def __init__(self):
        self.n, self._lock = 0, threading.Lock()

    def add(self):
        with self._lock:
            self.n += 1
