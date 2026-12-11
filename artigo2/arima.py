# artigo2/arima.py
"""
Benchmark ARIMA (M2) do Artigo 2.
- Ordem (p,d,q) escolhida por AIC SOMENTE no treino (grade pequena, sem olhar o teste)
- Previsões 1 passo à frente no teste com refit rolante (rolling origin),
  para comparação justa com as previsões 1 passo da LSTM.
"""
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA

from artigo2 import config
from artigo2.metricas import calcular_rmse, calcular_wmape

GRADE_ORDENS = [(p, 1, q) for p in range(0, 3) for q in range(0, 3)]


def selecionar_ordem(serie_treino: np.ndarray):
    melhor_aic, melhor_ordem = np.inf, (1, 1, 1)
    for ordem in GRADE_ORDENS:
        try:
            ajuste = ARIMA(serie_treino, order=ordem).fit()
            if ajuste.aic < melhor_aic:
                melhor_aic, melhor_ordem = ajuste.aic, ordem
        except Exception:
            continue
    return melhor_ordem


def prever_teste_1_passo(serie: np.ndarray, corte: int, ordem):
    """Para cada dia t do teste, prevê 1 passo usando dados até t-1."""
    import warnings
    from statsmodels.tools.sm_exceptions import ConvergenceWarning
    warnings.filterwarnings("ignore", category=ConvergenceWarning)

    reais_teste = serie[corte:]
    previsoes = []
    for i in range(1, len(reais_teste)):
        historico = serie[: corte + i]
        try:
            ajuste = ARIMA(historico, order=ordem).fit(disp=False)
            prev = float(ajuste.forecast(steps=1)[0])
        except Exception:
            # Fallback: persistência (último valor conhecido)
            prev = float(historico[-1])
        previsoes.append(prev)
    return np.array(previsoes), reais_teste[1:]


def treinar_e_avaliar_arima(matriz: pd.DataFrame) -> dict:
    serie = matriz["close"].to_numpy(dtype=float)
    corte = int(len(serie) * config.FRACAO_TREINO)
    ordem = selecionar_ordem(serie[:corte])
    previstos, reais = prever_teste_1_passo(serie, corte, ordem)
    return {
        "modo": "ARIMA",
        "ordem": ordem,
        "look_back": 1,
        "rmse_teste": calcular_rmse(reais, previstos),
        "wmape_teste": calcular_wmape(reais, previstos),
        "datas_teste": matriz.index[corte:][1:],
        "real_teste": reais,
        "prev_teste": previstos,
    }