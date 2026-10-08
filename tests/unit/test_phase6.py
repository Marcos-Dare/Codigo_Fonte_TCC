# tests/unit/test_phase6.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
from datetime import datetime, timezone, timedelta
from app.scoring.recency_scorer import calculate_recency_score
from app.scoring.relevance_scorer import calculate_relevance_score
from app.database.connection import engine, SessionLocal, init_db
from app.database.models import Base, News, Asset, NewsAsset, Source, NewsAssetScore, SentimentAnalysis
from app.scoring.impact_scorer import calculate_and_save_impact_scores

@pytest.fixture(scope="module")
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    
    # Cria fonte de teste
    source = Source(name="Test Source", source_weight=1.0, collection_method="test")
    session.add(source)
    session.flush()
    
    # Cria ativo de teste
    asset = Asset(ticker="TEST4", company_name="Test Company", sector="Test")
    session.add(asset)
    session.flush()
    
    # Cria notícia de teste
    news = News(
        source_id=source.id,
        url="https://test.com/news1",
        canonical_url="https://test.com/news1",
        title="Test news about TEST4",
        published_at=datetime.now(timezone.utc),
        text="Test content about TEST4 company",
        content_hash="test123",
        scope="ASSET_SPECIFIC",
        is_valid=True
    )
    session.add(news)
    session.flush()
    
    # Cria vínculo notícia-ativo
    link = NewsAsset(
        news_id=news.id,
        asset_id=asset.id,
        match_type="ticker",
        match_score=1.0,
        is_direct_mention=True,
        is_title_mention=True,
        mention_count=1,
        is_primary_asset=True
    )
    session.add(link)
    
    # ✅ ADICIONADO: Cria análise de sentimento (necessário para calcular impacto)
    sentiment = SentimentAnalysis(
        news_id=news.id,
        model_name="test_model",
        label="POSITIVO",
        prob_positive=0.85,
        prob_neutral=0.10,
        prob_negative=0.05,
        sentiment_score=0.80,
        confidence_score=0.85
    )
    session.add(sentiment)
    
    session.commit()
    
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)

def test_recency_score_recent(setup_test_db):
    now = datetime.now(timezone.utc)
    score = calculate_recency_score(now, now)
    assert score == 1.0

def test_recency_score_old(setup_test_db):
    now = datetime.now(timezone.utc)
    old = now - timedelta(days=10)
    score = calculate_recency_score(old, now)
    assert score < 0.1

def test_relevance_score_high(setup_test_db):
    session = setup_test_db
    news = session.query(News).first()
    asset = session.query(Asset).first()
    
    score = calculate_relevance_score(news.id, asset.id, session)
    assert score > 0.5

def test_impact_scores_calculated(setup_test_db):
    session = setup_test_db
    calculate_and_save_impact_scores(session)
    
    scores = session.query(NewsAssetScore).all()
    assert len(scores) > 0
    assert scores[0].relevance_score is not None
    assert scores[0].recency_score is not None
    assert scores[0].impact_score is not None
    # O impacto deve ser positivo pois o sentimento é positivo
    assert scores[0].impact_score > 0