# app/sentiment/sentiment_runner.py
from transformers import pipeline
import torch
from app.config.nlp_config import CANDIDATE_MODELS, LABEL_TO_SENTIMENT, DEFAULT_SENTIMENT_MODEL
from app.utils.logger import logger

class SentimentRunner:
    def __init__(self, model_name: str = None):
        if model_name is None:
            model_name = DEFAULT_SENTIMENT_MODEL

        model_config = next(
            (m for m in CANDIDATE_MODELS if m['name'] == model_name),
            None
        )

        if model_config is None:
            raise ValueError(
                f"Modelo '{model_name}' não encontrado em CANDIDATE_MODELS. "
                f"Opções: {[m['name'] for m in CANDIDATE_MODELS]}"
            )

        device = 0 if torch.cuda.is_available() else -1
        logger.info(
            f"Carregando modelo de sentimento: {model_config['path']} "
            f"({'GPU' if device == 0 else 'CPU'})..."
        )

        self.pipeline = pipeline(
            "text-classification",
            model=model_config['path'],
            top_k=None,
            device=device,
            truncation=True,
            max_length=512
        )
        self.model_name = model_config['name']
        self.model_path = model_config['path']
        self.num_classes = model_config['num_classes']
        logger.info(f"Modelo carregado com sucesso: {self.model_name}")

    def _map_label(self, raw_label: str) -> dict:
        """Converte label do modelo para nosso padrão."""
        mapped = LABEL_TO_SENTIMENT.get(raw_label)
        if mapped is None:
            # Tenta case-insensitive
            mapped = LABEL_TO_SENTIMENT.get(raw_label.lower())
        if mapped is None:
            # Tenta capitalizar
            mapped = LABEL_TO_SENTIMENT.get(raw_label.capitalize())
        if mapped is None:
            logger.warning(f"Label desconhecido: '{raw_label}', usando NEUTRO como fallback.")
            return {"label": "NEUTRO", "value": 0.0}
        return mapped

    def analyze(self, text: str) -> dict | None:
        """
        Analisa o sentimento de um texto.
        Retorna dict com label, probabilidades, score contínuo e confiança.
        """
        if not text or len(text.strip()) < 10:
            return None

        try:
            output = self.pipeline(text[:512])[0]

            # output é lista de dicts: [{'label': 'positive', 'score': 0.97}, ...]
            # Mapeia todos os labels e scores
            mapped_results = []
            for item in output:
                mapped = self._map_label(item['label'])
                mapped_results.append({
                    "raw_label": item['label'],
                    "std_label": mapped['label'],
                    "std_value": mapped['value'],
                    "score": item['score']
                })

            # Agrega probabilidades por classe padrão
            prob_positivo = sum(r['score'] for r in mapped_results if r['std_label'] == 'POSITIVO')
            prob_neutro = sum(r['score'] for r in mapped_results if r['std_label'] == 'NEUTRO')
            prob_negativo = sum(r['score'] for r in mapped_results if r['std_label'] == 'NEGATIVO')

            # Normaliza para garantir soma = 1.0
            total = prob_positivo + prob_neutro + prob_negativo
            if total > 0:
                prob_positivo /= total
                prob_neutro /= total
                prob_negativo /= total

            # Label vencedor
            probs = {"POSITIVO": prob_positivo, "NEUTRO": prob_neutro, "NEGATIVO": prob_negativo}
            best_label = max(probs, key=probs.get)
            confidence = probs[best_label]

            # Score contínuo: usa a média ponderada dos valores numéricos
            sentiment_score = sum(r['std_value'] * r['score'] for r in mapped_results)
            sentiment_score = max(-1.0, min(1.0, sentiment_score))

            return {
                "label": best_label,
                "prob_positive": round(prob_positivo, 6),
                "prob_neutral": round(prob_neutro, 6),
                "prob_negative": round(prob_negativo, 6),
                "sentiment_score": round(sentiment_score, 6),
                "confidence_score": round(confidence, 6),
                "model_name": self.model_name
            }

        except Exception as e:
            logger.error(f"Erro na análise de sentimento: {e}")
            return None