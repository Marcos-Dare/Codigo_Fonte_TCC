# app/config/settings.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

class Settings(BaseSettings):
    # Configuração moderna do Pydantic V2
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore" # Ignora variáveis no .env que não estão neste modelo
    )

    # Database
    DATABASE_URL: str = "sqlite:///./data/finance_sentiment.db"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./data/logs/system.log"
    
    # Environment
    ENVIRONMENT: str = "development"
    
    # Execução
    BATCH_SIZE: int = 100
    
    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    LOG_DIR: Path = DATA_DIR / "logs"

settings = Settings()

# Garante que os diretórios de dados e logs existam
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.LOG_DIR.mkdir(parents=True, exist_ok=True)