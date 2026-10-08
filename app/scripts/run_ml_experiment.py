# app/scripts/run_ml_experiment.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from app.database.connection import get_session, init_db
from app.models.trainer import run_comparison_experiment
from app.utils.logger import logger

def main():
    init_db()
    session = get_session()
    
    try:
        logger.info("=== EXECUTANDO EXPERIMENTO DE MACHINE LEARNING ===")
        run_comparison_experiment(session)
        logger.info("\n✅ Experimento concluído.")
    except Exception as e:
        logger.error(f"Erro no experimento: {e}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    main()