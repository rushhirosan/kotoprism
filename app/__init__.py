from flask import Flask, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .routes import bp
from .services.budget import Budget
from .services.sakura import SakuraClient


def create_app(config=None, client=None, budget=None):
    """client/budget はテスト用に注入可能。"""
    cfg = config or Config.from_env()
    app = Flask(__name__)
    app.config["KP"] = cfg
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024  # 8KiB
    app.config["CLIENT"] = client or SakuraClient(cfg.api_key, cfg.base_url, cfg.model, cfg.temperature, cfg.max_tokens)
    app.config["BUDGET"] = budget or Budget(cfg.db_path, cfg.monthly_limit, cfg.daily_limit,
                                            cfg.client_daily_limit, cfg.rate_limit_secret)
    if cfg.trust_proxy:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.register_blueprint(bp)

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    @app.errorhandler(413)
    def too_large(_):
        return jsonify({"error": {"code": "INVALID_INPUT", "message": "リクエストが大きすぎます"}, "request_id": None}), 400

    return app
