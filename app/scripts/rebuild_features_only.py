# app/scripts/rebuild_features_only.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import delete, select, func
from datetime import datetime, timedelta
from app.database.connection import get_session, init_db
from app.database.models import DailyFeatures, MarketData, News
from app.features.feature_pipeline import build_feature_store
from app.utils.logger import logger
from app.utils.time_utils import to_naive_datetime

def rebuild_features():
    init_db()
    session = get_session()
    
    try:
        logger.info("=" * 80)
        logger.info("🔄 RECONSTRUÇÃO DA FEATURE STORE (preservando notícias)")
        logger.info("=" * 80)
        
        # 1. Verifica notícias existentes
        news_count = session.execute(select(func.count(News.id))).scalar()
        logger.info(f"\n[1/3] Notícias no banco: {news_count}")
        
        if news_count == 0:
            logger.error("❌ Nenhuma notícia encontrada! Execute force_news_collection primeiro.")
            return
        
        # 2. Verifica dados de mercado
        market_count = session.execute(select(func.count(MarketData.id))).scalar()
        logger.info(f"[2/3] Registros de mercado: {market_count}")
        
        if market_count == 0:
            logger.error("❌ Nenhum dado de mercado! Execute run_market_pipeline primeiro.")
            return
        
        # 3. Limpa APENAS a feature store
        logger.info("\n[3/3] Reconstruindo feature store...")
        session.execute(delete(DailyFeatures))
        session.commit()
        
        # Define range: de 2 anos atrás até hoje
        end_date = to_naive_datetime(datetime.now())
        start_date = end_date - timedelta(days=730)
        
        logger.info(f"Período: {start_date.date()} a {end_date.date()}")
        
        df = build_feature_store(
            session=session,
            start_date=start_date,
            end_date=end_date,
            feature_set_name="v1_news_market"
        )
        
        # Relatório final
        logger.info("\n" + "=" * 80)
        logger.info("📊 RELATÓRIO FINAL")
        logger.info("=" * 80)
        
        features_count = session.execute(select(func.count(DailyFeatures.id))).scalar()
        logger.info(f"Features na store: {features_count}")
        
        if not df.empty and 'news_count' in df.columns:
            days_with_news = (df['news_count'] > 0).sum()
            logger.info(f"Dias COM notícias: {days_with_news}")
            
            # Mostra os dias com notícias
            if days_with_news > 0:
                df_news = df[df['news_count'] > 0].copy()
                logger.info(f"\n📅 Dias com notícias:")
                for _, row in df_news.head(10).iterrows():
                    ticker = row.get('ticker', 'N/A')
                    date = row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else row['date']
                    news_count = row['news_count']
                    sentiment = row.get('mean_sentiment', 0)
                    logger.info(f"  {date} | {ticker:<8} | {news_count} notícias | Sent: {sentiment:+.3f}")
        
        logger.info("=" * 80)
        logger.info("✅ RECONSTRUÇÃO CONCLUÍDA")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error(f"Erro: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
    finally:
        session.close()

if __name__ == "__main__":
    rebuild_features()