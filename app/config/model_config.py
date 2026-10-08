# app/config/model_config.py

# Alvos de previsão
TARGET_HORIZONS = [1, 3, 5]  # dias

# Modelos candidatos para classificação (direção)
CLASSIFICATION_MODELS = {
    "logistic_regression": {
        "class": "LogisticRegression",
        "params": {"max_iter": 1000, "random_state": 42}
    },
    "random_forest": {
        "class": "RandomForestClassifier",
        "params": {"n_estimators": 100, "random_state": 42}
    },
    "xgboost": {
        "class": "XGBClassifier",
        "params": {"n_estimators": 100, "max_depth": 5, "random_state": 42}
    }
}

# Features para cada modelo
FEATURE_SETS = {
    "A_market_only": [
        "close", "volume", "return_1d", "return_3d", "return_5d",
        "volatility_21d", "volume_zscore"
    ],
    "B_news_only": [
        "news_count", "mean_sentiment", "weighted_sentiment",
        "mean_impact", "positive_ratio", "negative_ratio",
        "sentiment_std", "mean_relevance", "mean_confidence"
    ],
    "C_combined": [
        # Mercado
        "close", "volume", "return_1d", "return_3d", "return_5d",
        "volatility_21d", "volume_zscore",
        # Notícias
        "news_count", "mean_sentiment", "weighted_sentiment",
        "mean_impact", "positive_ratio", "negative_ratio",
        "sentiment_std", "mean_relevance", "mean_confidence"
    ]
}