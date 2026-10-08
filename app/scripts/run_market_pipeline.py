# app/scripts/run_market_pipeline.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from app.database.connection import get_session, init_db
from app.database.seed import seed_initial_data
from app.market.market_pipeline import run_market_data_pipeline
from app.utils.logger import logger

def main():
    logger.info("=== PIPELINE DE DADOS DE MERCADO ===")
    
    init_db()
    session = get_session()
    
    try:
        # Garante que os ativos estão cadastrados
        seed_initial_data(session)
        
        # Coleta dados de mercado (últimos 2 anos)
        run_market_data_pipeline(session, period="2y")
        
        logger.info("Pipeline de mercado concluído com sucesso.")
        
    except Exception as e:
        logger.error(f"Erro no pipeline de mercado: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    main()