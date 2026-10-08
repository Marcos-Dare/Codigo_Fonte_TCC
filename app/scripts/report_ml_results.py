# app/scripts/report_ml_results.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import select
from app.database.connection import get_session, init_db
from app.database.models import ModelRun, ModelMetric
from app.utils.logger import logger

def main():
    init_db()
    session = get_session()
    
    print("\n" + "="*80)
    print("📊 RELATÓRIO DE MODELOS DE MACHINE LEARNING")
    print("="*80)
    
    runs = session.execute(select(ModelRun).order_by(ModelRun.created_at.desc())).scalars().all()
    
    if not runs:
        print("⚠️  Nenhum modelo treinado ainda.")
        print("   Execute: python -m app.scripts.run_ml_experiment")
        session.close()
        return
    
    print(f"\n{'RUN NAME':<50} | {'MODEL':<25} | {'FEATURE SET':<20}")
    print("-"*100)
    
    for run in runs[-15:]:  # últimos 15 modelos
        print(f"{run.run_name[:50]:<50} | {run.model_type:<25} | {run.feature_set:<20}")
    
    print(f"\nTotal de modelos treinados: {len(runs)}")
    
    # Métricas detalhadas do último run de cada feature set
    print(f"\n{'='*80}")
    print("📈 MÉTRICAS DETALHADAS (últimos treinos)")
    print("="*80)
    
    for feature_set in ['A_market_only', 'B_news_only', 'C_combined']:
        print(f"\n🔹 Feature Set: {feature_set}")
        print("-"*80)
        
        runs_fs = [r for r in runs if feature_set in r.run_name]
        if not runs_fs:
            print("  (sem modelos)")
            continue
        
        for run in runs_fs[-3:]:  # últimos 3
            print(f"\n  🤖 Modelo: {run.model_type}")
            print(f"  Target: {run.target_name}")
            
            metrics = session.execute(
                select(ModelMetric).where(ModelMetric.model_run_id == run.id)
            ).scalars().all()
            
            for m in metrics:
                print(f"    {m.metric_name:<20}: {m.metric_value:.4f}")
    
    print("\n" + "="*80)
    session.close()

if __name__ == "__main__":
    main()