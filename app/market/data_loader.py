# app/market/data_loader.py
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from app.utils.logger import logger

def fetch_market_data(ticker: str, period: str = "1y") -> pd.DataFrame | None:
    """
    Baixa dados históricos de uma ação da B3 via yfinance.
    
    Args:
        ticker: Ticker da B3 (ex: "PETR4")
        period: Período (ex: "1y", "6mo", "2y")
    
    Returns:
        DataFrame com OHLCV ou None se falhar
    """
    # yfinance usa sufixo .SA para B3
    yf_ticker = f"{ticker}.SA"
    
    logger.info(f"Baixando dados de mercado para {yf_ticker} (período: {period})...")
    
    try:
        stock = yf.Ticker(yf_ticker)
        df = stock.history(period=period)
        
        if df.empty:
            logger.warning(f"Nenhum dado encontrado para {yf_ticker}")
            return None
        
        # Normaliza nomes das colunas
        df.columns = [col.lower().replace(" ", "_") for col in df.columns]
        
        # Renomeia colunas para o nosso padrão
        column_mapping = {
            "open": "open",
            "high": "high",
            "low": "low",
            "close": "close",
            "adj_close": "adj_close",
            "volume": "volume"
        }
        
        df = df.rename(columns=column_mapping)
        
        # Garante que temos apenas as colunas necessárias
        required_cols = ["open", "high", "low", "close", "adj_close", "volume"]
        available_cols = [col for col in required_cols if col in df.columns]
        
        df = df[available_cols].copy()
        
        # Remove linhas com NaN em close (dias sem negociação)
        df = df.dropna(subset=["close"])
        
        # Adiciona ticker e data
        df["ticker"] = ticker
        df["date"] = df.index
        df = df.reset_index(drop=True)
        
        logger.info(f"Dados de {yf_ticker}: {len(df)} registros de {df['date'].min().date()} a {df['date'].max().date()}")
        
        return df
        
    except Exception as e:
        logger.error(f"Erro ao baixar dados de {yf_ticker}: {e}")
        return None

def fetch_market_data_range(ticker: str, start_date: str, end_date: str) -> pd.DataFrame | None:
    """
    Baixa dados em um intervalo específico de datas.
    
    Args:
        ticker: Ticker da B3
        start_date: Data inicial "YYYY-MM-DD"
        end_date: Data final "YYYY-MM-DD"
    """
    yf_ticker = f"{ticker}.SA"
    
    logger.info(f"Baixando dados de {yf_ticker} de {start_date} a {end_date}...")
    
    try:
        df = yf.download(
            yf_ticker,
            start=start_date,
            end=end_date,
            progress=False
        )
        
        if df.empty:
            logger.warning(f"Nenhum dado encontrado para {yf_ticker} no período")
            return None
        
        # Normaliza colunas (yfinance pode retornar MultiIndex)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        df.columns = [col.lower().replace(" ", "_") for col in df.columns]
        df = df.rename(columns={"adj_close": "adj_close"})
        
        df["ticker"] = ticker
        df["date"] = df.index
        df = df.reset_index(drop=True)
        
        return df
        
    except Exception as e:
        logger.error(f"Erro ao baixar dados de {yf_ticker}: {e}")
        return None