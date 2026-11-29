
import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class APIConfig:
    provider: str
    base_url: str
    api_key: str
    timeout: int = 30
    daily_limit: int = 100


def load_api_config() -> APIConfig:

    provider = os.getenv("API_PROVIDER", "api_football")
    base_url = os.getenv("API_FOOTBALL_BASE_URL")
    api_key = os.getenv("API_FOOTBALL_KEY")

    if not base_url:
        raise ValueError("API base URL is missing.")

    if not api_key:
        raise ValueError("API key is missing.")

    return APIConfig(
        provider=provider,
        base_url=base_url.rstrip("/"),
        api_key=api_key,
    )
