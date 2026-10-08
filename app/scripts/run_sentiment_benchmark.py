# app/scripts/run_sentiment_benchmark.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import json
import time
import torch
from transformers import pipeline
from sklearn.metrics import classification_report, accuracy_score
from app.config.nlp_config import CANDIDATE_MODELS, LABEL_TO_SENTIMENT
from app.utils.logger import logger

def load_dataset() -> list[dict]:
    data_path = Path("data/labeled/evaluation_dataset.json")
    if not data_path.exists():
        logger.error("Dataset não encontrado em data/labeled/evaluation_dataset.json")
        return []
    with open(data_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def map_label_to_standard(raw_label: str) -> str:
    """Converte label do modelo para POSITIVO/NEUTRO/NEGATIVO."""
    mapped = LABEL_TO_SENTIMENT.get(raw_label)
    if mapped is None:
        mapped = LABEL_TO_SENTIMENT.get(raw_label.lower())
    if mapped is None:
        mapped = LABEL_TO_SENTIMENT.get(raw_label.capitalize())
    if mapped is None:
        return "NEUTRO"
    return mapped['label']

def run_benchmark():
    dataset = load_dataset()
    if not dataset:
        logger.error("Nenhum dado para benchmark.")
        return

    logger.info(f"Dataset de avaliação: {len(dataset)} amostras")
    logger.info(f"Distribuição: { {lbl: sum(1 for d in dataset if d['label']==lbl) for lbl in ['POSITIVO','NEGATIVO','NEUTRO']} }")

    device = 0 if torch.cuda.is_available() else -1
    logger.info(f"Dispositivo: {'GPU' if device == 0 else 'CPU'}")

    results_summary = []

    for model_config in CANDIDATE_MODELS:
        logger.info(f"\n{'='*60}")
        logger.info(f"Modelo: {model_config['name']}")
        logger.info(f"Path:   {model_config['path']}")
        logger.info(f"{'='*60}")

        try:
            start_time = time.time()

            sentiment_pipeline = pipeline(
                "text-classification",
                model=model_config['path'],
                top_k=None,
                device=device,
                truncation=True,
                max_length=512
            )

            load_time = time.time() - start_time
            logger.info(f"Tempo de carregamento: {load_time:.1f}s")

            predictions = []
            true_labels = [item['label'] for item in dataset]

            for item in dataset:
                output = sentiment_pipeline(item['text'][:512])[0]

                # Pega o label com maior score e mapeia
                best = max(output, key=lambda x: x['score'])
                pred_label = map_label_to_standard(best['label'])
                predictions.append(pred_label)

                logger.info(
                    f"  Texto: {item['text'][:60]}... "
                    f"| Esperado: {item['label']:<9} "
                    f"| Previsto: {pred_label:<9} "
                    f"| Label bruto: {best['label']}"
                )

            acc = accuracy_score(true_labels, predictions)
            logger.info(f"\nAcurácia: {acc:.2%}")
            logger.info("\n" + classification_report(
                true_labels, predictions, zero_division=0, digits=3
            ))

            results_summary.append({
                "model": model_config['name'],
                "path": model_config['path'],
                "accuracy": acc,
                "load_time": load_time
            })

        except Exception as e:
            logger.error(f"ERRO ao testar modelo {model_config['name']}: {e}")
            results_summary.append({
                "model": model_config['name'],
                "path": model_config['path'],
                "accuracy": 0.0,
                "load_time": 0,
                "error": str(e)
            })

    # Resumo Final
    logger.info(f"\n{'='*60}")
    logger.info("RESUMO FINAL DO BENCHMARK")
    logger.info(f"{'='*60}")

    for res in results_summary:
        status = f"Acurácia: {res['accuracy']:.2%} | Tempo: {res['load_time']:.1f}s"
        if 'error' in res:
            status = f"ERRO: {res['error'][:80]}"
        logger.info(f"  {res['model']:<35} | {status}")

    valid_results = [r for r in results_summary if 'error' not in r]
    if valid_results:
        best = max(valid_results, key=lambda x: x['accuracy'])
        logger.info(f"\n🏆 MELHOR MODELO: {best['model']} ({best['accuracy']:.2%})")
        logger.info(f"   Atualize DEFAULT_SENTIMENT_MODEL em nlp_config.py se necessário.")

if __name__ == "__main__":
    run_benchmark()