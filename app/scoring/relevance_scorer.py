# app/scoring/relevance_scorer.py
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database.models import NewsAsset, News
from app.config.scoring_config import RELEVANCE_WEIGHTS
from app.utils.logger import logger

def calculate_relevance_score(news_id: int, asset_id: int, session: Session) -> float:
    """
    Calcula a relevância de uma notícia para um ativo específico.
    
    Fatores:
    - Menção no título
    - Tipo de match (ticker vs alias)
    - Confiança do match
    - Escopo da notícia (ASSET_SPECIFIC vs MACRO)
    """
    # Busca o link news-asset
    link = session.execute(
        select(NewsAsset)
        .where(NewsAsset.news_id == news_id, NewsAsset.asset_id == asset_id)
    ).scalar_one_or_none()
    
    if not link:
        return 0.0
    
    # Busca a notícia para verificar escopo
    news = session.execute(
        select(News).where(News.id == news_id)
    ).scalar_one()
    
    score = 0.0
    
    # Fator 1: Menção no título
    if link.is_title_mention:
        score += RELEVANCE_WEIGHTS["title_mention"]
    
    # Fator 2: Tipo de match
    if link.match_type == "ticker":
        score += RELEVANCE_WEIGHTS["ticker_match"]
    elif link.match_type == "alias":
        score += RELEVANCE_WEIGHTS["alias_match"]
    
    # Fator 3: Confiança do match
    if link.match_score >= 0.8:
        score += RELEVANCE_WEIGHTS["high_confidence"]
    
    # Fator 4: Ajuste por escopo
    # Se a notícia é MACRO, reduz a relevância para ativos específicos
    if news.scope == "MACRO":
        score *= 0.5
    elif news.scope == "SECTOR":
        score *= 0.7
    
    # Normaliza para [0, 1]
    score = min(1.0, score)
    
    return round(score, 4)