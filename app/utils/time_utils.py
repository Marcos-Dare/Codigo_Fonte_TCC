# app/utils/time_utils.py
from datetime import datetime, timezone
import pandas as pd

def to_naive_datetime(dt) -> datetime:
    """
    Converte qualquer datetime para naive (sem timezone).
    Se for tz-aware, remove o timezone. Se já for naive, retorna como está.
    """
    if dt is None:
        return None
    
    if isinstance(dt, pd.Timestamp):
        if dt.tzinfo is not None:
            return dt.tz_localize(None)
        return dt
    
    if isinstance(dt, datetime):
        if dt.tzinfo is not None:
            return dt.replace(tzinfo=None)
        return dt
    
    # Tenta converter string
    parsed = pd.to_datetime(dt)
    if parsed.tzinfo is not None:
        return parsed.tz_localize(None)
    return parsed

def to_utc_datetime(dt) -> datetime:
    """
    Converte para datetime UTC aware.
    Se for naive, assume UTC. Se for aware, converte para UTC.
    """
    if dt is None:
        return None
    
    if isinstance(dt, pd.Timestamp):
        if dt.tzinfo is None:
            return dt.tz_localize('UTC')
        return dt.tz_convert('UTC')
    
    if isinstance(dt, datetime):
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    
    parsed = pd.to_datetime(dt)
    if parsed.tzinfo is None:
        return parsed.tz_localize('UTC')
    return parsed.tz_convert('UTC')