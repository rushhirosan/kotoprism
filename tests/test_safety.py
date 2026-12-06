"""T06: ログ・秘密・same-origin・障害時の安全性 (AC-007/019/020/021相当)。"""
import json
import logging

from conftest import CAST, TEXT, MockClient, body
from app.services.sakura import UpstreamError

SECRET_IP = "203.0.113.77"


def post(app, payload, **kw):
    return app.test_client().post("/api/v1/perform", json=payload, environ_base={"REMOTE_ADDR": SECRET_IP}, **kw)


def test_logs_contain_no_input_output_key_or_raw_ip(make_app, cfg, caplog, tmp_path):
    caplog.set_level(logging.DEBUG)
    cfg.api_key = "sk-SECRET-KEY-VALUE"
    secret_text = "山田太郎の電話は090-1234-5678"
    ok_app, _ = make_app()
    post(ok_app, body(text=secret_text))
    post(ok_app, body(text="あ" * 300))  # 400
    # 想定外例外（本文を含むメッセージ）でも本文を残さない
    class Boom(MockClient):
        def chat(self, s, u, t):
            raise RuntimeError(f"boom {secret_text} {cfg.api_key}")
    boom_app, _ = make_app(Boom())
    r = post(boom_app, body(text=secret_text))
    assert r.status_code == 502 and r.json["error"]["code"] == "UPSTREAM_FAILURE"
    assert secret_text not in r.get_data(as_text=True)
    for bad in (secret_text, "090-1234-5678", "sk-SECRET-KEY-VALUE", SECRET_IP, "期限と枚数が明確な依頼"):
        assert bad not in caplog.text
    # DBにも本文・生IPを保存しない
    import sqlite3
    dump = "\n".join(str(r) for t in ("totals", "clients") for r in sqlite3.connect(cfg.db_path).execute(f"SELECT * FROM {t}"))
    assert SECRET_IP not in dump and secret_text not in dump


def test_cross_origin_rejected_same_origin_allowed(make_app):
    app, client = make_app()
    c = app.test_client()
    r = c.post("/api/v1/perform", json=body(), headers={"Origin": "https://evil.example"})
    assert r.status_code == 400 and r.json["error"]["code"] == "INVALID_INPUT" and client.calls == []
    r = c.post("/api/v1/perform", json=body(), headers={"Origin": "http://localhost"})
    assert r.status_code == 200


def test_security_headers_and_no_key_in_pages(make_app, cfg):
    cfg.api_key = "sk-SECRET-KEY-VALUE"
    app, _ = make_app()
    r = app.test_client().get("/")
    csp = r.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp and "unsafe-inline" not in csp and "unsafe-eval" not in csp
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    for path in ("/", "/static/app.js", "/static/avatars.js", "/static/style.css"):
        assert "sk-SECRET" not in app.test_client().get(path).get_data(as_text=True)
    # lens(視点設定)と4文字コード表示名は公開ページの表示テキストに含めない
    page = r.get_data(as_text=True)
    assert "内省して考える" not in page


def test_error_format_and_request_id(make_app):
    app, _ = make_app(MockClient(error=UpstreamError("UPSTREAM_TIMEOUT", "x")))
    r = post(app, body())
    assert set(r.json) == {"error", "request_id"} and set(r.json["error"]) == {"code", "message"}
    assert r.json["request_id"]


def test_branding_has_no_old_name(make_app):
    app, _ = make_app()
    html = app.test_client().get("/").get_data(as_text=True)
    assert "コトプリズム" in html and "KotoPrism" in html and "Misunderstanding" not in html and "誤解シアター" not in html


def test_client_identity_uses_forwarded_for_only_when_trusted(cfg, tmp_path):
    import dataclasses
    from app import create_app

    def run(trust, db):
        c = dataclasses.replace(cfg, client_daily_limit=5, daily_limit=100, trust_proxy=trust, db_path=str(tmp_path / db))
        cl = create_app(c, client=MockClient()).test_client()
        return [cl.post("/api/v1/perform", json=body(), headers={"X-Forwarded-For": ip}).status_code
                for ip in ("1.1.1.1", "2.2.2.2")]

    assert run(False, "a.sqlite") == [200, 429]  # 非信頼: ヘッダ偽装で上限を回避できない
    assert run(True, "b.sqlite") == [200, 200]    # 信頼済みプロキシ: XFFごとに別クライアント
