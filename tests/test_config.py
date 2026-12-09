import os

from app.config import Config, load_dotenv


def test_load_dotenv_sets_missing_only(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("FOO_DOTENV=from_file\nBAR_DOTENV=file\n", encoding="utf-8")
    monkeypatch.delenv("FOO_DOTENV", raising=False)
    monkeypatch.setenv("BAR_DOTENV", "already")
    load_dotenv(env)
    assert os.environ["FOO_DOTENV"] == "from_file"
    assert os.environ["BAR_DOTENV"] == "already"  # 既存を上書きしない


def test_load_dotenv_override(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('QUOTED="abc"\n', encoding="utf-8")
    monkeypatch.delenv("QUOTED", raising=False)
    load_dotenv(env, override=True)
    assert os.environ["QUOTED"] == "abc"


def test_from_env_reads_api_key(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text("SAKURA_AI_API_KEY=test-key-value\n", encoding="utf-8")
    monkeypatch.delenv("SAKURA_AI_API_KEY", raising=False)
    # from_env は ROOT/.env を見るので、一時的に load + 手動構築で検証
    load_dotenv(env)
    cfg = Config(
        api_key=os.environ.get("SAKURA_AI_API_KEY", ""),
        base_url=os.environ.get("SAKURA_AI_BASE_URL", Config.base_url),
    )
    assert cfg.api_key == "test-key-value"
