# app/preprocessing/deduplicator.py
from difflib import SequenceMatcher
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database.models import NewsCluster
from datetime import datetime, timedelta
from app.utils.logger import logger

def get_or_create_cluster(title: str, pub_date: datetime, session: Session) -> int:
    """
    Agrupa notícias com títulos muito semelhantes (ex: republicações).
    """
    cutoff = pub_date - timedelta(days=3)
    recent_clusters = session.execute(
        select(NewsCluster).where(NewsCluster.last_seen_at >= cutoff)
    ).scalars().all()
    
    for cluster in recent_clusters:
        similarity = SequenceMatcher(None, title.lower(), cluster.title_representative.lower()).ratio()
        if similarity > 0.80: # 80% de similaridade
            cluster.last_seen_at = pub_date
            cluster.news_count += 1
            session.commit()
            return cluster.id
            
    # Cria novo cluster
    new_cluster = NewsCluster(
        title_representative=title,
        first_seen_at=pub_date,
        last_seen_at=pub_date,
        news_count=1
    )
    session.add(new_cluster)
    session.commit()
    return new_cluster.id