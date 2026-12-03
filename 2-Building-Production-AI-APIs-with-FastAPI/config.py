from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Application name
    app_name: str = "Production AI API"

    # Current environment
    environment: str = "development"

    # No default:
    # should come from environment/.env
    llm_api_key: str

    # LLM model name
    llm_model: str = "demo-model"
    
    # load variables from .env
    model_config=SettingsConfigDict(
        env_file='.env'
    )

# return Settings
settings = Settings()
