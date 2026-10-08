# app/scripts/rebuild_all.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import delete, select, func
from datetime import datetime, timedelta
from app.database.connection import get_session, init_db
from app.database.models import (
    News, NewsAsset, NewsCluster, NewsTopic, 
    SentimentAnalysis, NewsAssetScore, DailyFeatures
)
from app.collectors.pipeline import run_collection_pipeline
from app.features.feature_pipeline import build_feature_store
from app.utils.logger import logger
from app.utils.time_utils import to_naive_datetime

def rebuild():
    init_db()
    session = get_session()
    
    try:
        logger.info("=" * 80)
        logger.info("🔄 RECONSTRUÇÃO COMPLETA DO PIPELINE")
        logger.info("=" * 80)
        
        # 1. Conta notícias existentes
        existing_news = session.execute(select(func.count(News.id))).scalar()
        logger.info(f"\n[1/5] Notícias existentes no banco: {existing_news}")
        
        # 2. Limpa APENAS dados derivados (mantém notícias)
        logger.info("\n[2/5] Limpando dados derivados (mantendo notícias)...")
        session.execute(delete(DailyFeatures))
        session.execute(delete(NewsAssetScore))
        session.execute(delete(SentimentAnalysis))
        session.execute(delete(NewsTopic))
        session.execute(delete(NewsAsset))
        session.execute(delete(NewsCluster))
        session.commit()
        logger.info("✅ Dados derivados limpos. Notícias preservadas.")
        
        # 3. Coleta notícias NOVAS dos últimos 7 dias
        logger.info("\n[3/5] Coletando notícias dos últimos 7 dias...")
        new_count = run_collection_pipeline(session, days_back=7)
        logger.info(f"✅ {new_count} novas notícias coletadas.")
        
        # 4. Processa todas as notícias existentes (vincula ativos, calcula sentimento, etc.)
        logger.info("\n[4/5] Reprocessando todas as notícias...")
        reprocess_all_news(session)
        
        # 5. Constrói feature store
        end_date = to_naive_datetime(datetime.now())
        start_date = end_date - timedelta(days=730)
        
        logger.info(f"\n[5/5] Construindo feature store de {start_date.date()} a {end_date.date()}...")
        df = build_feature_store(
            session=session,
            start_date=start_date,
            end_date=end_date,
            feature_set_name="v1_news_market"
        )
        
        # Relatório final
        logger.info("\n" + "=" * 80)
        logger.info("📊 RELATÓRIO FINAL")
        logger.info("=" * 80)
        
        news_count = session.execute(select(func.count(News.id))).scalar()
        links_count = session.execute(select(func.count(NewsAsset.id))).scalar()
        scores_count = session.execute(select(func.count(NewsAssetScore.id))).scalar()
        features_count = session.execute(select(func.count(DailyFeatures.id))).scalar()
        
        logger.info(f"Notícias coletadas:     {news_count}")
        logger.info(f"Vínculos com ativos:    {links_count}")
        logger.info(f"Scores de impacto:      {scores_count}")
        logger.info(f"Features na store:      {features_count}")
        
        if not df.empty:
            days_with_news = (df.get("news_count", 0) > 0).sum()
            logger.info(f"Dias COM notícias:      {days_with_news}")
        
        logger.info("=" * 80)
        logger.info("✅ RECONSTRUÇÃO CONCLUÍDA")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error(f"Erro na reconstrução: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
    finally:
        session.close()

def reprocess_all_news(session):
    """
    Reprocessa todas as notícias existentes:
    - Cria vínculos com ativos
    - Calcula sentimento
    - Calcula scores de impacto
    """
    from app.entities.asset_registry import AssetRegistry
    from app.nlp.context_analyzer import ContextAnalyzer
    from app.sentiment.sentiment_runner import SentimentRunner
    from app.database.models import NewsAsset, NewsTopic, SentimentAnalysis, NewsAssetScore
    from app.preprocessing.deduplicator import get_or_create_cluster
    from app.scoring.impact_scorer import calculate_and_save_impact_scores
    
    logger.info("Carregando componentes de processamento...")
    registry = AssetRegistry(session)
    analyzer = ContextAnalyzer()
    sentiment_runner = SentimentRunner()
    
    # Busca todas as notícias válidas
    all_news = session.execute(
        select(News).where(News.is_valid == True)
    ).scalars().all()
    
    logger.info(f"Reprocessando {len(all_news)} notícias...")
    
    processed = 0
    for news in all_news:
        try:
            # Verifica se já tem vínculos
            existing_links = session.execute(
                select(NewsAsset).where(NewsAsset.news_id == news.id)
            ).scalars().all()
            
            if not existing_links:
                # Cria cluster se necessário
                if not news.cluster_id:
                    cluster_id = get_or_create_cluster(news.title, news.published_at, session)
                    news.cluster_id = cluster_id
                
                # Identifica ativos
                matches = registry.find_in_text(news.text, news.title)
                
                for match in matches:
                    link = NewsAsset(
                        news_id=news.id,
                        asset_id=match["asset_id"],
                        match_type=match["match_type"],
                        match_score=match["match_score"],
                        is_direct_mention=match["is_direct_mention"],
                        is_title_mention=match["is_title_mention"],
                        mention_count=1,
                        is_primary_asset=match["is_title_mention"]
                    )
                    session.add(link)
                
                # Classifica tópicos
                context = analyzer.analyze(news.text, news.title, matches)
                
                for topic, score in context['topics'].items():
                    topic_entry = NewsTopic(
                        news_id=news.id,
                        topic=topic,
                        score=score,
                        method="keyword_matching"
                    )
                    session.add(topic_entry)
                
                # Atualiza escopo
                news.scope = context['scope']
            
            # Calcula sentimento se não existir
            existing_sentiment = session.execute(
                select(SentimentAnalysis).where(SentimentAnalysis.news_id == news.id)
            ).scalar_one_or_none()
            
            if not existing_sentiment:
                sentiment_result = sentiment_runner.analyze(news.text)
                if sentiment_result:
                    sentiment_entry = SentimentAnalysis(
                        news_id=news.id,
                        model_name=sentiment_result['model_name'],
                        label=sentiment_result['label'],
                        prob_positive=sentiment_result['prob_positive'],
                        prob_neutral=sentiment_result['prob_neutral'],
                        prob_negative=sentiment_result['prob_negative'],
                        sentiment_score=sentiment_result['sentiment_score'],
                        confidence_score=sentiment_result['confidence_score']
                    )
                    session.add(sentiment_entry)
            
            session.commit()
            processed += 1
            
            if processed % 10 == 0:
                logger.info(f"  {processed}/{len(all_news)} notícias processadas...")
                
        except Exception as e:
            logger.error(f"Erro ao processar notícia {news.id}: {e}")
            session.rollback()
            continue
    
    # Calcula scores de impacto para todos
    logger.info("Calculando scores de impacto...")
    calculate_and_save_impact_scores(session)
    
    logger.info(f"✅ {processed} notícias reprocessadas com sucesso.")

if __name__ == "__main__":
    rebuild()