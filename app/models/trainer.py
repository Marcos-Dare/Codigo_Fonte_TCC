# app/models/trainer.py
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from sklearn.model_selection import TimeSeriesSplit
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, classification_report, confusion_matrix
)
import xgboost as xgb
import joblib
from datetime import datetime
from app.database.models import DailyFeatures, Asset, ModelRun, ModelMetric
from app.config.model_config import CLASSIFICATION_MODELS, FEATURE_SETS, TARGET_HORIZONS
from app.utils.logger import logger

def load_feature_store(session: Session, feature_set_name: str = "v1_news_market") -> pd.DataFrame:
    """Carrega a feature store do banco."""
    logger.info(f"Carregando feature store '{feature_set_name}'...")
    
    features = session.execute(
        select(DailyFeatures).where(DailyFeatures.feature_set == feature_set_name)
    ).scalars().all()
    
    if not features:
        logger.warning("Nenhuma feature encontrada.")
        return pd.DataFrame()
    
    data = []
    for f in features:
        row = {
            "asset_id": f.asset_id,
            "as_of_date": f.as_of_date
        }
        if f.features_json:
            row.update(f.features_json)
        data.append(row)
    
    df = pd.DataFrame(data)
    df["as_of_date"] = pd.to_datetime(df["as_of_date"])
    
    logger.info(f"Feature store carregada: {len(df)} registros")
    return df

def prepare_dataset(df: pd.DataFrame, feature_names: list, target_col: str) -> tuple:
    """
    Prepara dataset para treino.
    Remove NaNs e garante alinhamento temporal.
    """
    # Remove linhas com NaN no target (últimos dias)
    df_clean = df.dropna(subset=[target_col])
    
    # Remove NaNs nas features
    feature_cols = [c for c in feature_names if c in df_clean.columns]
    df_clean = df_clean.dropna(subset=feature_cols)
    
    X = df_clean[feature_cols].values
    y = df_clean[target_col].values
    
    logger.info(f"Dataset preparado: {len(X)} amostras, {len(feature_cols)} features")
    logger.info(f"Target '{target_col}': {np.bincount(y.astype(int)) if len(np.unique(y)) <= 10 else 'continuous'}")
    
    return X, y, df_clean

def train_and_evaluate(
    session: Session,
    X: np.ndarray,
    y: np.ndarray,
    model_name: str,
    feature_set_name: str,
    target_col: str,
    run_name: str
) -> dict:
    """
    Treina um modelo com TimeSeriesSplit (walk-forward validation).
    Retorna métricas.
    """
    logger.info(f"\n=== Treinando {model_name} para {target_col} ===")
    
    model_config = CLASSIFICATION_MODELS[model_name]
    
    # Cria instância do modelo
    if model_config["class"] == "LogisticRegression":
        model = LogisticRegression(**model_config["params"])
    elif model_config["class"] == "RandomForestClassifier":
        model = RandomForestClassifier(**model_config["params"])
    elif model_config["class"] == "XGBClassifier":
        model = xgb.XGBClassifier(**model_config["params"], eval_metric='logloss')
    else:
        raise ValueError(f"Modelo desconhecido: {model_config['class']}")
    
    # TimeSeriesSplit para validação temporal
    tscv = TimeSeriesSplit(n_splits=5)
    
    all_y_true = []
    all_y_pred = []
    all_y_prob = []
    
    for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]
        
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        
        try:
            y_prob = model.predict_proba(X_test)[:, 1]
        except:
            y_prob = np.zeros(len(y_test))
        
        all_y_true.extend(y_test)
        all_y_pred.extend(y_pred)
        all_y_prob.extend(y_prob)
    
    all_y_true = np.array(all_y_true)
    all_y_pred = np.array(all_y_pred)
    all_y_prob = np.array(all_y_prob)
    
    # Calcula métricas
    metrics = {
        "accuracy": accuracy_score(all_y_true, all_y_pred),
        "precision": precision_score(all_y_true, all_y_pred, zero_division=0),
        "recall": recall_score(all_y_true, all_y_pred, zero_division=0),
        "f1": f1_score(all_y_true, all_y_pred, zero_division=0),
    }
    
    # ROC-AUC (só se houver variação nas classes)
    if len(np.unique(all_y_true)) > 1:
        try:
            metrics["roc_auc"] = roc_auc_score(all_y_true, all_y_prob)
        except:
            metrics["roc_auc"] = 0.5
    else:
        metrics["roc_auc"] = 0.5
    
    # Treina modelo final com todos os dados
    model.fit(X, y)
    
    # Salva no banco
    model_run = ModelRun(
        run_name=run_name,
        model_type=model_name,
        target_name=target_col,
        horizon_days=int(target_col.split('_')[-1].replace('d', '')) if 'd' in target_col else 0,
        feature_set=feature_set_name,
        train_start=datetime.now(),
        train_end=datetime.now(),
        valid_start=datetime.now(),
        valid_end=datetime.now(),
        test_start=datetime.now(),
        test_end=datetime.now()
    )
    session.add(model_run)
    session.flush()
    
    for metric_name, metric_value in metrics.items():
        metric = ModelMetric(
            model_run_id=model_run.id,
            metric_name=metric_name,
            metric_value=float(metric_value),
            dataset_split="time_series_cv"
        )
        session.add(metric)
    
    session.commit()
    
    # Log
    logger.info(f"Resultados para {model_name}:")
    for k, v in metrics.items():
        logger.info(f"  {k}: {v:.4f}")
    
    return {
        "model": model,
        "metrics": metrics,
        "model_run_id": model_run.id
    }

def run_comparison_experiment(session: Session):
    """
    Executa o experimento principal: compara modelos A, B e C.
    """
    logger.info("\n" + "="*80)
    logger.info("🧪 EXPERIMENTO PRINCIPAL: COMPARAÇÃO A vs B vs C")
    logger.info("="*80)
    
    df = load_feature_store(session)
    
    if df.empty:
        logger.error("Feature store vazia. Abortando.")
        return
    
    # Escolhe o target (direção de 3 dias)
    target_col = "target_direction_3d"
    
    if target_col not in df.columns:
        logger.error(f"Target '{target_col}' não encontrado.")
        return
    
    results_summary = []
    
    for feature_set_key, feature_names in FEATURE_SETS.items():
        logger.info(f"\n{'='*80}")
        logger.info(f"Feature Set: {feature_set_key}")
        logger.info(f"Features: {feature_names}")
        logger.info(f"{'='*80}")
        
        X, y, df_clean = prepare_dataset(df, feature_names, target_col)
        
        if len(X) < 100:
            logger.warning(f"Poucas amostras ({len(X)}) para treino robusto.")
        
        for model_name in CLASSIFICATION_MODELS.keys():
            run_name = f"{feature_set_key}_{model_name}_{target_col}"
            
            result = train_and_evaluate(
                session=session,
                X=X, y=y,
                model_name=model_name,
                feature_set_name=feature_set_key,
                target_col=target_col,
                run_name=run_name
            )
            
            results_summary.append({
                "feature_set": feature_set_key,
                "model": model_name,
                "accuracy": result["metrics"]["accuracy"],
                "f1": result["metrics"]["f1"],
                "roc_auc": result["metrics"]["roc_auc"]
            })
    
    # Relatório comparativo
    logger.info("\n" + "="*80)
    logger.info("📊 RESULTADOS COMPARATIVOS")
    logger.info("="*80)
    logger.info(f"{'Feature Set':<20} | {'Modelo':<25} | {'Accuracy':>8} | {'F1':>8} | {'ROC-AUC':>8}")
    logger.info("-"*80)
    
    for r in sorted(results_summary, key=lambda x: x['accuracy'], reverse=True):
        logger.info(
            f"{r['feature_set']:<20} | {r['model']:<25} | "
            f"{r['accuracy']:>8.4f} | {r['f1']:>8.4f} | {r['roc_auc']:>8.4f}"
        )
    
    # Análise
    baseline = [r for r in results_summary if r['feature_set'] == 'A_market_only']
    news_only = [r for r in results_summary if r['feature_set'] == 'B_news_only']
    combined = [r for r in results_summary if r['feature_set'] == 'C_combined']
    
    if baseline and combined:
        best_baseline = max(baseline, key=lambda x: x['accuracy'])
        best_combined = max(combined, key=lambda x: x['accuracy'])
        
        improvement = best_combined['accuracy'] - best_baseline['accuracy']
        
        logger.info(f"\n📈 ANÁLISE:")
        logger.info(f"  Melhor baseline (A):  {best_baseline['model']} com accuracy {best_baseline['accuracy']:.4f}")
        logger.info(f"  Melhor combinado (C): {best_combined['model']} com accuracy {best_combined['accuracy']:.4f}")
        logger.info(f"  Melhoria: {improvement:+.4f} ({100*improvement/best_baseline['accuracy']:+.2f}%)")
        
        if improvement > 0:
            logger.info(f"  ✅ Notícias agregam valor preditivo sobre o baseline de mercado.")
        else:
            logger.info(f"  ⚠️  Notícias não agregaram valor preditivo significativo.")
    
    if news_only:
        best_news = max(news_only, key=lambda x: x['accuracy'])
        logger.info(f"\n  Modelo apenas notícias (B): {best_news['model']} com accuracy {best_news['accuracy']:.4f}")
        logger.info(f"  (Referência: baseline de sempre subir = ~50-60% em mercados em alta)")
    
    logger.info("\n" + "="*80)