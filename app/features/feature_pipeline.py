# app/features/feature_pipeline.py
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from app.database.models import Asset, DailyFeatures
from app.features.news_features import aggregate_news_features_by_day
from app.features.market_features import get_market_features_by_day
from app.features.target_builder import build_targets
from app.utils.logger import logger
from app.utils.time_utils import to_naive_datetime
from datetime import datetime, timedelta
import json

def build_feature_store(
    session: Session,
    start_date: datetime,
    end_date: datetime,
    feature_set_name: str = "v1_news_market"
) -> pd.DataFrame:
    """
    Constrói a feature store unificada.
    """
    # NORMALIZAÇÃO: garante que ambas as datas sejam naive
    start_date = to_naive_datetime(start_date)
    end_date = to_naive_datetime(end_date)
    
    logger.info(f"=== CONSTRUINDO FEATURE STORE ({feature_set_name}) ===")
    logger.info(f"Período: {start_date.date()} a {end_date.date()}")
    
    # 1. Features de mercado (BASE - sempre presente)
    market_features = get_market_features_by_day(session, start_date, end_date)
    
    if market_features.empty:
        logger.error("❌ Sem features de mercado. Abortando.")
        return pd.DataFrame()
    
    logger.info(f"✅ Features de mercado: {len(market_features)} registros")
    logger.info(f"   Colunas: {list(market_features.columns)[:10]}...")
    
    # Garante que market_features tem as colunas essenciais
    required_cols = ['ticker', 'asset_id', 'date', 'close']
    for col in required_cols:
        if col not in market_features.columns:
            logger.error(f"❌ Coluna '{col}' faltando em market_features!")
            return pd.DataFrame()
    
    # 2. Features de notícias (opcional)
    news_features = aggregate_news_features_by_day(session, start_date, end_date)
    
    if not news_features.empty:
        logger.info(f"✅ Features de notícias: {len(news_features)} registros")
        
        # Renomeia news_date para date
        news_features = news_features.rename(columns={"news_date": "date"})
        news_features["date"] = pd.to_datetime(news_features["date"])
        
        # Remove asset_id de news_features (vamos usar o do market)
        if "asset_id" in news_features.columns:
            news_features = news_features.drop(columns=["asset_id"])
        
        # Normaliza datas de market
        market_features["date"] = pd.to_datetime(market_features["date"])
        
        # Merge: market (left) + news (right)
        merged = market_features.merge(
            news_features,
            on=["ticker", "date"],
            how="left",
            suffixes=('', '_news')
        )
        
        logger.info(f"✅ Merge concluído: {len(merged)} registros")
        
    else:
        logger.warning("⚠️  Sem features de notícias. Usando apenas mercado.")
        merged = market_features.copy()
        
        # Cria colunas de notícias vazias
        news_cols = [
            "news_count", "mean_sentiment", "weighted_sentiment",
            "mean_impact", "positive_ratio", "negative_ratio",
            "sentiment_std", "mean_relevance", "mean_confidence"
        ]
        for col in news_cols:
            merged[col] = 0.0
    
    # Preenche NaNs de notícias (dias sem notícias)
    news_fill_cols = [col for col in merged.columns if col.startswith(("news_", "mean_", "weighted_", "positive_", "negative_", "neutral_", "sentiment_", "total_"))]
    for col in news_fill_cols:
        if col in merged.columns:
            merged[col] = merged[col].fillna(0.0)
    
    # 3. Constrói targets
    merged = build_targets(merged, horizons=[1, 3, 5])
    
    # 4. Ordena
    merged = merged.sort_values(["ticker", "date"]).reset_index(drop=True)
    
    # 5. Verifica colunas essenciais antes de salvar
    logger.info(f"\n📊 Verificação final:")
    logger.info(f"   Total de registros: {len(merged)}")
    logger.info(f"   Colunas: {len(merged.columns)}")
    logger.info(f"   asset_id presente: {'asset_id' in merged.columns}")
    logger.info(f"   date presente: {'date' in merged.columns}")
    
    if 'asset_id' not in merged.columns:
        logger.error("❌ ERRO CRÍTICO: 'asset_id' não está no DataFrame final!")
        logger.error(f"   Colunas disponíveis: {list(merged.columns)}")
        return pd.DataFrame()
    
    logger.info(f"\n✅ Feature store construída: {len(merged)} registros")
    
    # 6. Salva no banco
    save_features_to_db(session, merged, feature_set_name)
    
    return merged

def save_features_to_db(session: Session, df: pd.DataFrame, feature_set_name: str):
    """Salva a feature store na tabela features_daily."""
    logger.info(f"\n💾 Salvando {len(df)} registros de features no banco...")
    
    session.execute(
        delete(DailyFeatures).where(DailyFeatures.feature_set == feature_set_name)
    )
    session.commit()
    
    saved_count = 0
    error_count = 0
    
    for idx, row in df.iterrows():
        try:
            # Verifica colunas obrigatórias
            if 'asset_id' not in row or 'date' not in row:
                logger.error(f"❌ Linha {idx} sem asset_id ou date")
                error_count += 1
                continue
            
            # Converte a linha para dict JSON-serializável
            features_dict = {}
            for col in df.columns:
                val = row[col]
                if pd.isna(val):
                    features_dict[col] = None
                elif isinstance(val, (np.integer, np.int64)):
                    features_dict[col] = int(val)
                elif isinstance(val, (np.floating, np.float64)):
                    features_dict[col] = float(val)
                elif isinstance(val, pd.Timestamp):
                    features_dict[col] = val.isoformat()
                elif isinstance(val, datetime):
                    features_dict[col] = val.isoformat()
                else:
                    features_dict[col] = str(val) if not isinstance(val, (str, int, float, bool)) else val
            
            # Converte asset_id e date
            asset_id = int(row["asset_id"])
            as_of_date = row["date"]
            if isinstance(as_of_date, pd.Timestamp):
                as_of_date = as_of_date.to_pydatetime()
            
            feature_entry = DailyFeatures(
                asset_id=asset_id,
                as_of_date=as_of_date,
                feature_set=feature_set_name,
                features_json=features_dict
            )
            session.add(feature_entry)
            saved_count += 1
            
            if saved_count % 500 == 0:
                session.commit()
                logger.info(f"  {saved_count} registros salvos...")
                
        except Exception as e:
            logger.error(f"❌ Erro ao salvar linha {idx}: {e}")
            error_count += 1
            continue
    
    session.commit()
    logger.info(f"✅ Features salvas no banco: {saved_count} registros ({error_count} erros)")