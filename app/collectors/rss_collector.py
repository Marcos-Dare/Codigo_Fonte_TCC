# app/collectors/rss_collector.py
import feedparser
from datetime import datetime, timedelta, timezone
from time import mktime
from app.utils.logger import logger

def fetch_rss_news(rss_url: str, days_back: int = 7) -> list[dict]:
    """
    Lê um feed RSS e retorna entradas dos últimos X dias.
    """
    logger.info(f"Buscando feed RSS: {rss_url}")
    feed = feedparser.parse(rss_url)
    
    if feed.bozo:
        logger.warning(f"Feed RSS inválido ou com erros: {rss_url}")
        
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
    recent_entries = []
    
    for entry in feed.entries:
        # Tenta obter a data de publicação
        published_parsed = entry.get('published_parsed') or entry.get('updated_parsed')
        
        if published_parsed:
            # Converte struct_time para datetime aware
            pub_date = datetime.fromtimestamp(mktime(published_parsed), tz=timezone.utc)
            
            if pub_date >= cutoff_date:
                recent_entries.append({
                    "url": entry.link,
                    "title": entry.title,
                    "published_at": pub_date,
                    "summary": entry.get('summary', '')
                })
        else:
            # Se não tiver data, assume recente (com cautela) ou ignora
            # Para segurança, vamos ignorar entradas sem data clara por enquanto
            logger.debug(f"Entrada sem data ignorada: {entry.title}")
            
    logger.info(f"Encontradas {len(recent_entries)} notícias recentes em {rss_url}")
    return recent_entries