from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_file_encoding="utf-8")

    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    content_agent_default_language: str = "en"
    content_agent_review_strictness: str = "standard"
    content_agent_use_crawl4ai: bool = True


settings = Settings()
