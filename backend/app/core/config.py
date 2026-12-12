from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    app_name: str = "Autonomous AI Product & Engineering Agent"
    api_v1_prefix: str = "/api/v1"
    llm_provider: str = "mock"
    llm_model: str = ""
    database_url: str = "sqlite:///./agent.db"
    embedding_provider: str = ""
    embedding_model: str = ""
    knowledge_stale_days: int = 180
    api_access_token: str = ""
    auth_secret: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="APP_",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
