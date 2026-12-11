# artigo2/metricas.py
"""
Métricas e testes estatísticos do Artigo 2 (espelhando o Artigo 1).
- RMSE e WMAPE idênticos aos de 2024
- Teste t pareado sobre WMAPE entre ativos (n=5)
- Teste de Diebold-Mariano sobre os erros diários do teste
Nível de significância: 5%.
"""
import numpy as np
from scipy import stats


def calcular_rmse(reais, previstos):
    reais = np.asarray(reais, dtype=float)
    previstos = np.asarray(previstos, dtype=float)
    return float(np.sqrt(np.mean((reais - previstos) ** 2)))


def calcular_wmape(valores_reais, valores_previstos, pesos=None):
    """Réplica verbatim da função do código do Artigo 1 (2024)."""
    valores_reais = np.asarray(valores_reais, dtype=float)
    valores_previstos = np.asarray(valores_previstos, dtype=float)
    if pesos is None:
        pesos = np.ones_like(valores_reais)
    erro_absoluto_ponderado = pesos * np.abs(valores_reais - valores_previstos)
    soma_erros_absolutos_ponderados = np.sum(erro_absoluto_ponderado)
    soma_valores_reais_ponderados = np.sum(pesos * np.abs(valores_reais))
    return float(soma_erros_absolutos_ponderados / soma_valores_reais_ponderados)


def teste_t_pareado(wmape_a, wmape_b, alpha=0.05):
    """
    Teste t pareado sobre os WMAPEs dos 5 ativos (mesmo procedimento do Art. 1).
    H0: não há diferença de acurácia média entre os modelos.
    """
    a = np.asarray(wmape_a, dtype=float)
    b = np.asarray(wmape_b, dtype=float)
    t_stat, p_valor = stats.ttest_rel(a, b)
    return {"t": float(t_stat), "p": float(p_valor),
            "significativo": bool(p_valor < alpha), "alpha": alpha}


def teste_diebold_mariano(erros_a, erros_b, h=1, alpha=0.05):
    """
    Diebold-Mariano (loss MSE), horizonte h, com ajuste de autocorrelação até h-1.
    H0: igualdade de acurácia preditiva (E[d_t] = 0).
    """
    e1 = np.asarray(erros_a, dtype=float)
    e2 = np.asarray(erros_b, dtype=float)
    d = e1 ** 2 - e2 ** 2
    n = len(d)
    media_d = np.mean(d)
    L = int(np.floor(4 * (n / 100) ** (2 / 9)))   # largura de banda NW
    soma = np.var(d, ddof=1)
    for k in range(1, L + 1):
        gamma_k = np.mean((d[k:] - media_d) * (d[:-k] - media_d))
        soma += 2 * (1 - k / (L + 1)) * gamma_k
    var_media = soma / n
    if var_media <= 0:
        return {"dm": 0.0, "p": 1.0, "significativo": False, "alpha": alpha}
    dm = media_d / np.sqrt(var_media)
    p_valor = 2 * (1 - stats.norm.cdf(abs(dm)))
    return {"dm": float(dm), "p": float(p_valor),
            "significativo": bool(p_valor < alpha), "alpha": alpha}