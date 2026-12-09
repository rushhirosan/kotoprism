#!/usr/bin/env python3
"""UI確認用: モックAI応答で起動する開発サーバー。実APIは呼ばない（結果は固定のサンプル）。"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from conftest import MockClient  # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5055
    cfg = Config(api_key="mock", db_path=str(Path(tempfile.mkdtemp()) / "b.sqlite"), client_daily_limit=1000, daily_limit=1000)
    app = create_app(cfg, client=MockClient(char_over={"emotion": "happy"}))
    app.config["TEMPLATES_AUTO_RELOAD"] = True  # 起動したままでも index.html の変更を反映（app.js と食い違わない）
    app.run(port=port)
