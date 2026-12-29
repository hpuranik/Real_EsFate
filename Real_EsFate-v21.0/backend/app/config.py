from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from functools import lru_cache
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: str = "development"
    data_mode: str = "mock"
    database_url: str = "sqlite:///./urban_intelligence.db"
    cors_origins: str = "http://localhost:3000"
    admin_api_token: str = ""
    census_api_key: str = ""
    census_acs_year: int = 2024
    rate_limit_per_minute: int = 60
    @field_validator("data_mode")
    @classmethod
    def valid_mode(cls, value: str) -> str:
        if value not in {"mock", "live"}: raise ValueError("DATA_MODE must be mock or live")
        return value
    @property
    def allowed_origins(self): return [x.strip() for x in self.cors_origins.split(",") if x.strip()]
@lru_cache
def get_settings(): return Settings()
settings = get_settings()
