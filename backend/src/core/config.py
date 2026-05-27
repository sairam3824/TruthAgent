from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "info"
    openrouter_api_key: str | None = None
    tavily_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_referer: str = "https://truth-agent.local"
    openrouter_title: str = "TruthAgent"
    allowed_origins: str = "http://localhost:3000"
    trusted_hosts: str = "localhost,127.0.0.1"
    request_timeout_seconds: float = 45.0
    semantic_similarity_threshold: float = 0.74
    semantic_entropy_samples: int = 5
    arbitrator_max_concurrency: int = 6
    active_model_keys: str = (
        "gpt-4o,gpt-4.1,claude-sonnet-4,claude-3.7-sonnet,"
        "gemini-2.5-pro,gemini-2.5-flash,llama-3.3,deepseek-r1"
    )
    docs_enabled: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def trusted_host_list(self) -> list[str]:
        hosts = [host.strip() for host in self.trusted_hosts.split(",") if host.strip()]
        return hosts or ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
