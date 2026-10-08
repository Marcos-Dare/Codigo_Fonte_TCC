# app/market/market_pipeline.py
from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from app.database.models import Asset, MarketData
from app.market.data_loader import fetch_market_data
from app.market.features import calculate_returns, calculate_future_returns
from app.utils.logger import logger
from datetime import datetime

def save_market_data(session: Session, df, asset_id: int, source: str = "yfinance"):
    """
    Salva dados de mercado no banco, evitando duplicatas.
    """
    saved_count = 0
    skipped_count = 0
    
    for _, row in df.iterrows():
        try:
            # Converte data para datetime se necessário
            date_val = row["date"]
            if hasattr(date_val, "to_pydatetime"):
                date_val = date_val.to_pydatetime()
            
            # Verifica se já existe
            existing = session.execute(
                select(MarketData).where(
                    MarketData.asset_id == asset_id,
                    MarketData.date == date_val
                )
            ).scalar_one_or_none()
            
            if existing:
                skipped_count += 1
                continue
            
            market_entry = MarketData(
                asset_id=asset_id,
                date=date_val,
                open=float(row.get("open", 0)),
                high=float(row.get("high", 0)),
                low=float(row.get("low", 0)),
                close=float(row.get("close", 0)),
                adj_close=float(row.get("adj_close", row.get("close", 0))),
                volume=int(row.get("volume", 0)),
                source=source
            )
            session.add(market_entry)
            saved_count += 1
            
        except Exception as e:
            logger.error(f"Erro ao salvar dado de mercado: {e}")
            continue
    
    session.commit()
    return saved_count, skipped_count

def run_market_data_pipeline(session: Session, period: str = "1y"):
    """
    Pipeline completo: baixa dados de mercado para todos os ativos.
    """
    logger.info("=== INICIANDO PIPELINE DE DADOS DE MERCADO ===")
    
    # Busca todos os ativos ativos
    assets = session.execute(
        select(Asset).where(Asset.is_active == True)
    ).scalars().all()
    
    logger.info(f"Coletando dados de mercado para {len(assets)} ativos...")
    
    total_saved = 0
    total_skipped = 0
    total_failed = 0
    
    for asset in assets:
        try:
            # Baixa dados
            df = fetch_market_data(asset.ticker, period=period)
            
            if df is None or df.empty:
                logger.warning(f"Sem dados para {asset.ticker}")
                total_failed += 1
                continue
            
            # Calcula features (retornos, volatilidade)
            # Estas features serão usadas depois na criação da feature store
            # Por enquanto, salvamos apenas OHLCV puro na tabela market_data
            
            # Salva no banco
            saved, skipped = save_market_data(session, df, asset.id)
            
            total_saved += saved
            total_skipped += skipped
            
            logger.info(f"[{asset.ticker}] {saved} novos registros, {skipped} já existiam")
            
        except Exception as e:
            logger.error(f"Erro ao processar {asset.ticker}: {e}")
            total_failed += 1
    
    logger.info(f"=== RESUMO DO PIPELINE DE MERCADO ===")
    logger.info(f"Salvos: {total_saved} | Já existiam: {total_skipped} | Falhas: {total_failed}")
    
    return total_saved