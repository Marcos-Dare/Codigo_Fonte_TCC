# app/scoring/impact_scorer.py
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database.models import NewsAsset, SentimentAnalysis, Source, News
from app.scoring.recency_scorer import calculate_recency_score
from app.scoring.event_importance import calculate_event_importance
from app.scoring.relevance_scorer import calculate_relevance_score
from app.database.models import NewsAssetScore
from app.utils.logger import logger

def calculate_and_save_impact_scores(session: Session):
    """
    Calcula e salva os scores de impacto para todos os pares notícia-ativo.
    """
    logger.info("Calculando scores de impacto para todos os pares notícia-ativo...")
    
    # Busca todos os vínculos notícia-ativo
    links = session.execute(
        select(NewsAsset)
    ).scalars().all()
    
    total_processed = 0
    total_skipped = 0
    
    for link in links:
        try:
            # Verifica se já existe score para este par
            existing = session.execute(
                select(NewsAssetScore)
                .where(NewsAssetScore.news_id == link.news_id, NewsAssetScore.asset_id == link.asset_id)
            ).scalar_one_or_none()
            
            if existing:
                total_skipped += 1
                continue
            
            # Busca sentimento da notícia
            sentiment = session.execute(
                select(SentimentAnalysis)
                .where(SentimentAnalysis.news_id == link.news_id)
            ).scalar_one_or_none()
            
            if not sentiment:
                logger.warning(f"Sem sentimento para news_id={link.news_id}, pulando...")
                total_skipped += 1
                continue
            
            # Busca a notícia para obter data e fonte
            news = session.execute(
                select(News).where(News.id == link.news_id)
            ).scalar_one()
            
            # Busca peso da fonte
            source = session.execute(
                select(Source).where(Source.id == news.source_id)
            ).scalar_one()
            
            # Calcula todos os componentes
            relevance = calculate_relevance_score(link.news_id, link.asset_id, session)
            recency = calculate_recency_score(news.published_at)
            event_importance = calculate_event_importance(link.news_id, session)
            source_weight = source.source_weight
            
            # Fórmula de impacto
            # impact = sentiment * relevance * confidence * recency * event_importance * source_weight
            impact_score = (
                sentiment.sentiment_score
                * relevance
                * sentiment.confidence_score
                * recency
                * event_importance
                * source_weight
            )
            
            # Salva no banco
            score_entry = NewsAssetScore(
                news_id=link.news_id,
                asset_id=link.asset_id,
                sentiment_score=sentiment.sentiment_score,
                confidence_score=sentiment.confidence_score,
                relevance_score=relevance,
                event_importance=event_importance,
                source_weight=source_weight,
                recency_score=recency,
                impact_score=impact_score
            )
            session.add(score_entry)
            total_processed += 1
            
        except Exception as e:
            logger.error(f"Erro ao calcular impacto para news_id={link.news_id}, asset_id={link.asset_id}: {e}")
            session.rollback()
            total_skipped += 1
    
    session.commit()
    logger.info(f"Scores de impacto calculados: {total_processed} processados, {total_skipped} pulados")