# app/scripts/run_feature_store.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from datetime import datetime, timedelta
from app.database.connection import get_session, init_db
from app.database.seed import seed_initial_data
from app.features.feature_pipeline import build_feature_store
from app.utils.logger import logger

def main():
    logger.info("=== CONSTRUINDO FEATURE STORE ===")
    
    init_db()
    session = get_session()
    
    try:
        # Garante que ativos estão cadastrados
        seed_initial_data(session)
        
        # Define o período (últimos 2 anos, alinhado com dados de mercado)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=730)  # 2 anos
        
        # Constrói a feature store
        df = build_feature_store(
            session=session,
            start_date=start_date,
            end_date=end_date,
            feature_set_name="v1_news_market"
        )
        
        if not df.empty:
            logger.info(f"\nFeature store final:")
            logger.info(f"  Registros: {len(df)}")
            logger.info(f"  Ativos: {df['ticker'].nunique()}")
            logger.info(f"  Período: {df['date'].min()} a {df['date'].max()}")
            logger.info(f"  Colunas: {len(df.columns)}")
            
            # Mostra amostra
            logger.info(f"\nAmostra (primeiras 3 linhas):")
            sample_cols = ["ticker", "date", "close", "news_count", "mean_sentiment", "target_direction_1d"]
            available_cols = [c for c in sample_cols if c in df.columns]
            logger.info(f"\n{df[available_cols].head(3).to_string()}")
        
    except Exception as e:
        logger.error(f"Erro ao construir feature store: {e}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    main()