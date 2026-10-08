# app/config/scoring_config.py

# ============================================================
# RECENCY (Decaimento Temporal)
# ============================================================
# Quanto maior o lambda, mais rápido o score decai com o tempo
RECENCY_LAMBDA = 0.01  # Ajuste fino: ~0.5 para 24h, ~0.1 para 7 dias
RECENCY_MAX_HOURS = 168  # 7 dias em horas

# ============================================================
# EVENT IMPORTANCE (Importância do Evento por Tópico)
# ============================================================
EVENT_IMPORTANCE_WEIGHTS = {
    "RESULTADO_FINANCEIRO": 1.0,    # Lucro/prejuízo trimestral
    "DIVIDENDOS": 0.9,              # Dividendos/JCP
    "MACROECONOMIA": 0.7,           # Selic, IPCA, PIB
    "M&A": 0.95,                    # Fusões e aquisições
    "GUIDANCE": 0.85,               # Projeções da empresa
    "ENDIVIDAMENTO": 0.8,           # Rating, dívida
    "REGULAÇÃO": 0.75,              # CVM, regulação
    "OUTROS": 0.3                   # Tópicos genéricos
}

# ============================================================
# RELEVANCE (Relevância da Notícia para o Ativo)
# ============================================================
RELEVANCE_WEIGHTS = {
    "title_mention": 0.4,           # Ativo mencionado no título
    "ticker_match": 0.3,            # Match por ticker (ex: PETR4)
    "alias_match": 0.2,             # Match por nome/alias
    "high_confidence": 0.1          # Match com alta confiança
}

# ============================================================
# IMPACT SCORE (Fórmula Final)
# ============================================================
# impact_score = sentiment_score * relevance * confidence * recency * event_importance * source_weight
# Todos os fatores estão em [0, 1] exceto sentiment_score que está em [-1, +1]