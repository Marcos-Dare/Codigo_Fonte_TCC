# app/features/target_builder.py
import pandas as pd
import numpy as np
from app.utils.logger import logger

def build_targets(
    df: pd.DataFrame,
    horizons: list[int] = [1, 3, 5],
    strong_threshold_quantile: float = 0.7
) -> pd.DataFrame:
    """
    Constrói targets futuros para Machine Learning.
    
    CRÍTICO: Usa shift(-h) para olhar para o FUTURO.
    Estes targets NUNCA devem ser usados como features.
    
    Args:
        df: DataFrame com coluna 'close' e 'date' ordenado por (ticker, date)
        horizons: Horizontes em dias (ex: [1, 3, 5])
        strong_threshold_quantile: Quantil para definir "forte"
    
    Returns:
        DataFrame com colunas de target adicionadas
    """
    df = df.sort_values(["ticker", "date"]).copy()
    
    for h in horizons:
        # Retorno futuro: close[t+h] / close[t] - 1
        df[f"target_return_{h}d"] = (
            df.groupby("ticker")["close"]
            .shift(-h) / df["close"] - 1
        )
        
        # Direção futura: 1 se subiu, 0 se caiu
        df[f"target_direction_{h}d"] = (
            df[f"target_return_{h}d"] > 0
        ).astype(int)
        
        # Trata NaN: quando target_return é NaN, direction também deve ser NaN
        df.loc[df[f"target_return_{h}d"].isna(), f"target_direction_{h}d"] = np.nan
    
    # Classificação em 5 classes para horizonte de 3 dias
    if "target_return_3d" in df.columns:
        valid_returns = df["target_return_3d"].dropna()
        
        if len(valid_returns) > 10:
            # Calcula thresholds baseados nos quantis do período de treino
            q_low = valid_returns.quantile(1 - strong_threshold_quantile)
            q_high = valid_returns.quantile(strong_threshold_quantile)
            
            def classify_return(ret):
                if pd.isna(ret):
                    return np.nan
                if ret <= q_low:
                    return "FORTE_NEGATIVO"
                elif ret < -0.001:
                    return "NEGATIVO"
                elif ret <= 0.001:
                    return "NEUTRO"
                elif ret < q_high:
                    return "POSITIVO"
                else:
                    return "FORTE_POSITIVO"
            
            df["target_class_3d"] = df["target_return_3d"].apply(classify_return)
    
    logger.info(f"Targets construídos para horizontes: {horizons}")
    
    return df