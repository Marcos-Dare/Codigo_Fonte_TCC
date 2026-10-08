# app/scripts/verify_features.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import select
from app.database.connection import get_session, init_db
from app.database.models import DailyFeatures, Asset
from app.utils.logger import logger

def verify_features():
    init_db()
    session = get_session()
    
    print("\n" + "="*80)
    print("🔍 VERIFICAÇÃO DIRETA DA FEATURE STORE")
    print("="*80)
    
    # Busca todas as features
    features = session.execute(
        select(DailyFeatures).order_by(DailyFeatures.as_of_date.desc()).limit(50)
    ).scalars().all()
    
    if not features:
        print("⚠️  Nenhuma feature na tabela features_daily!")
        print("   Execute: python -m app.scripts.rebuild_features_only")
        session.close()
        return
    
    print(f"\nTotal de features na tabela: {len(features)}")
    print(f"\n{'DATA':<12} | {'TICKER':<8} | {'NOTÍCIAS':>8} | {'SENTIMENTO':>10} | {'IMPACTO':>8}")
    print("-" * 80)
    
    news_count = 0
    
    for f in features:
        # Extrai dados do JSON
        fj = f.features_json or {}
        
        ticker = fj.get('ticker', 'N/A')
        date_str = f.as_of_date.strftime('%Y-%m-%d')
        n_count = fj.get('news_count', 0)
        sentiment = fj.get('mean_sentiment', 0)
        impact = fj.get('mean_impact', 0)
        
        if n_count > 0:
            news_count += 1
            print(f"{date_str:<12} | {ticker:<8} | {n_count:>8} | {sentiment:>+10.3f} | {impact:>+8.3f} ✅")
    
    print("-" * 80)
    print(f"Registros COM notícias: {news_count} de {len(features)}")
    
        # Estatísticas gerais
    total_with_news = 0
    all_features = session.execute(select(DailyFeatures)).scalars().all()
    for f in all_features:
        fj = f.features_json or {}
        if fj.get('news_count', 0) > 0:
            total_with_news += 1
    
    print(f"\n📊 TOTAL NA TABELA:")
    total_features = len(all_features)  # ✅ CORRIGIDO
    print(f"   Total de registros: {total_features}")
    print(f"   Registros c/ notícias: {total_with_news}")
    
    print("="*80)
    session.close()

if __name__ == "__main__":
    verify_features()