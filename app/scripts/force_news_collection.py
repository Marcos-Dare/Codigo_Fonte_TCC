# app/scripts/force_news_collection.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy.orm import Session
from sqlalchemy import select
import feedparser
import trafilatura
import requests
import hashlib
import time
from datetime import datetime, timezone
from time import mktime

from app.database.connection import get_session, init_db
from app.database.models import Source, News, NewsAsset, NewsTopic, SentimentAnalysis
from app.entities.asset_registry import AssetRegistry
from app.nlp.context_analyzer import ContextAnalyzer
from app.sentiment.sentiment_runner import SentimentRunner
from app.scoring.impact_scorer import calculate_and_save_impact_scores
from app.preprocessing.deduplicator import get_or_create_cluster
from app.utils.logger import logger

def extract_article(url: str) -> dict | None:
    """Extrai artigo usando requests + trafilatura."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
        'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
    }
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        text = trafilatura.extract(response.text, include_comments=False, include_tables=True)
        if not text or len(text.strip()) < 200:
            return None
        return {
            "url": url,
            "text": text,
            "content_hash": hashlib.md5(text.encode('utf-8')).hexdigest()
        }
    except Exception as e:
        logger.error(f"Erro ao extrair {url}: {e}")
        return None

def force_collection(days_back: int = 30):
    """
    Coleta notícias com janela expandida.
    Aceita qualquer notícia que o RSS retorne.
    """
    init_db()
    session = get_session()
    
    try:
        logger.info(f"=== COLETA FORÇADA DE NOTÍCIAS (últimos {days_back} dias) ===")
        
        sources = session.execute(
            select(Source).where(Source.is_active == True, Source.rss_url != None)
        ).scalars().all()
        
        registry = AssetRegistry(session)
        analyzer = ContextAnalyzer()
        sentiment_runner = SentimentRunner()
        
        total_new = 0
        total_dup = 0
        total_fail = 0
        
        for source in sources:
            logger.info(f"\n--- Coletando de: {source.name} ---")
            
            try:
                feed = feedparser.parse(source.rss_url)
            except Exception as e:
                logger.error(f"Erro ao parsear RSS de {source.name}: {e}")
                continue
            
            entries_to_process = []
            for entry in feed.entries[:30]:  # Limita a 30 entradas por fonte
                published_parsed = entry.get('published_parsed') or entry.get('updated_parsed')
                if published_parsed:
                    pub_date = datetime.fromtimestamp(mktime(published_parsed), tz=timezone.utc)
                else:
                    pub_date = datetime.now(timezone.utc)
                
                entries_to_process.append({
                    "url": entry.link,
                    "title": entry.title,
                    "published_at": pub_date,
                    "summary": entry.get('summary', '')
                })
            
            logger.info(f"  Encontradas {len(entries_to_process)} entradas no RSS")
            
            for entry in entries_to_process:
                url = entry['url']
                
                # Verifica duplicata
                exists = session.execute(select(News).where(News.url == url)).scalar_one_or_none()
                if exists:
                    total_dup += 1
                    continue
                
                # Extrai conteúdo
                time.sleep(1.5)
                article = extract_article(url)
                
                if not article:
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
                    
                    # Vínculos com ativos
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
                    
                    # Tópicos
                    for topic, score in context['topics'].items():
                        topic_entry = NewsTopic(
                            news_id=new_news.id,
                            topic=topic,
                            score=score,
                            method="keyword_matching"
                        )
                        session.add(topic_entry)
                    
                    # Sentimento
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
                    logger.info(f"  [+] {new_news.title[:50]}... (Ativos: {len(matches)})")
                    
                except Exception as e:
                    session.rollback()
                    logger.error(f"Erro ao salvar notícia: {e}")
                    total_fail += 1
        
        # Calcula scores de impacto
        logger.info("\nCalculando scores de impacto...")
        calculate_and_save_impact_scores(session)
        
        logger.info(f"\n=== RESUMO DA COLETA FORÇADA ===")
        logger.info(f"Novas: {total_new} | Duplicatas: {total_dup} | Falhas: {total_fail}")
        
    except Exception as e:
        logger.error(f"Erro na coleta forçada: {e}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    force_collection(days_back=30)