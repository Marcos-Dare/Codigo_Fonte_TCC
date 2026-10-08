# app/collectors/pipeline.py
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database.models import Source, News, NewsAsset, NewsTopic, SentimentAnalysis
from app.collectors.rss_collector import fetch_rss_news
from app.collectors.content_extractor import extract_article
from app.entities.asset_registry import AssetRegistry
from app.preprocessing.deduplicator import get_or_create_cluster
from app.nlp.context_analyzer import ContextAnalyzer
from app.sentiment.sentiment_runner import SentimentRunner
from app.scoring.impact_scorer import calculate_and_save_impact_scores
from app.utils.logger import logger
import time

def run_collection_pipeline(session: Session, days_back: int = 7):
    sources = session.execute(
        select(Source).where(Source.is_active == True, Source.rss_url != None)
    ).scalars().all()
    
    registry = AssetRegistry(session)
    analyzer = ContextAnalyzer()
    sentiment_runner = SentimentRunner()  # Usa o modelo padrão
    
    total_new = 0
    total_dup = 0
    total_fail = 0
    
    for source in sources:
        logger.info(f"--- Iniciando coleta para: {source.name} ---")
        entries = fetch_rss_news(source.rss_url, days_back)
        
        for entry in entries:
            url = entry['url']
            
            exists = session.execute(select(News).where(News.url == url)).scalar_one_or_none()
            if exists:
                total_dup += 1
                continue
                
            time.sleep(1.5) 
            article = extract_article(url)
            
            if not article or len(article['text']) < 200:
                total_fail += 1
                continue
                
            try:
                pub_date = entry['published_at']
                cluster_id = get_or_create_cluster(entry['title'], pub_date, session)
                matches = registry.find_in_text(article['text'], entry['title'])
                context = analyzer.analyze(article['text'], entry['title'], matches)
                
                new_news = News(
                    source_id=source.id,
                    url=url,
                    canonical_url=url,
                    title=entry['title'],
                    published_at=pub_date,
                    text=article['text'],
                    summary=entry['summary'],
                    language="pt-BR",
                    content_hash=article['content_hash'],
                    cluster_id=cluster_id,
                    scope=context['scope'],
                    is_valid=True
                )
                session.add(new_news)
                session.flush()
                
                for match in matches:
                    link = NewsAsset(
                        news_id=new_news.id,
                        asset_id=match["asset_id"],
                        match_type=match["match_type"],
                        match_score=match["match_score"],
                        is_direct_mention=match["is_direct_mention"],
                        is_title_mention=match["is_title_mention"],
                        mention_count=1,
                        is_primary_asset=match["is_title_mention"]
                    )
                    session.add(link)
                    
                for topic, score in context['topics'].items():
                    topic_entry = NewsTopic(
                        news_id=new_news.id,
                        topic=topic,
                        score=score,
                        method="keyword_matching"
                    )
                    session.add(topic_entry)
                
                sentiment_result = sentiment_runner.analyze(article['text'])
                if sentiment_result:
                    sentiment_entry = SentimentAnalysis(
                        news_id=new_news.id,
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
                total_new += 1
                logger.info(f"[+] Salva: {new_news.title[:40]}... (Escopo: {context['scope']})")
                
            except Exception as e:
                session.rollback()
                logger.error(f"Erro ao salvar notícia {url}: {e}")
                total_fail += 1
    
    logger.info(f"=== RESUMO DA COLETA ===")
    logger.info(f"Novas: {total_new} | Duplicatas: {total_dup} | Falhas: {total_fail}")
    
    # Calcula scores de impacto para todas as notícias (Fase 6)
    calculate_and_save_impact_scores(session)
    
    return total_new