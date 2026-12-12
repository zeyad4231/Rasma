"""Settings from .env, plus the model price table."""

from dataclasses import dataclass
from functools import lru_cache

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


@dataclass(frozen=True)
class Price:
    """USD per 1M tokens (standard tier). Verified 12 Dec 2026, see docs/decisions.md D7."""

    input: float
    cached_input: float
    output: float


PRICES: dict[str, Price] = {
    "gpt-6.1-sol": Price(input=2.00, cached_input=0.10, output=10.00),
    "gpt-6-luna": Price(input=0.10, cached_input=0.01, output=0.50),
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    openai_api_key: SecretStr = SecretStr("")
    strong_model: str = "gpt-6.1-sol"
    cheap_model: str = "gpt-6-luna"
    daily_usd_cap: float = 5.0
    per_user_daily_limit: int = 20
    max_upload_bytes: int = 10 * 1024 * 1024
    llm_timeout_s: float = 90.0

    @model_validator(mode="after")
    def _models_have_prices(self) -> "Settings":
        for model in (self.strong_model, self.cheap_model):
            if model not in PRICES:
                raise ValueError(f"No price for model {model!r}: add it to PRICES in config.py")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
