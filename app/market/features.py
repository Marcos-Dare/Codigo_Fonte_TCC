# app/market/features.py
import pandas as pd
import numpy as np
from app.utils.logger import logger

def calculate_returns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula retornos e volatilidade.
    
    Adiciona colunas:
    - return_1d, return_3d, return_5d
    - volatility_21d (volatilidade anualizada)
    - volume_zscore (z-score do volume em janela de 21 dias)
    """
    df = df.sort_values("date").copy()
    
    # Retornos diários
    df["return_1d"] = df["close"].pct_change()
    
    # Retornos acumulados de 3 e 5 dias
    df["return_3d"] = df["close"].pct_change(periods=3)
    df["return_5d"] = df["close"].pct_change(periods=5)
    
    # Volatilidade (desvio padrão dos retornos diários em janela de 21 dias, anualizada)
    df["volatility_21d"] = (
        df["return_1d"]
        .rolling(window=21, min_periods=5)
        .std()
        * np.sqrt(252)
    )
    
    # Z-score do volume (janela de 21 dias)
    volume_mean = df["volume"].rolling(window=21, min_periods=5).mean()
    volume_std = df["volume"].rolling(window=21, min_periods=5).std()
    df["volume_zscore"] = (df["volume"] - volume_mean) / volume_std
    
    # Preenche NaNs iniciais com 0
    df["return_1d"] = df["return_1d"].fillna(0)
    df["return_3d"] = df["return_3d"].fillna(0)
    df["return_5d"] = df["return_5d"].fillna(0)
    df["volatility_21d"] = df["volatility_21d"].fillna(0)
    df["volume_zscore"] = df["volume_zscore"].fillna(0)
    
    return df

def calculate_future_returns(df: pd.DataFrame, horizons: list[int] = [1, 3, 5]) -> pd.DataFrame:
    """
    Calcula retornos FUTUROS para uso como target em Machine Learning.
    
    IMPORTANTE: Estes retornos olham para FRENTE (shift negativo).
    Devem ser usados APENAS como target, NUNCA como feature.
    
    Args:
        df: DataFrame com coluna 'close'
        horizons: Lista de horizontes em dias (ex: [1, 3, 5])
    """
    df = df.sort_values("date").copy()
    
    for h in horizons:
        # Retorno futuro: close de t+h / close de t - 1
        df[f"future_return_{h}d"] = df["close"].shift(-h) / df["close"] - 1
        
        # Direção futura: 1 se subiu, 0 se caiu
        df[f"future_direction_{h}d"] = (df[f"future_return_{h}d"] > 0).astype(int)
    
    return df