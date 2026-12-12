import uuid
from urllib.parse import urlparse

from flask import Blueprint, current_app, jsonify, render_template, request

from .services import validation as v
from .services.budget import BudgetDenied
from .services.experiment import GenerationError, Generator, SentCounter, fingerprint

bp = Blueprint("api", __name__)
CALLS_PER_PERFORM = 4  # 個別4のみ（比較は ADR-0010 で廃止）


def _error(code, message, status, rid):
    return jsonify({"error": {"code": code, "message": message}, "request_id": rid}), status


@bp.get("/")
def index():
    # 公開してよいのは表示名とアバター定義のみ（lens・4文字コードは渡さない）
    cast = [{"id": p["id"], "display_name": p["display_name"], "avatar": p["avatar"]} for p in v.PERSONAS.values()]
    return render_template("index.html", cast=cast)


@bp.get("/healthz")
def healthz():
    return jsonify({"status": "ok"})  # AI呼出なし


@bp.post("/api/v1/perform")
def perform():
    rid = uuid.uuid4().hex
    cfg = current_app.config["KP"]
    origin = request.headers.get("Origin")
    if origin and urlparse(origin).netloc != request.host:  # same-origin のみ
        return _error("INVALID_INPUT", "不正なリクエスト元です", 400, rid)
    if not request.is_json:
        return _error("INVALID_INPUT", "JSONで送信してください", 400, rid)
    try:
        text, context, cast_ids, replay_fp = v.validate_request(request.get_json(silent=True), cfg.enable_full_cast)
    except v.InvalidInput as e:
        return _error("INVALID_INPUT", str(e), 400, rid)

    fp = fingerprint(cfg, context, cast_ids)
    if replay_fp is not None and replay_fp != fp:
        return _error("CONDITIONS_CHANGED", "聞き直しの条件が変わりました。新しい実験として実行してください", 409, rid)

    # 上流通信の前に全呼出枠を原子的に予約
    n = CALLS_PER_PERFORM if len(cast_ids) == 4 else len(cast_ids)
    budget = current_app.config["BUDGET"]
    try:
        token = budget.reserve(request.remote_addr or "unknown", n)
    except BudgetDenied as e:
        return _error(e.code, "利用上限に達しました。時間をおいてお試しください", 429, rid)

    counter = SentCounter()
    try:
        result = Generator(cfg, current_app.config["CLIENT"]).run(text, context, cast_ids, counter)
    except GenerationError as e:
        budget.release(token, n - counter.n)
        status = {"UPSTREAM_LIMIT": 429, "UPSTREAM_TIMEOUT": 504}.get(e.code, 502)
        cause = type(e.__cause__).__name__ if e.__cause__ else ""
        detail = str(e.__cause__) if isinstance(e.__cause__, v.InvalidAIOutput) else ""
        # AI本文は載せない。契約違反の短文または型名のみ。
        current_app.logger.warning("perform gen err rid=%s code=%s cause=%s detail=%s", rid, e.code, cause, detail)
        return _error(e.code, str(e), status, rid)
    except Exception as e:
        budget.release(token, n - counter.n)
        # 入力・出力・例外メッセージ（本文を含み得る）は記録しない。型名のみ。
        current_app.logger.error("perform failed rid=%s type=%s", rid, type(e).__name__)
        return _error("UPSTREAM_FAILURE", "内部エラーが発生しました", 502, rid)
    budget.release(token, n - counter.n)
    return jsonify({"request_id": rid, "result": result, "conditions_fingerprint": fp})
