# tests/unit/test_phase2.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
from datetime import datetime, timezone
from sqlalchemy import select
from app.database.connection import engine, SessionLocal, init_db
from app.database.models import Base, News, Source
from app.database.seed import seed_initial_data

@pytest.fixture(scope="module")
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    seed_initial_data(session)
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)

def test_news_insertion(setup_test_db):
    session = setup_test_db
    
    # Pega uma fonte qualquer
    source = session.execute(select(Source)).scalars().first()
    assert source is not None
    
    # Insere uma notícia manual simulando o pipeline
    news = News(
        source_id=source.id,
        url="https://teste.com/noticia-1",
        canonical_url="https://teste.com/noticia-1",
        title="Petrobras anuncia novos investimentos",
        text="A Petrobras anunciou hoje um grande volume de investimentos...",
        published_at=datetime.now(timezone.utc),
        content_hash="hash123",
        is_valid=True
    )
    session.add(news)
    session.commit()
    
    # Verifica se foi salva
    saved_news = session.execute(select(News).where(News.url == "https://teste.com/noticia-1")).scalar_one()
    assert saved_news.title == "Petrobras anuncia novos investimentos"
    assert saved_news.is_valid is True