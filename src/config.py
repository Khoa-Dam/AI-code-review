from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # OpenAI hoặc proxy tương thích (9router, etc.)
    openai_api_key: str
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o"

    # GitHub
    github_token: str
    github_webhook_secret: str

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_review"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LinkedIn
    linkedin_access_token: str = ""

    # Twitter
    twitter_api_key: str = ""
    twitter_api_secret: str = ""
    twitter_access_token: str = ""
    twitter_access_token_secret: str = ""

    # App
    app_env: str = "development"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
