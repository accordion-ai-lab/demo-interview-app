from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_LLM_MODEL = "claude-opus-5-5"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
        hide_input_in_errors=True,
    )

    # Database configuration
    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_database: str = Field(default="recipebox", alias="POSTGRES_DB")

    def _build_postgres_url(self, *, driver: str) -> str:
        return (
            f"postgresql+{driver}://"
            f"{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_database}"
        )

    @property
    def sync_postgres_url(self) -> str:
        """Sync DB URL (psycopg2). Used by alembic."""
        return self._build_postgres_url(driver="psycopg2")

    @property
    def async_postgres_url(self) -> str:
        """Async DB URL (asyncpg). Used by the application."""
        return self._build_postgres_url(driver="asyncpg")

    # Web server
    api_port: int = 8100
    cors_origins: list[str] = ["http://localhost:3100", "http://127.0.0.1:3100"]

    # Recipe ingestion agent. "auto" uses Claude when a key is configured and the
    # offline heuristic extractor otherwise; "anthropic" and "fake" force one.
    llm_provider: str = "auto"
    llm_model: str = ""
    anthropic_api_key: str = ""

    @property
    def resolved_llm_model(self) -> str:
        return self.llm_model or DEFAULT_LLM_MODEL

    @property
    def public_base_url(self) -> str:
        """Where the API (and its bundled sample site) is reachable from a browser."""
        return f"http://localhost:{self.api_port}"


settings = Settings()
