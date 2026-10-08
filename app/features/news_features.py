# app/features/news_features.py
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.database.models import NewsAssetScore, NewsAsset, Asset, News, NewsTopic
from datetime import datetime, timedelta
from app.utils.logger import logger

def aggregate_news_features_by_day(
    session: Session,
    start_date: datetime,
    end_date: datetime
) -> pd.DataFrame:
    """
    Agrega features de notícias por ativo e por dia.
    
    Para cada (ativo, dia), calcula:
    - news_count: número de notícias
    - mean_sentiment: sentimento médio
    - weighted_sentiment: sentimento ponderado por impacto
    - mean_impact: impacto médio
    - weighted_impact: impacto ponderado por relevância e confiança
    - positive_ratio, negative_ratio, neutral_ratio
    - sentiment_std: desvio padrão do sentimento
    - high_relevance_count: notícias com relevância > 0.7
    
    IMPORTANTE: Usa apenas notícias publicadas ATÉ o final do dia.
    """
    logger.info(f"Agregando features de notícias de {start_date.date()} a {end_date.date()}...")
    
    # Busca todos os scores de impacto no período
    # Join com News para ter a data de publicação
    stmt = (
        select(
            Asset.ticker.label("ticker"),
            Asset.id.label("asset_id"),
            func.date(News.published_at).label("news_date"),
            NewsAssetScore.sentiment_score,
            NewsAssetScore.confidence_score,
            NewsAssetScore.relevance_score,
            NewsAssetScore.recency_score,
            NewsAssetScore.event_importance,
            NewsAssetScore.impact_score,
            News.scope
        )
        .join(NewsAssetScore, Asset.id == NewsAssetScore.asset_id)
        .join(News, NewsAssetScore.news_id == News.id)
        .where(News.published_at >= start_date)
        .where(News.published_at <= end_date)
        .where(News.is_valid == True)
    )
    
    results = session.execute(stmt).all()
    
    if not results:
        logger.warning("Nenhuma notícia encontrada no período.")
        return pd.DataFrame()
    
    # Converte para DataFrame
    df = pd.DataFrame(results, columns=[
        "ticker", "asset_id", "news_date",
        "sentiment_score", "confidence_score", "relevance_score",
        "recency_score", "event_importance", "impact_score", "scope"
    ])
    
    # Converte news_date para datetime
    df["news_date"] = pd.to_datetime(df["news_date"])
    
    # Calcula se é positivo/negativo/neutro
    df["is_positive"] = (df["sentiment_score"] > 0.1).astype(int)
    df["is_negative"] = (df["sentiment_score"] < -0.1).astype(int)
    df["is_neutral"] = ((df["sentiment_score"] >= -0.1) & (df["sentiment_score"] <= 0.1)).astype(int)
    
    # Peso para média ponderada
    df["weight"] = (
        df["relevance_score"]
        * df["confidence_score"]
        * df["event_importance"]
        * df["recency_score"]
    )
    
    # Agrupa por (ticker, news_date)
    agg_funcs = {
        "asset_id": "first",
        "sentiment_score": ["mean", "std"],
        "impact_score": ["mean", "sum"],
        "relevance_score": "mean",
        "confidence_score": "mean",
        "recency_score": "mean",
        "event_importance": "mean",
        "weight": "sum",
        "is_positive": "sum",
        "is_negative": "sum",
        "is_neutral": "sum",
    }
    
    grouped = df.groupby(["ticker", "news_date"]).agg(agg_funcs)
    
    # Achata o MultiIndex de colunas
    grouped.columns = ["_".join(col).strip() for col in grouped.columns.values]
    grouped = grouped.reset_index()
    
    # Renomeia colunas para nomes amigáveis
    grouped = grouped.rename(columns={
        "asset_id_first": "asset_id",
        "sentiment_score_mean": "mean_sentiment",
        "sentiment_score_std": "sentiment_std",
        "impact_score_mean": "mean_impact",
        "impact_score_sum": "total_impact",
        "relevance_score_mean": "mean_relevance",
        "confidence_score_mean": "mean_confidence",
        "recency_score_mean": "mean_recency",
        "event_importance_mean": "mean_event_importance",
        "weight_sum": "total_weight",
        "is_positive_sum": "positive_count",
        "is_negative_sum": "negative_count",
        "is_neutral_sum": "neutral_count",
    })
    
    # Calcula ratios
    grouped["news_count"] = grouped["positive_count"] + grouped["negative_count"] + grouped["neutral_count"]
    grouped["positive_ratio"] = grouped["positive_count"] / grouped["news_count"].clip(lower=1)
    grouped["negative_ratio"] = grouped["negative_count"] / grouped["news_count"].clip(lower=1)
    grouped["neutral_ratio"] = grouped["neutral_count"] / grouped["news_count"].clip(lower=1)
    
    # Sentimento ponderado (média ponderada pelo weight)
    weighted_sentiment = df.groupby(["ticker", "news_date"]).apply(
        lambda x: (
            (x["sentiment_score"] * x["weight"]).sum() / x["weight"].sum()
            if x["weight"].sum() > 0 else 0.0
        ),
        include_groups=False
    ).reset_index(name="weighted_sentiment")
    
    grouped = grouped.merge(weighted_sentiment, on=["ticker", "news_date"], how="left")
    grouped["weighted_sentiment"] = grouped["weighted_sentiment"].fillna(0.0)
    
    # Preenche NaN do std (quando há apenas 1 notícia)
    grouped["sentiment_std"] = grouped["sentiment_std"].fillna(0.0)
    
    logger.info(f"Features de notícias agregadas: {len(grouped)} registros (ativo/dia)")
    
    return grouped