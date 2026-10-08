# app/database/connection.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config.settings import settings
from app.database.models import Base
from app.utils.logger import logger

engine = create_engine(
    settings.DATABASE_URL, 
    echo=False, 
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    logger.info(f"Inicializando banco de dados em: {settings.DATABASE_URL}")
    Base.metadata.create_all(bind=engine)
    logger.info("Tabelas criadas/verificadas com sucesso.")

def get_session():
    return SessionLocal()