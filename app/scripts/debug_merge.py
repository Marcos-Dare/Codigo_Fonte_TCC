# app/scripts/debug_merge.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import select, func
from datetime import datetime, timedelta
from app.database.connection import get_session, init_db
from app.database.models import News, NewsAssetScore, MarketData, Asset
from app.features.news_features import aggregate_news_features_by_day
from app.features.market_features import get_market_features_by_day
from app.utils.logger import logger
from app.utils.time_utils import to_naive_datetime
import pandas as pd

def debug_merge():
    init_db()
    session = get_session()
    
    print("\n" + "="*80)
    print("🔍 DEBUG DO MERGE: NOTÍCIAS + MERCADO")
    print("="*80)
    
    # 1. Verifica scores de impacto
    print("\n[1] SCORES DE IMPACTO NO BANCO")
    print("-" * 80)
    
    scores = session.execute(
        select(NewsAssetScore, News.published_at, Asset.ticker)
        .join(News, NewsAssetScore.news_id == News.id)
        .join(Asset, NewsAssetScore.asset_id == Asset.id)
        .limit(10)
    ).all()
    
    if scores:
        print(f"{'DATA':<20} | {'TICKER':<8} | {'IMPACT':>8} | {'SENTIMENT':>10}")
        print("-" * 80)
        for score, pub_date, ticker in scores:
            print(f"{pub_date:<20} | {ticker:<8} | {score.impact_score:>+8.3f} | {score.sentiment_score:>+10.3f}")
    else:
        print("⚠️  Nenhum score de impacto encontrado.")
        return
    
    # 2. Testa aggregate_news_features_by_day
    print("\n[2] AGREGAÇÃO DE NOTÍCIAS POR DIA")
    print("-" * 80)
    
    end_date = to_naive_datetime(datetime.now())
    start_date = end_date - timedelta(days=30)
    
    news_df = aggregate_news_features_by_day(session, start_date, end_date)
    
    if news_df.empty:
        print("⚠️  aggregate_news_features_by_day retornou DataFrame vazio!")
        print("   Verificando query SQL diretamente...")
        
        # Query direta para debug
        stmt = (
            select(
                Asset.ticker,
                func.date(News.published_at).label("news_date"),
                func.count(NewsAssetScore.id).label("count")
            )
            .join(NewsAssetScore, Asset.id == NewsAssetScore.asset_id)
            .join(News, NewsAssetScore.news_id == News.id)
            .where(News.published_at >= start_date)
            .group_by(Asset.ticker, func.date(News.published_at))
            .order_by(func.date(News.published_at).desc())
            .limit(10)
        )
        
        results = session.execute(stmt).all()
        
        if results:
            print(f"\n   Query SQL direta encontrou {len(results)} registros:")
            for ticker, news_date, count in results:
                print(f"   {news_date} | {ticker:<8} | {count} scores")
        else:
            print("   ❌ Query SQL também não encontrou nada.")
            print(f"   Range: {start_date.date()} a {end_date.date()}")
    else:
        print(f"✅ DataFrame com {len(news_df)} registros")
        print(f"\nAmostra (primeiras 5 linhas):")
        print(news_df[['ticker', 'news_date', 'news_count', 'mean_sentiment']].head().to_string())
        
        print(f"\nTipos de dados:")
        print(f"   news_date: {news_df['news_date'].dtype}")
        print(f"   news_count: {news_df['news_count'].dtype}")
    
    # 3. Testa get_market_features_by_day
    print("\n[3] FEATURES DE MERCADO")
    print("-" * 80)
    
    market_df = get_market_features_by_day(session, start_date, end_date)
    
    if market_df.empty:
        print("⚠️  get_market_features_by_day retornou DataFrame vazio!")
    else:
        print(f"✅ DataFrame com {len(market_df)} registros")
        print(f"\nAmostra (primeiras 5 linhas):")
        print(market_df[['ticker', 'date', 'close']].head().to_string())
        
        print(f"\nTipos de dados:")
        print(f"   date: {market_df['date'].dtype}")
        print(f"   close: {market_df['close'].dtype}")
    
    # 4. Testa o merge
    if not news_df.empty and not market_df.empty:
        print("\n[4] TESTE DE MERGE")
        print("-" * 80)
        
        # Normaliza datas
        news_df['news_date'] = pd.to_datetime(news_df['news_date'])
        market_df['date'] = pd.to_datetime(market_df['date'])
        
        # Renomeia para merge
        news_df_renamed = news_df.rename(columns={'news_date': 'date'})
        
        print(f"Antes do merge:")
        print(f"   news_df: {len(news_df_renamed)} linhas")
        print(f"   market_df: {len(market_df)} linhas")
        
        # Verifica se há sobreposição de datas
        news_dates = set(news_df_renamed['date'].dt.date)
        market_dates = set(market_df['date'].dt.date)
        common_dates = news_dates.intersection(market_dates)
        
        print(f"\nDatas em news_df: {len(news_dates)}")
        print(f"Datas em market_df: {len(market_dates)}")
        print(f"Datas em comum: {len(common_dates)}")
        
        if common_dates:
            print(f"\nExemplos de datas em comum: {list(common_dates)[:5]}")
        else:
            print("\n❌ PROBLEMA: Não há datas em comum!")
            print(f"   Últimas 5 datas em news_df: {sorted(news_dates)[-5:]}")
            print(f"   Últimas 5 datas em market_df: {sorted(market_dates)[-5:]}")
        
        # Tenta o merge
        if 'asset_id' in news_df_renamed.columns:
            news_df_renamed = news_df_renamed.drop(columns=['asset_id'])
        
        merged = market_df.merge(
            news_df_renamed,
            on=['ticker', 'date'],
            how='left'
        )
        
        print(f"\nApós o merge:")
        print(f"   merged: {len(merged)} linhas")
        
        # Conta quantos têm notícias
        has_news = (merged['news_count'] > 0).sum() if 'news_count' in merged.columns else 0
        print(f"   Registros COM notícias: {has_news}")
        
        if has_news > 0:
            print(f"\n✅ SUCESSO! Exemplo de linha com notícias:")
            sample = merged[merged['news_count'] > 0].head(1)
            print(sample[['ticker', 'date', 'close', 'news_count', 'mean_sentiment']].to_string())
        else:
            print("\n❌ PROBLEMA: Merge não encontrou correspondências.")
            print("   Possíveis causas:")
            print("   - Diferença de timezone (aware vs naive)")
            print("   - Diferença de granularidade (data vs datetime)")
            print("   - Problema nos dados de origem")
    
    print("\n" + "="*80)
    session.close()

if __name__ == "__main__":
    debug_merge()