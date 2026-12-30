from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Agro Project"
    secret_key: str = "change-me-in-production"
    gemini_api_key: str = ""
    database_url: str = "sqlite:///./agro_project.db"
    access_token_expire_minutes: int = 1440

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
