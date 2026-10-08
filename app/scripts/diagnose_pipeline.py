# app/scripts/diagnose_pipeline.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.database.connection import get_session, init_db
from app.database.models import (
    News, NewsAsset, NewsAssetScore, SentimentAnalysis,
    NewsTopic, Asset, DailyFeatures
)
from datetime import datetime

def main():
    init_db()
    session = get_session()
    
    print("\n" + "="*80)
    print("🔍 DIAGNÓSTICO COMPLETO DO PIPELINE")
    print("="*80)
    
    # 1. Total de notícias coletadas
    total_news = session.execute(select(func.count(News.id))).scalar()
    valid_news = session.execute(
        select(func.count(News.id)).where(News.is_valid == True)
    ).scalar()
    
    print(f"\n[1] NOTÍCIAS COLETADAS")
    print("-" * 80)
    print(f"Total de notícias:     {total_news:>6}")
    print(f"Notícias válidas:      {valid_news:>6}")
    
    if total_news == 0:
        print("⚠️  NENHUMA NOTÍCIA COLETADA! Verifique a FASE 2 (coleta).")
        session.close()
        return
    
    # 2. Datas das notícias
    date_range = session.execute(
        select(func.min(News.published_at), func.max(News.published_at))
    ).one()
    
    print(f"Data mais antiga:      {date_range[0]}")
    print(f"Data mais recente:     {date_range[1]}")
    
    # 3. Vínculos com ativos
    total_links = session.execute(select(func.count(NewsAsset.id))).scalar()
    
    print(f"\n[2] VÍNCULOS NOTÍCIA-ATIVO")
    print("-" * 80)
    print(f"Total de vínculos:     {total_links:>6}")
    
    if total_links == 0:
        print("⚠️  NENHUM VÍNCULO ENCONTRADO! Verifique a FASE 3 (identificação de ativos).")
        print("   Possíveis causas:")
        print("   - Notícias não mencionam os 15 ativos do seed")
        print("   - Problema na regex ou matching de aliases")
        session.close()
        return
    
    # 4. Análise de sentimento
    total_sentiments = session.execute(select(func.count(SentimentAnalysis.id))).scalar()
    
    print(f"\n[3] ANÁLISE DE SENTIMENTO")
    print("-" * 80)
    print(f"Total de análises:     {total_sentiments:>6}")
    
    if total_sentiments == 0:
        print("⚠️  NENHUMA ANÁLISE DE SENTIMENTO! Verifique a FASE 5.")
        session.close()
        return
    
    # 5. Scores de impacto
    total_scores = session.execute(select(func.count(NewsAssetScore.id))).scalar()
    
    print(f"\n[4] SCORES DE IMPACTO")
    print("-" * 80)
    print(f"Total de scores:       {total_scores:>6}")
    
    if total_scores == 0:
        print("⚠️  NENHUM SCORE CALCULADO! Verifique a FASE 6.")
        session.close()
        return
    
    # 6. Amostra de notícias com vínculos
    print(f"\n[5] AMOSTRA DE NOTÍCIAS VINCULADAS (últimas 5)")
    print("-" * 80)
    
    stmt = (
        select(
            News.title,
            News.published_at,
            Asset.ticker,
            NewsAssetScore.impact_score,
            NewsAssetScore.sentiment_score
        )
        .join(NewsAsset, News.id == NewsAsset.news_id)
        .join(Asset, NewsAsset.asset_id == Asset.id)
        .join(NewsAssetScore, NewsAsset.news_id == NewsAssetScore.news_id)
        .where(NewsAsset.asset_id == NewsAssetScore.asset_id)
        .order_by(News.published_at.desc())
        .limit(5)
    )
    
    samples = session.execute(stmt).all()
    
    if samples:
        for title, pub_date, ticker, impact, sentiment in samples:
            title_short = title[:60] + "..." if len(title) > 60 else title
            print(f"[{pub_date.strftime('%Y-%m-%d')}] {ticker} | Sent: {sentiment:+.3f} | Impact: {impact:+.3f}")
            print(f"  {title_short}\n")
    else:
        print("⚠️  Nenhuma notícia vinculada encontrada.")
    
    # 7. Features na tabela daily_features
    total_features = session.execute(select(func.count(DailyFeatures.id))).scalar()
    features_with_news = session.execute(
        select(func.count(DailyFeatures.id))
        .where(DailyFeatures.features_json["news_count"].as_integer() > 0)
    ).scalar()
    
    print(f"\n[6] FEATURE STORE")
    print("-" * 80)
    print(f"Total de registros:    {total_features:>6}")
    print(f"Registros c/ notícias: {features_with_news:>6}")
    
    if features_with_news == 0:
        print("⚠️  NENHUMA FEATURE TEM NOTÍCIAS!")
        print("   Verifique a FASE 8 (agregação de features).")
        print("   Possível causa: as notícias estão fora do range de datas da feature store.")
    
    # 8. Range de datas comparativo
    news_dates = session.execute(
        select(func.min(News.published_at), func.max(News.published_at))
        .where(News.id.in_(
            select(NewsAsset.news_id)
        ))
    ).one()
    
    feature_dates = session.execute(
        select(func.min(DailyFeatures.as_of_date), func.max(DailyFeatures.as_of_date))
    ).one()
    
    print(f"\n[7] COMPARAÇÃO DE DATAS")
    print("-" * 80)
    print(f"Datas das notícias:    {news_dates[0]} a {news_dates[1]}")
    print(f"Datas das features:    {feature_dates[0]} a {feature_dates[1]}")
    
    # Verifica se há sobreposição
    if news_dates[0] and feature_dates[0]:
        news_start = news_dates[0].date() if hasattr(news_dates[0], 'date') else news_dates[0]
        news_end = news_dates[1].date() if hasattr(news_dates[1], 'date') else news_dates[1]
        feat_start = feature_dates[0].date() if hasattr(feature_dates[0], 'date') else feature_dates[0]
        feat_end = feature_dates[1].date() if hasattr(feature_dates[1], 'date') else feature_dates[1]
        
        if news_end < feat_start:
            print("⚠️  PROBLEMA: Notícias são ANTERIORES ao range da feature store!")
            print(f"   As notícias terminam em {news_end} mas a feature store começa em {feat_start}")
        elif news_start > feat_end:
            print("⚠️  PROBLEMA: Notícias são POSTERIORES ao range da feature store!")
        else:
            print("✅ As datas das notícias estão dentro do range da feature store.")
    
    print("\n" + "="*80)
    session.close()

if __name__ == "__main__":
    main()