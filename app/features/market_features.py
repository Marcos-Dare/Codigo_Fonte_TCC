# app/features/market_features.py
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database.models import MarketData, Asset
from app.market.features import calculate_returns
from app.utils.logger import logger

def get_market_features_by_day(
    session: Session,
    start_date,
    end_date
) -> pd.DataFrame:
    """
    Busca dados de mercado e calcula features por ativo/dia.
    
    Retorna DataFrame com:
    - ticker, date
    - close, volume, return_1d, return_3d, return_5d
    - volatility_21d, volume_zscore
    """
    logger.info(f"Buscando features de mercado de {start_date} a {end_date}...")
    
    # Busca todos os ativos
    assets = session.execute(select(Asset).where(Asset.is_active == True)).scalars().all()
    
    all_features = []
    
    for asset in assets:
        # Busca dados de mercado com janela extra para calcular indicadores
        buffer_days = 30  # dias extras para calcular médias móveis
        buffered_start = start_date - pd.Timedelta(days=buffer_days)
        
        market_data = session.execute(
            select(MarketData)
            .where(MarketData.asset_id == asset.id)
            .where(MarketData.date >= buffered_start)
            .where(MarketData.date <= end_date)
            .order_by(MarketData.date)
        ).scalars().all()
        
        if not market_data:
            logger.warning(f"Sem dados de mercado para {asset.ticker}")
            continue
        
        # Converte para DataFrame
        df = pd.DataFrame([{
            "date": m.date,
            "open": m.open,
            "high": m.high,
            "low": m.low,
            "close": m.close,
            "adj_close": m.adj_close,
            "volume": m.volume,
            "ticker": asset.ticker,
            "asset_id": asset.id
        } for m in market_data])
        
        df["date"] = pd.to_datetime(df["date"])
        
        # Calcula retornos e volatilidade
        df = calculate_returns(df)
        
        # Filtra apenas o período desejado
        df = df[df["date"] >= pd.to_datetime(start_date)]
        df = df[df["date"] <= pd.to_datetime(end_date)]
        
        all_features.append(df)
    
    if not all_features:
        return pd.DataFrame()
    
    result = pd.concat(all_features, ignore_index=True)
    logger.info(f"Features de mercado: {len(result)} registros (ativo/dia)")
    
    return result