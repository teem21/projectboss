from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_anon_key: str = ""
    frontend_url: str = "http://localhost:3000"
    secret_key: str = "change_this_in_production"

    # Agent settings
    orchestrator_model: str = "claude-opus-4-6"
    agent_model: str = "claude-sonnet-4-6"
    agent_timeout_seconds: int = 60
    max_agent_retries: int = 3


settings = Settings()
