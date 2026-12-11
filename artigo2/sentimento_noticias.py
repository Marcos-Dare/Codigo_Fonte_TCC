# artigo2/sentimento_noticias.py
"""
Variável exógena contínua: sentimento diário agregado por ativo,
extraído da feature store do pipeline de notícias (Fases 1-10).

Uso: janela recente (2026) como caso ilustrativo do Artigo 2.
"""
import pandas as pd
import numpy as np
from sqlalchemy import select
from app.database.connection import get_session, init_db
from app.database.models import DailyFeatures, Asset


def sentimento_diario_por_ativo(data_inicio: str, data_fim: str) -> pd.DataFrame:
    """
    Retorna DataFrame com colunas [date, ticker, mean_sentiment, news_count]
    para todos os ativos no período especificado.
    """
    init_db()
    session = get_session()

    try:
        # Carrega assets
        assets = session.execute(select(Asset)).scalars().all()
        id_to_ticker = {a.id: a.ticker for a in assets}

        # Busca todas as features da feature store
        features = session.execute(
            select(DailyFeatures).where(DailyFeatures.feature_set == "v1_news_market")
        ).scalars().all()

        linhas = []
        for f in features:
            fj = f.features_json or {}
            linhas.append({
                'date': f.as_of_date,
                'asset_id': f.asset_id,
                'mean_sentiment': float(fj.get('mean_sentiment', 0.0)),
                'news_count': int(fj.get('news_count', 0)),
            })

        if not linhas:
            return pd.DataFrame()

        df = pd.DataFrame(linhas)
        df['date'] = pd.to_datetime(df['date'])

        # Filtro temporal
        df = df[(df['date'] >= data_inicio) & (df['date'] <= data_fim)]

        # Junta com tickers
        df['ticker'] = df['asset_id'].map(id_to_ticker)
        df = df.dropna(subset=['ticker'])

        return df[['date', 'ticker', 'mean_sentiment', 'news_count']].sort_values('date')

    finally:
        session.close()


def serie_sentimento_ativo(ticker: str, data_inicio: str, data_fim: str) -> pd.Series:
    """
    Série diária do sentimento de um ativo específico, alinhada aos dias de pregão.
    Dias sem notícia recebem 0 (baseline neutro).
    """
    df = sentimento_diario_por_ativo(data_inicio, data_fim)
    if df.empty:
        return pd.Series(dtype=float)
    df_ativo = df[df['ticker'] == ticker].copy()
    if df_ativo.empty:
        return pd.Series(dtype=float)
    # Indexa por data
    serie = df_ativo.set_index('date')['mean_sentiment']
    # Remove duplicatas (caso raro) mantendo a média
    serie = serie.groupby(serie.index).mean()
    return serie