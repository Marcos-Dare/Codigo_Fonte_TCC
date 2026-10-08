# app/config/nlp_config.py

CANDIDATE_MODELS = [
    {
        "name": "distilbert_multilingual_sentiment",
        "path": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
        "language": "multilingual",
        "type": "sentiment_analysis",
        "num_classes": 3,
        "description": "DistilBERT multilíngue destilado, labels: positive/neutral/negative. ~260MB."
    },
    {
        "name": "tabularisai_multilingual_sentiment",
        "path": "tabularisai/multilingual-sentiment-analysis",
        "language": "multilingual",
        "type": "sentiment_analysis",
        "num_classes": 5,
        "description": "DistilBERT multilíngue com 5 classes (Very Negative a Very Positive). Suporta PT explicitamente. ~260MB."
    },
    {
        "name": "lipaomai_bert_portuguese",
        "path": "lipaoMai/BERT-sentiment-analysis-portuguese",
        "language": "pt",
        "type": "sentiment_analysis",
        "num_classes": 2,
        "description": "BERT fine-tuned específico para português brasileiro. Muito leve (~67MB)."
    }
]

# Modelo padrão usado no pipeline de coleta (será definido após o benchmark)
DEFAULT_SENTIMENT_MODEL = "distilbert_multilingual_sentiment"

# ============================================================
# MAPEAMENTO DE LABELS
# ============================================================
# Cada modelo retorna labels diferentes.
# Este mapeamento converte qualquer label para o nosso padrão:
#   POSITIVO / NEUTRO / NEGATIVO
# E também fornece um valor numérico para score contínuo.

LABEL_TO_SENTIMENT = {
    # lxyuan / cardiffnlp
    "positive":   {"label": "POSITIVO", "value": +1.0},
    "neutral":    {"label": "NEUTRO",   "value":  0.0},
    "negative":   {"label": "NEGATIVO", "value": -1.0},

    # tabularisai (5 classes)
    "Very Positive": {"label": "POSITIVO", "value": +1.0},
    "Positive":      {"label": "POSITIVO", "value": +0.5},
    "Neutral":       {"label": "NEUTRO",   "value":  0.0},
    "Negative":      {"label": "NEGATIVO", "value": -0.5},
    "Very Negative": {"label": "NEGATIVO", "value": -1.0},

    # lipaoMai / modelos binários
    "POS":    {"label": "POSITIVO", "value": +1.0},
    "NEG":    {"label": "NEGATIVO", "value": -1.0},
    "pos":    {"label": "POSITIVO", "value": +1.0},
    "neg":    {"label": "NEGATIVO", "value": -1.0},

    # Genéricos com índices
    "LABEL_0": {"label": "NEGATIVO", "value": -1.0},
    "LABEL_1": {"label": "NEUTRO",   "value":  0.0},
    "LABEL_2": {"label": "POSITIVO", "value": +1.0},
    "LABEL_3": {"label": "POSITIVO", "value": +0.5},
    "LABEL_4": {"label": "POSITIVO", "value": +1.0},

    # nlptown (estrelas)
    "1 star":  {"label": "NEGATIVO", "value": -1.0},
    "2 stars": {"label": "NEGATIVO", "value": -0.5},
    "3 stars": {"label": "NEUTRO",   "value":  0.0},
    "4 stars": {"label": "POSITIVO", "value": +0.5},
    "5 stars": {"label": "POSITIVO", "value": +1.0},
}