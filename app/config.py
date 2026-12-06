import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    api_key: str = ""
    base_url: str = "https://api.ai.sakura.ad.jp/v1"
    model: str = "gpt-oss-120b"
    monthly_limit: int = 2700
    daily_limit: int = 90
    client_daily_limit: int = 10
    rate_limit_secret: str = ""
    generation_mode: str = "individual"
    enable_full_cast: bool = False
    db_path: str = str(ROOT / "data" / "budget.sqlite")
    total_deadline: float = 90.0
    upstream_timeout: float = 45.0
    max_parallel: int = 4
    temperature: float = 0.7
    max_tokens: int = 1500
    trust_proxy: bool = False  # 信頼済みNginx背後でのみ true（X-Forwarded-Forを1段信頼）

    @classmethod
    def from_env(cls) -> "Config":
        e = os.environ
        return cls(
            api_key=e.get("SAKURA_AI_API_KEY", ""),
            base_url=e.get("SAKURA_AI_BASE_URL", cls.base_url),
            model=e.get("SAKURA_AI_MODEL", cls.model),
            monthly_limit=int(e.get("MONTHLY_REQUEST_LIMIT", cls.monthly_limit)),
            daily_limit=int(e.get("DAILY_REQUEST_LIMIT", cls.daily_limit)),
            client_daily_limit=int(e.get("CLIENT_DAILY_LIMIT", cls.client_daily_limit)),
            rate_limit_secret=e.get("RATE_LIMIT_SECRET", ""),
            generation_mode=e.get("GENERATION_MODE", cls.generation_mode),
            enable_full_cast=e.get("ENABLE_FULL_CAST", "false").lower() == "true",
            db_path=e.get("BUDGET_DB_PATH", cls.db_path),
            trust_proxy=e.get("TRUST_PROXY", "false").lower() == "true",
        )
