# artigo2/robustez.py
"""
Análise de robustez por regime (Artigo 2):
compara o erro dos modelos em janelas TURBULENTAS (± dias úteis ao redor de
eventos políticos/globais intensos) versus janelas CALMAS.
Hipótese: a melhoria de M1 (com exógenas) concentra-se nas janelas turbulentas.
"""
import numpy as np
import pandas as pd

from artigo2.eventos import mascara_regime
from artigo2.metricas import calcular_rmse, calcular_wmape


def erros_por_regime(resultado: dict) -> pd.DataFrame:
    datas = pd.DatetimeIndex(resultado["datas_teste"])
    turb = mascara_regime(datas)
    reais = np.asarray(resultado["real_teste"], dtype=float)
    prev = np.asarray(resultado["prev_teste"], dtype=float)

    linhas = []
    for nome, masc in (("calmo", ~turb), ("turbulento", turb)):
        if masc.sum() == 0:
            continue
        linhas.append({
            "modo": resultado["modo"],
            "look_back": resultado.get("look_back", np.nan),
            "regime": nome,
            "n_dias": int(masc.sum()),
            "rmse": calcular_rmse(reais[masc], prev[masc]),
            "wmape": calcular_wmape(reais[masc], prev[masc]),
        })
    return pd.DataFrame(linhas)


def comparar_regimes(resultados: list) -> pd.DataFrame:
    return pd.concat([erros_por_regime(r) for r in resultados], ignore_index=True)