from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./fluxo_caixa.db"
    DATABASE_URL_SYNC: str = "sqlite:///./fluxo_caixa.db"
    EVOLUTION_API_URL: str = "http://localhost:8080"
    EVOLUTION_API_KEY: str = ""
    WHATSAPP_INSTANCE: str = "fluxo-caixa"
    WHATSAPP_ADMIN_NUMBERS: str = ""
    SECRET_KEY: str = "change-me-in-production"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
