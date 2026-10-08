# app/scripts/query_db.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import select, func
from app.database.connection import get_session, init_db
from app.database.models import Asset, NewsAsset, NewsTopic, News, SentimentAnalysis, NewsAssetScore
from app.utils.logger import logger
from app.database.models import Asset, NewsAsset, NewsTopic, News, SentimentAnalysis, NewsAssetScore, MarketData

def main():
    init_db()
    session = get_session()
    
    print("\n" + "="*80)
    print("📊 RELATÓRIO COMPLETO DO SISTEMA (FASE 6)")
    print("="*80)
    
    # 1. ATIVOS
    stmt_assets = (
        select(Asset.ticker, func.count(NewsAsset.news_id).label('total'))
        .join(NewsAsset, Asset.id == NewsAsset.asset_id)
        .group_by(Asset.ticker)
        .order_by(func.count(NewsAsset.news_id).desc())
        .limit(10)
    )
    results_assets = session.execute(stmt_assets).all()
    
    print(f"\n[1] TOP 10 ATIVOS POR MENÇÃO")
    print("-" * 30)
    if results_assets:
        for ticker, count in results_assets:
            print(f"{ticker:<10} | {count:>3} notícias")
    else:
        print("⚠️  Nenhuma notícia vinculada.")

    # 2. TÓPICOS
    stmt_topics = (
        select(NewsTopic.topic, func.count(NewsTopic.news_id).label('total'))
        .group_by(NewsTopic.topic)
        .order_by(func.count(NewsTopic.news_id).desc())
    )
    results_topics = session.execute(stmt_topics).all()
    
    print(f"\n[2] TÓPICOS IDENTIFICADOS")
    print("-" * 40)
    if results_topics:
        for topic, count in results_topics:
            print(f"{topic:<25} | {count:>3}")
    else:
        print("⚠️  Nenhum tópico.")

    # ============================================================
    # 3. SENTIMENTO
    # ============================================================
    total_sentiments = session.execute(select(func.count(SentimentAnalysis.id))).scalar()
    
    print(f"\n[3] ANÁLISE DE SENTIMENTO")
    print("-" * 40)
    print(f"Total de análises: {total_sentiments}")

    # 4. SCORES DE IMPACTO (NOVO!)
    print(f"\n[4] SCORES DE IMPACTO POR ATIVO")
    print("-" * 80)
    
    stmt_impact = (
        select(
            Asset.ticker,
            func.count(NewsAssetScore.id).label('total_scores'),
            func.avg(NewsAssetScore.impact_score).label('avg_impact'),
            func.avg(NewsAssetScore.relevance_score).label('avg_relevance'),
            func.avg(NewsAssetScore.recency_score).label('avg_recency')
        )
        .join(NewsAssetScore, Asset.id == NewsAssetScore.asset_id)
        .group_by(Asset.ticker)
        .order_by(func.avg(NewsAssetScore.impact_score).desc())
    )
    
    results_impact = session.execute(stmt_impact).all()
    
    if results_impact:
        print(f"{'TICKER':<10} | {'SCORES':>7} | {'IMPACT':>8} | {'RELEV':>7} | {'RECEN':>7}")
        print("-" * 80)
        for ticker, total, avg_impact, avg_relev, avg_recen in results_impact:
            print(f"{ticker:<10} | {total:>7} | {avg_impact:>+8.3f} | {avg_relev:>7.3f} | {avg_recen:>7.3f}")
    else:
        print("⚠️  Nenhum score de impacto calculado.")

    # 5. TOP 5 NOTÍCIAS POR IMPACTO
    print(f"\n[5] TOP 5 NOTÍCIAS POR IMPACTO (Últimas processadas)")
    print("-" * 80)
    
    stmt_top_news = (
        select(
            News.title,
            Asset.ticker,
            NewsAssetScore.impact_score,
            NewsAssetScore.relevance_score,
            NewsAssetScore.recency_score,
            SentimentAnalysis.label
        )
        .join(NewsAssetScore, News.id == NewsAssetScore.news_id)
        .join(Asset, NewsAssetScore.asset_id == Asset.id)
        .join(SentimentAnalysis, News.id == SentimentAnalysis.news_id)
        .order_by(NewsAssetScore.impact_score.desc())
        .limit(5)
    )
    
    results_top = session.execute(stmt_top_news).all()
    
    if results_top:
        for title, ticker, impact, relev, recen, label in results_top:
            title_short = title[:50] + "..." if len(title) > 50 else title
            print(f"{ticker:<8} | {label:<10} | Impact: {impact:>+6.3f} | Relev: {relev:.3f} | Recen: {recen:.3f}")
            print(f"         {title_short}")
            print()
    else:
        print("⚠️  Nenhuma notícia com score.")

    # 6. CONTAGEM GERAL
    total_news = session.execute(select(func.count(News.id))).scalar()
    total_links = session.execute(select(func.count(NewsAsset.id))).scalar()
    total_topics = session.execute(select(func.count(NewsTopic.id))).scalar()
    total_scores = session.execute(select(func.count(NewsAssetScore.id))).scalar()
    
    print(f"\n[6] CONTAGEM GERAL")
    print("-" * 40)
    print(f"   Notícias coletadas:      {total_news:>6}")
    print(f"   Vínculos com ativos:     {total_links:>6}")
    print(f"   Análises de sentimento:  {total_sentiments:>6}")
    print(f"   Tópicos classificados:   {total_topics:>6}")
    print(f"   Scores de impacto:       {total_scores:>6}")
    
    print("\n" + "="*80 + "\n")
    session.close()

    # ============================================================
    # 7. DADOS DE MERCADO
    # ============================================================
    total_market = session.execute(select(func.count(MarketData.id))).scalar()
    
    stmt_market_by_asset = (
        select(
            Asset.ticker,
            func.count(MarketData.id).label('total_days'),
            func.min(MarketData.date).label('first_date'),
            func.max(MarketData.date).label('last_date')
        )
        .join(MarketData, Asset.id == MarketData.asset_id)
        .group_by(Asset.ticker)
        .order_by(Asset.ticker)
    )
    
    results_market = session.execute(stmt_market_by_asset).all()
    
    print(f"\n[7] DADOS DE MERCADO")
    print("-" * 80)
    print(f"Total de registros: {total_market}")
    
    if results_market:
        print(f"\n{'TICKER':<10} | {'DIAS':>6} | {'DE':>12} | {'ATÉ':>12}")
        print("-" * 80)
        for ticker, days, first, last in results_market:
            first_str = first.strftime('%Y-%m-%d') if first else 'N/A'
            last_str = last.strftime('%Y-%m-%d') if last else 'N/A'
            print(f"{ticker:<10} | {days:>6} | {first_str:>12} | {last_str:>12}")
    else:
        print("⚠️  Nenhum dado de mercado coletado.")

if __name__ == "__main__":
    main()