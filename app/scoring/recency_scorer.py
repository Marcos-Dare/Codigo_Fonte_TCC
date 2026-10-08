# app/scoring/recency_scorer.py
from datetime import datetime, timezone
from app.config.scoring_config import RECENCY_LAMBDA, RECENCY_MAX_HOURS
from app.utils.logger import logger
import math

def calculate_recency_score(published_at: datetime, reference_time: datetime = None) -> float:
    """
    Calcula o score de recência usando decay exponencial.
    
    Args:
        published_at: Data/hora de publicação da notícia
        reference_time: Tempo de referência (padrão: agora)
    
    Returns:
        float: Score entre 0.0 e 1.0
    """
    if reference_time is None:
        reference_time = datetime.now(timezone.utc)
    
    # Garante que ambas as datas são timezone-aware
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=timezone.utc)
    if reference_time.tzinfo is None:
        reference_time = reference_time.replace(tzinfo=timezone.utc)
    
    # Calcula idade em horas
    age_hours = (reference_time - published_at).total_seconds() / 3600
    
    # Se a notícia é do futuro (erro de data), trata como muito recente
    if age_hours < 0:
        age_hours = 0
    
    # Se muito antiga, score mínimo
    if age_hours > RECENCY_MAX_HOURS:
        return 0.01
    
    # Decay exponencial: score = exp(-lambda * age)
    score = math.exp(-RECENCY_LAMBDA * age_hours)
    
    return round(score, 4)