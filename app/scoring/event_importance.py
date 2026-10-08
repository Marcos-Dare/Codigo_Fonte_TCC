# app/scoring/event_importance.py
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database.models import NewsTopic
from app.config.scoring_config import EVENT_IMPORTANCE_WEIGHTS
from app.utils.logger import logger

def calculate_event_importance(news_id: int, session: Session) -> float:
    """
    Calcula a importância do evento baseado nos tópicos da notícia.
    
    Se a notícia tiver múltiplos tópicos, usa o de maior peso.
    Se não tiver tópicos, retorna peso padrão (OUTROS).
    """
    topics = session.execute(
        select(NewsTopic.topic, NewsTopic.score)
        .where(NewsTopic.news_id == news_id)
    ).all()
    
    if not topics:
        return EVENT_IMPORTANCE_WEIGHTS.get("OUTROS", 0.3)
    
    # Pega o tópico com maior score de confiança
    best_topic = max(topics, key=lambda x: x.score)
    importance = EVENT_IMPORTANCE_WEIGHTS.get(best_topic.topic, 0.3)
    
    return importance