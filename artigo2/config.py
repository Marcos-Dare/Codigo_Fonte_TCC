# artigo2/config.py
"""
Configuração central do experimento do Artigo 2.

Princípio anti-overfitting #1: TODOS os hiperparâmetros e decisões
(janela, split, unidades, épocas, features exógenas) são fixados A PRIORI,
replicando o Artigo 1. Nenhum ajuste é feito olhando o conjunto de teste.
"""
from pathlib import Path

# --- Universo (idêntico ao Artigo 1, para comparabilidade) ---
ATIVOS = ["VALE3", "BBSE3", "ITUB4", "BBDC4", "PETR4"]

# --- Janela temporal declarada no Artigo 1 ---
DATA_INICIO = "2021-09-01"
DATA_FIM = "2024-08-31"      # yfinance usa end exclusivo; 31/08 inclui 30/08

# --- Janelas de entrada (look_back) do Artigo 1 ---
LOOK_BACKS = [1, 3]

# --- Split temporal cronológico (67/33, igual ao Artigo 1) ---
FRACAO_TREINO = 0.67

# --- Hiperparâmetros LSTM (FIXOS, sem tuning em teste) ---
SEMENTE = 7
LSTM_UNIDADES = 10
EPOCAS = 100
BATCH_SIZE = 1
TAXA_APRENDIZADO = 0.001
PACIENCIA_EARLY_STOPPING = 10    # descrito no Artigo 1; agora implementado de fato

# --- Variáveis exógenas: K=3 por ativo (pequeno de propósito) ---
# 2 canais de eventos (doméstico, global) + 1 volatilidade realizada.
# Princípio anti-overfitting #2: poucas features, definidas por curadoria,
# sem seleção/ajuste sobre os dados.
VOL_JANELA = 21                  # dias da volatilidade realizada
TAU_DECIMENTO_EVENTO = 5.0       # meia-vida (dias corridos) do efeito de um evento
JANELA_TURBULENTA_DIAS = 5       # ± dias úteis p/ análise de robustez por regime
INTENSIDADE_MIN_ROBUSTEZ = 2     # só eventos com intensidade >= 2 marcam turbulência

# --- Canais de agregação de eventos (2 canais, não 1 dummy por evento) ---
CANAL_DOMESTICO = {"ELEITORAL", "FISCAL", "CRISE_INSTITUCIONAL", "MONETARIO"}
CANAL_GLOBAL = {"GEOPOLITICO", "GLOBAL_FINANCEIRO", "COMMODITIES", "CRISE_ENERGETICA"}

# --- Cache local (evita re-baixar yfinance a cada execução) ---
DIR_CACHE = Path("data/artigo2")
DIR_CACHE.mkdir(parents=True, exist_ok=True)

# --- Refinamento v2 (M1v2) ---
TAU_DECIMENTO_EVENTO_V2 = 20.0          # efeito mais persistente
ANTICIPACAO_DIAS_AGENDADOS = 5          # janela pré-evento (agenda pública, sem lookahead)
CATEGORIAS_AGENDADAS = {"ELEITORAL", "MONETARIO"}
DROPOUT_V2 = 0.2                        # regularização contra sobreajuste às exógenas
COLUNAS_M1V2 = ["close", "exo_dom_sent", "exo_glob_sent", "exo_incerteza"]
MODOS_LSTM = ["M0", "M0p", "M1", "M1v2"]