"""入力検証と、AI出力（非信頼データ）の契約・整合検証。"""
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent.parent
CONTEXTS = ("none", "work", "daily", "family")


class InvalidInput(ValueError):
    pass


class InvalidAIOutput(ValueError):
    pass


def _schema(name):
    return Draft202012Validator(json.loads((ROOT / "contracts" / name).read_text(encoding="utf-8")))


_CHARACTER = _schema("character.schema.json")
_COMPARISON = _schema("comparison.schema.json")
_RESULT = _schema("result.schema.json")
PERSONAS = {p["id"]: p for p in json.loads((ROOT / "data" / "personas.json").read_text(encoding="utf-8"))}


def validate_request(body, allow_full_cast=False):
    """POST /api/v1/perform の入力検証。上流呼出前に必ず通す（AC-001, AC-023）。"""
    if not isinstance(body, dict):
        raise InvalidInput("JSONオブジェクトが必要です")
    text = body.get("text")
    if not isinstance(text, str):
        raise InvalidInput("text は文字列で指定してください")
    text = text.strip()
    if not 1 <= len(text) <= 200:  # len(str) = Unicodeコードポイント数
        raise InvalidInput("text は1〜200文字で入力してください")
    context = body.get("context", "none")
    if context not in CONTEXTS:
        raise InvalidInput("context が不正です")
    ids = body.get("cast_ids")
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        raise InvalidInput("cast_ids は文字列の配列で指定してください")
    if len(set(ids)) != len(ids):
        raise InvalidInput("cast_ids に重複があります")
    if any(i not in PERSONAS for i in ids):
        raise InvalidInput("未知のキャストIDがあります")
    if len(ids) != 4 and not (len(ids) == 16 and allow_full_cast):
        raise InvalidInput("キャストは4人を選択してください")
    fp = body.get("replay_fingerprint")
    if fp is not None and not isinstance(fp, str):
        raise InvalidInput("replay_fingerprint が不正です")
    return text, context, ids, fp


_EMOTIONS = frozenset({"neutral", "curious", "confused", "happy", "concerned", "focused"})
_ICONS = frozenset({"think", "ask", "create", "share", "wait", "other"})
_CHAR_KEYS = frozenset({
    "id", "interpretation", "emotion", "action", "reason",
    "emotion_label", "outcome", "action_icon", "evidence",
})
_CHAR_MAX = {
    "interpretation": 100, "action": 120, "reason": 150,
    "emotion_label": 40, "outcome": 120,
}
_AXIS_KEY_RE = re.compile(
    r"^(deadline|deliverable|audience|channel|scope|quality|priority|meaning|other_[a-z0-9_]{1,24})$"
)


def _unique_evidence(items, text):
    """入力の完全一致部分文字列だけを順序維持で残す（ADR-0005）。"""
    out, seen = [], set()
    if not isinstance(items, list):
        return out
    for e in items:
        if isinstance(e, str) and e and e in text and e not in seen:
            out.append(e)
            seen.add(e)
            if len(out) >= 4:
                break
    return out


def _clip(s, n):
    return s if not isinstance(s, str) or len(s) <= n else s[:n]


def _unwrap_character(obj):
    """余計な包み（character/data/result がオブジェクトのとき）を1段だけ外す。"""
    if not isinstance(obj, dict):
        return obj
    if "interpretation" in obj and "id" in obj:
        return obj
    for k in ("character", "data", "result", "output", "response"):
        inner = obj.get(k)
        if isinstance(inner, dict) and ("interpretation" in inner or "id" in inner):
            return inner
    return obj


def normalize_character(obj, text):
    """検証前の正規化。壊しきれない場合はそのまま返し、後段で拒否する。"""
    obj = _unwrap_character(obj)
    if not isinstance(obj, dict):
        return obj
    o = {k: obj[k] for k in _CHAR_KEYS if k in obj}
    for k, n in _CHAR_MAX.items():
        if k in o:
            o[k] = _clip(o[k], n)
    if o.get("emotion") not in _EMOTIONS:
        o["emotion"] = "neutral"
    if o.get("action_icon") not in _ICONS:
        o["action_icon"] = "other"
    o["evidence"] = _unique_evidence(o.get("evidence"), text)
    return o


def normalize_comparison(obj, text):
    if isinstance(obj, dict) and "axes" not in obj:
        for k in ("comparison", "data", "result", "output", "response"):
            inner = obj.get(k)
            if isinstance(inner, dict) and "axes" in inner:
                obj = inner
                break
    if not isinstance(obj, dict) or not isinstance(obj.get("axes"), list):
        return obj
    axes = []
    seen_keys = set()
    for axis in obj["axes"]:
        if not isinstance(axis, dict):
            continue
        key = axis.get("key")
        if not isinstance(key, str) or not _AXIS_KEY_RE.match(key) or key in seen_keys:
            continue
        seen_keys.add(key)
        cells_in = axis.get("cells")
        if not isinstance(cells_in, list):
            continue
        cells = []
        for c in cells_in:
            if not isinstance(c, dict):
                continue
            cell = {k: c[k] for k in ("id", "value", "state", "group") if k in c}
            if "value" in cell:
                cell["value"] = _clip(cell["value"], 100)
            state = cell.get("state")
            if state in ("unknown", "not_applicable"):
                cell["group"] = None
            elif state == "known" and not (isinstance(cell.get("group"), str) and cell["group"]):
                cell["group"] = "same"
            if isinstance(cell.get("group"), str):
                cell["group"] = _clip(cell["group"], 40)
            cells.append(cell)
        axes.append({
            "key": key,
            "label": _clip(axis.get("label") if isinstance(axis.get("label"), str) else key, 40) or key,
            "evidence": _unique_evidence(axis.get("evidence"), text),
            "cells": cells,
        })
        if len(axes) >= 6:
            break
    return {"axes": axes}


def _check_evidence(items, text, where):
    for e in items:
        if e not in text:
            raise InvalidAIOutput(f"{where}: evidence が入力の完全一致部分文字列ではありません")


def validate_character(obj, expected_id, text):
    """個別生成1人分（AC-005, AC-006）。正規化後に契約検証。"""
    obj = normalize_character(obj, text)
    if not isinstance(obj, dict) or next(_CHARACTER.iter_errors(obj), None):
        raise InvalidAIOutput("character が契約に適合しません")
    if obj["id"] != expected_id:
        raise InvalidAIOutput("character の id が要求と一致しません")
    _check_evidence(obj["evidence"], text, expected_id)
    return obj


def validate_comparison(obj, cast_ids, text):
    """比較分析（キャスト集合・group整合・軸key一意・引用）。"""
    obj = normalize_comparison(obj, text)
    if not isinstance(obj, dict) or next(_COMPARISON.iter_errors(obj), None):
        raise InvalidAIOutput("comparison が契約に適合しません")
    keys = [a["key"] for a in obj["axes"]]
    if len(set(keys)) != len(keys):
        raise InvalidAIOutput("comparison の軸keyが重複しています")
    for axis in obj["axes"]:
        _check_evidence(axis["evidence"], text, axis["key"])
        ids = [c["id"] for c in axis["cells"]]
        if sorted(ids) != sorted(cast_ids):
            raise InvalidAIOutput(f"{axis['key']}: セルが選択キャストと一致しません")
        for c in axis["cells"]:
            known = c["state"] == "known"
            if known and not (isinstance(c["group"], str) and c["group"]):
                raise InvalidAIOutput(f"{axis['key']}: known には非空の group が必要です")
            if not known and c["group"] is not None:
                raise InvalidAIOutput(f"{axis['key']}: unknown/not_applicable の group は null です")
    return obj


def validate_result(result):
    if next(_RESULT.iter_errors(result), None):
        raise InvalidAIOutput("公開結果が契約に適合しません")
    return result
