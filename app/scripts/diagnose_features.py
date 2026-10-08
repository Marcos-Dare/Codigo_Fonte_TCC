# app/scripts/diagnose_features.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.database.connection import get_session, init_db
from app.database.models import DailyFeatures, Asset
from datetime import datetime, timedelta
import json

def main():
    init_db()
    session = get_session()
    
    print("\n" + "="*80)
    print("🔍 DIAGNÓSTICO DA FEATURE STORE")
    print("="*80)
    
    # Busca todas as features do feature_set atual
    stmt = (
        select(DailyFeatures)
        .where(DailyFeatures.feature_set == "v1_news_market")
        .order_by(DailyFeatures.as_of_date)
    )
    
    features = session.execute(stmt).scalars().all()
    
    if not features:
        print("⚠️  Nenhuma feature encontrada.")
        session.close()
        return
    
    # Converte para DataFrame
    data = []
    for f in features:
        row = {
            "asset_id": f.asset_id,
            "date": f.as_of_date,
        }
        # Extrai campos do JSON
        if f.features_json:
            row.update(f.features_json)
        data.append(row)
    
    df = pd.DataFrame(data)
    df["date"] = pd.to_datetime(df["date"])
    
    # Estatísticas gerais
    print(f"\n📊 ESTATÍSTICAS GERAIS")
    print("-" * 80)
    print(f"Total de registros: {len(df)}")
    print(f"Período: {df['date'].min().date()} a {df['date'].max().date()}")
    print(f"Ativos únicos: {df['asset_id'].nunique()}")
    
    # Distribuição de notícias
    print(f"\n📰 DISTRIBUIÇÃO DE NOTÍCIAS")
    print("-" * 80)
    
    days_with_news = (df["news_count"] > 0).sum()
    days_without_news = (df["news_count"] == 0).sum()
    
    print(f"Dias COM notícias:    {days_with_news:>6} ({100*days_with_news/len(df):.1f}%)")
    print(f"Dias SEM notícias:    {days_without_news:>6} ({100*days_without_news/len(df):.1f}%)")
    
    if days_with_news > 0:
        # Mostra as datas que têm notícias
        df_with_news = df[df["news_count"] > 0].copy()
        
        print(f"\n📅 DATAS COM NOTÍCIAS (últimas 10):")
        print("-" * 80)
        print(f"{'DATA':<12} | {'NOTÍCIAS':>8} | {'SENT MÉDIO':>10} | {'IMPACTO':>8}")
        print("-" * 80)
        
        for _, row in df_with_news.tail(10).iterrows():
            print(f"{row['date'].strftime('%Y-%m-%d'):<12} | {row['news_count']:>8.0f} | {row['mean_sentiment']:>+10.3f} | {row['mean_impact']:>+8.3f}")
        
        # Estatísticas dos dias com notícias
        print(f"\n📈 ESTATÍSTICAS DOS DIAS COM NOTÍCIAS:")
        print("-" * 80)
        print(f"Média de notícias/dia:    {df_with_news['news_count'].mean():.1f}")
        print(f"Máx notícias em 1 dia:    {df_with_news['news_count'].max():.0f}")
        print(f"Sentimento médio:         {df_with_news['mean_sentiment'].mean():+.3f}")
        print(f"Impacto médio:            {df_with_news['mean_impact'].mean():+.3f}")
    
    # Mostra amostra dos últimos 7 dias
    print(f"\n🕐 ÚLTIMOS 7 DIAS (deve ter notícias):")
    print("-" * 80)
    recent = df.tail(7 * df['asset_id'].nunique())  # últimos 7 dias de cada ativo
    
    sample_cols = ["date", "asset_id", "news_count", "mean_sentiment", "mean_impact"]
    available_cols = [c for c in sample_cols if c in recent.columns]
    
    print(recent[available_cols].to_string())
    
    print("\n" + "="*80)
    print("✅ DIAGNÓSTICO CONCLUÍDO")
    print("="*80)
    
    session.close()

if __name__ == "__main__":
    main()