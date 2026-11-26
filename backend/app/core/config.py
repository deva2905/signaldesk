from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Look for .env in the project root (signaldesk/.env)
ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://postgres:password@localhost:5434/signaldesk"
    llm_provider: str = "ollama"  # "ollama" locally, "groq" in cloud
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    ollama_embed_model: str = "all-minilm"
    groq_api_key: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=str(ROOT_ENV), extra="ignore")

    @property
    def sqlalchemy_database_url(self) -> str:
        # Cloud hosts (Neon/Render) often provide "postgresql://" or "postgres://"
        # Ensure SQLAlchemy 2.x uses psycopg2
        url = self.database_url
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg2://", 1)
        if url.startswith("postgresql://") and "+psycopg2" not in url:
            return url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return url

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()