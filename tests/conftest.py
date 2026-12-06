import json
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from app.services.sakura import UpstreamError  # noqa: E402

TEXT = "金曜日15時までに3枚の資料をチーム全員にメールで送って"
CAST = ["INTJ", "INFP", "ISTJ", "ESTP"]


def character(cid, **over):
    d = {"id": cid, "interpretation": "期限と枚数が明確な依頼", "emotion": "focused",
         "action": "資料を作る", "reason": "指示が具体的", "emotion_label": "落ち着き",
         "outcome": "期限内に送付", "action_icon": "create", "evidence": ["金曜日15時まで"]}
    d.update(over)
    return d


def comparison(ids, **over):
    d = {"axes": [{"key": "deadline", "label": "期限", "evidence": ["金曜日15時まで"],
                   "cells": [{"id": i, "value": "金曜15時", "state": "known", "group": "fri15"} for i in ids]}]}
    d.update(over)
    return d


class MockClient:
    """実APIではない。prompt内容を記録し、プログラム可能な応答を返す。"""

    def __init__(self, char_over=None, comparison_obj=None, raw=None, error=None):
        self.calls, self.lock = [], threading.Lock()
        self.char_over, self.comparison_obj, self.raw, self.error = char_over or {}, comparison_obj, raw, error

    def chat(self, system, user, timeout):
        with self.lock:
            self.calls.append((system, user, timeout))
        if self.error:
            raise self.error
        if self.raw is not None:
            return self.raw
        data = json.loads(user.split("data: ", 1)[1])
        if "results" in data:
            ids = [r["id"] for r in data["results"]]
            default = comparison(ids)
            default["axes"][0]["evidence"] = [data["text"][:2]]
            return json.dumps(self.comparison_obj or default, ensure_ascii=False)
        ev = {"evidence": [data["text"][:2]]}  # 入力の完全一致部分文字列
        return json.dumps(character(data["id"], **{**ev, **self.char_over}), ensure_ascii=False)


@pytest.fixture
def cfg(tmp_path):
    return Config(api_key="test", db_path=str(tmp_path / "b.sqlite"), rate_limit_secret="s")


@pytest.fixture
def make_app(cfg):
    def _make(client=None, **cfg_over):
        for k, val in cfg_over.items():
            setattr(cfg, k, val)
        client = client or MockClient()
        return create_app(cfg, client=client), client
    return _make


def body(**over):
    d = {"text": TEXT, "context": "work", "cast_ids": CAST}
    d.update(over)
    return d
