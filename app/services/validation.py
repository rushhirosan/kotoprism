"""入力検証と、AI出力（非信頼データ）の契約・整合検証。"""
import json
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


def _check_evidence(items, text, where):
    for e in items:
        if e not in text:
            raise InvalidAIOutput(f"{where}: evidence が入力の完全一致部分文字列ではありません")


def validate_character(obj, expected_id, text):
    """個別生成1人分（AC-005, AC-006）。"""
    if not isinstance(obj, dict) or next(_CHARACTER.iter_errors(obj), None):
        raise InvalidAIOutput("character が契約に適合しません")
    if obj["id"] != expected_id:
        raise InvalidAIOutput("character の id が要求と一致しません")
    _check_evidence(obj["evidence"], text, expected_id)
    return obj


def validate_comparison(obj, cast_ids, text):
    """比較分析（キャスト集合・group整合・軸key一意・引用）。"""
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
