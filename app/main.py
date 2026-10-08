# app/main.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.database.connection import init_db, get_session
from app.database.seed import seed_initial_data
from app.collectors.pipeline import run_collection_pipeline
from app.utils.logger import logger

def main():
    logger.info("=== INICIANDO SISTEMA ===")
    
    # 1. Garante que o banco existe
    init_db()
    
    session = get_session()
    try:
        # 2. Garante que temos fontes e ativos (Idempotente)
        seed_initial_data(session)
        
        # 3. Executa a Coleta de Notícias (Fase 2)
        logger.info("Iniciando Pipeline de Coleta de Notícias (Últimos 7 dias)...")
        run_collection_pipeline(session, days_back=7)
        
    except Exception as e:
        logger.error(f"Erro crítico na execução principal: {e}")
    finally:
        session.close()
        
    logger.info("=== EXECUÇÃO CONCLUÍDA ===")

if __name__ == "__main__":
    main()