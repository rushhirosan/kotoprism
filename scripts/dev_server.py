#!/usr/bin/env python3
"""実API接続の開発サーバー。.env の SAKURA_AI_API_KEY を使う（モックではない）。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5055
    cfg = Config.from_env()
    if not cfg.api_key:
        print("SAKURA_AI_API_KEY 未設定（.env または環境変数）", file=sys.stderr)
        sys.exit(2)
    # キー本体は出さない
    print(f"listening http://127.0.0.1:{port} model={cfg.model}", file=sys.stderr)
    app = create_app(cfg)
    app.config["TEMPLATES_AUTO_RELOAD"] = True  # 起動したままでも index.html の変更を反映（app.js と食い違わない）
    app.run(port=port)
