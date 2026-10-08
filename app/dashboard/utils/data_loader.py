# app/dashboard/utils/data_loader.py
import pandas as pd
import streamlit as st
from sqlalchemy import select
from app.database.connection import get_session, init_db
from app.database.models import (
    News, NewsAsset, Asset, SentimentAnalysis, 
    NewsAssetScore, DailyFeatures, ModelRun, ModelMetric, NewsTopic
)

@st.cache_data(ttl=300)  # Cache por 5 minutos
def load_dashboard_data():
    """Carrega todos os dados necessários para o dashboard."""
    init_db()
    session = get_session()
    
    try:
        # 1. Notícias com sentimento e scores
        news_query = (
            select(
                News.id,
                News.title,
                News.published_at,
                News.url,
                News.scope,
                SentimentAnalysis.label,
                SentimentAnalysis.sentiment_score,
                SentimentAnalysis.confidence_score,
                SentimentAnalysis.prob_positive,
                SentimentAnalysis.prob_neutral,
                SentimentAnalysis.prob_negative,
                Asset.ticker,
                Asset.company_name,
                NewsAssetScore.impact_score,
                NewsAssetScore.relevance_score,
                NewsAssetScore.recency_score,
            )
            .join(SentimentAnalysis, News.id == SentimentAnalysis.news_id)
            .join(NewsAsset, News.id == NewsAsset.news_id)
            .join(Asset, NewsAsset.asset_id == Asset.id)
            .join(NewsAssetScore, 
                  (NewsAssetScore.news_id == News.id) & 
                  (NewsAssetScore.asset_id == Asset.id))
            .order_by(News.published_at.desc())
        )
        
        news_data = session.execute(news_query).all()
        
        df_news = pd.DataFrame(news_data, columns=[
            'news_id', 'title', 'published_at', 'url', 'scope',
            'label', 'sentiment_score', 'confidence_score',
            'prob_positive', 'prob_neutral', 'prob_negative',
            'ticker', 'company_name', 'impact_score', 
            'relevance_score', 'recency_score'
        ])
        
        # 2. Tópicos
        topics_query = select(NewsTopic.news_id, NewsTopic.topic).order_by(NewsTopic.news_id)
        topics_data = session.execute(topics_query).all()
        df_topics = pd.DataFrame(topics_data, columns=['news_id', 'topic'])
        
        # Merge topics
        if not df_topics.empty:
            topics_agg = df_topics.groupby('news_id')['topic'].apply(list).reset_index()
            df_news = df_news.merge(topics_agg, on='news_id', how='left')
        else:
            df_news['topic'] = [[] for _ in range(len(df_news))]
        
        # 3. Feature store (agregada)
        features_query = select(DailyFeatures).where(DailyFeatures.feature_set == "v1_news_market")
        features_data = session.execute(features_query).scalars().all()
        
        features_list = []
        for f in features_data:
            fj = f.features_json or {}
            fj['asset_id'] = f.asset_id
            fj['as_of_date'] = f.as_of_date
            features_list.append(fj)
        
        df_features = pd.DataFrame(features_list)
        
        # 4. Modelos ML
        models_query = (
            select(ModelRun, ModelMetric)
            .join(ModelMetric, ModelRun.id == ModelMetric.model_run_id)
            .order_by(ModelRun.created_at.desc())
        )
        
        models_data = session.execute(models_query).all()
        
        models_list = []
        for run, metric in models_data:
            models_list.append({
                'run_name': run.run_name,
                'model_type': run.model_type,
                'feature_set': run.feature_set,
                'target_name': run.target_name,
                'metric_name': metric.metric_name,
                'metric_value': metric.metric_value,
                'created_at': run.created_at
            })
        
        df_models = pd.DataFrame(models_list)
        
        # 5. Assets
        assets_query = select(Asset).where(Asset.is_active == True)
        assets_data = session.execute(assets_query).scalars().all()
        
        df_assets = pd.DataFrame([{
            'id': a.id,
            'ticker': a.ticker,
            'company_name': a.company_name,
            'sector': a.sector
        } for a in assets_data])
        
        return {
            'news': df_news,
            'features': df_features,
            'models': df_models,
            'assets': df_assets
        }
        
    finally:
        session.close()

def get_summary_stats(df_news, df_features):
    """Calcula estatísticas resumidas para o dashboard."""
    stats = {
        'total_news': df_news['news_id'].nunique(),
        'total_assets': df_news['ticker'].nunique(),
        'total_days_with_news': 0,
        'avg_sentiment': 0.0,
        'positive_pct': 0.0,
        'negative_pct': 0.0,
        'neutral_pct': 0.0,
    }
    
    if not df_news.empty:
        # Remove duplicatas por news_id para contagens globais
        df_unique = df_news.drop_duplicates(subset=['news_id'])
        
        stats['total_news'] = len(df_unique)
        stats['avg_sentiment'] = df_unique['sentiment_score'].mean()
        
        label_counts = df_unique['label'].value_counts()
        total = len(df_unique)
        stats['positive_pct'] = label_counts.get('POSITIVO', 0) / total * 100
        stats['negative_pct'] = label_counts.get('NEGATIVO', 0) / total * 100
        stats['neutral_pct'] = label_counts.get('NEUTRO', 0) / total * 100
    
    if not df_features.empty and 'news_count' in df_features.columns:
        stats['total_days_with_news'] = (df_features['news_count'] > 0).sum()
    
    return stats