# artigo2/eventos.py
"""
Catálogo curado de eventos exógenos (mudanças políticas e marcos globais)
para set/2021–ago/2024 + construção das matrizes exógenas diárias.

Travas anti-overfitting / anti-vazamento:
- Categorias e intensidades (1–3) fixadas A PRIORI por curadoria (não ajustadas).
- Cada evento entra SOMENTE a partir da sua data de ocorrência (sem lookahead).
- Efeito decai exponencialmente com tau FIXO (config.TAU_DECIMENTO_EVENTO).
- Agregação em apenas 2 canais (máx. do canal), evitando dezenas de dummies.
"""
import numpy as np
import pandas as pd
from artigo2 import config

# (data, categoria, intensidade 1-3, descrição)
EVENTOS = [
    ("2021-09-01", "CRISE_ENERGETICA",    2, "Brasil enfrenta crise hídrica e energética severa, com risco de racionamento, custos extras de termelétricas e pressão inflacionária, elevando a aversão ao risco."),
    ("2021-09-20", "GLOBAL_FINANCEIRO",   2, "Temor de calote da gigante imobiliária chinesa Evergrande contamina mercados globais, dispara a aversão ao risco e derruba bolsas e commodities."),
    ("2021-10-21", "FISCAL",              2, "Ruptura do teto de gastos com a PEC dos Precatórios gera preocupação fiscal, alta do dólar e dos juros futuros e queda da confiança de investidores."),
    ("2022-02-24", "GEOPOLITICO",         3, "Rússia invade a Ucrânia, deflagrando guerra na Europa, sanções internacionais, choque de commodities e forte aversão global ao risco."),
    ("2022-03-08", "COMMODITIES",         3, "Sanções contra a Rússia levam o petróleo a máximas históricas, ampliando o temor inflacionário global e a pressão de custos sobre empresas."),
    ("2022-05-04", "GLOBAL_FINANCEIRO",   2, "Fed anuncia alta agressiva de juros para conter a inflação, pressionando mercados emergentes, retirando fluxo de capital e derrubando bolsas."),
    ("2022-07-01", "FISCAL",              2, "PEC dos Combustíveis e corte de tributos ampliam gastos públicos às vésperas da eleição, gerando preocupação fiscal e volatilidade no mercado."),
    ("2022-10-02", "ELEITORAL",           3, "Primeiro turno das eleições presidenciais brasileiras gera alta incerteza política e volatilidade nos mercados durante a apuração."),
    ("2022-10-30", "ELEITORAL",           3, "Segundo turno das eleições presidenciais define novo governo sob forte polarização, mantendo elevada a incerteza sobre a política fiscal."),
    ("2022-12-20", "FISCAL",              2, "PEC da Transição amplia despesas públicas fora do teto, elevando preocupações fiscais, o dólar e os juros futuros."),
    ("2023-01-08", "CRISE_INSTITUCIONAL", 2, "Atos golpistas de 8 de janeiro depredam sedes dos Três Poderes em Brasília, gerando crise institucional e temor de instabilidade política."),
    ("2023-03-10", "GLOBAL_FINANCEIRO",   2, "Quebra do Silicon Valley Bank nos EUA desencadeia crise bancária regional e temor de contágio ao sistema financeiro global."),
    ("2023-05-15", "FISCAL",              2, "Governo apresenta novo arcabouço fiscal, reduzindo a incerteza sobre as contas públicas e aliviando prêmios de risco."),
    ("2023-08-02", "MONETARIO",           2, "Copom inicia ciclo de corte de juros, aliviando custos financeiros e favorecendo ações e atividade econômica."),
    ("2023-10-07", "GEOPOLITICO",         2, "Guerra entre Israel e Hamas eleva a tensão no Oriente Médio, os preços de petróleo e a aversão global ao risco."),
    ("2024-01-12", "GEOPOLITICO",         2, "Ataques no Mar Vermelho encarecem frete e comércio global, renovando pressões inflacionárias e preocupações de cadeias de suprimento."),
    ("2024-06-20", "FISCAL",              2, "Frustração de receitas e dúvidas sobre o cumprimento da meta fiscal elevam o risco-país, o dólar e a aversão a ativos brasileiros."),
]
# Nota: reuniões ordinárias do Copom podem ser incorporadas depois como
# eventos de intensidade 1 a partir do calendário público do BCB.


def _decaimento(dias_corridos: np.ndarray) -> np.ndarray:
    """Efeito = exp(-dias/tau) para dias >= 0; zero antes do evento."""
    return np.where(
        dias_corridos >= 0,
        np.exp(-dias_corridos / config.TAU_DECIMENTO_EVENTO),
        0.0,
    )


def matriz_eventos(dias) -> pd.DataFrame:
    """
    Gera os 2 canais exógenos diários, em [0, 1]:
      exo_domestico = max(intensidade/3 * decaimento) entre eventos do canal doméstico
      exo_global    = max(intensidade/3 * decaimento) entre eventos do canal global
    Usa máximo (evento dominante) em vez de soma, para não inflar valores.
    """
    idx = pd.DatetimeIndex(dias)
    domestico = np.zeros(len(idx))
    global_ = np.zeros(len(idx))

    for data_str, categoria, intensidade, _ in EVENTOS:
        data_evento = pd.Timestamp(data_str)
        dias_corridos = np.asarray((idx - data_evento).days, dtype=float)
        peso = (intensidade / 3.0) * _decaimento(dias_corridos)
        if categoria in config.CANAL_DOMESTICO:
            domestico = np.maximum(domestico, peso)
        elif categoria in config.CANAL_GLOBAL:
            global_ = np.maximum(global_, peso)

    return pd.DataFrame(
        {"exo_domestico": domestico, "exo_global": global_}, index=idx
    )


def janelas_turbulentas():
    """Lista de (início, fim) em dias úteis ao redor de eventos intensos."""
    janelas = []
    for data_str, _cat, intensidade, _desc in EVENTOS:
        if intensidade >= config.INTENSIDADE_MIN_ROBUSTEZ:
            centro = pd.Timestamp(data_str)
            ini = centro - pd.offsets.BDay(config.JANELA_TURBULENTA_DIAS)
            fim = centro + pd.offsets.BDay(config.JANELA_TURBULENTA_DIAS)
            janelas.append((ini, fim))
    return sorted(janelas, key=lambda w: w[0])


def mascara_regime(dias) -> np.ndarray:
    """True = dia em janela turbulenta; False = dia calmo (p/ análise de robustez)."""
    idx = pd.DatetimeIndex(dias)
    mascara = np.zeros(len(idx), dtype=bool)
    for ini, fim in janelas_turbulentas():
        # Comparação DatetimeIndex vs Timestamp já retorna ndarray booleano;
        # np.asarray garante compatibilidade sem depender de .to_numpy()
        mascara |= np.asarray((idx >= ini) & (idx <= fim), dtype=bool)
    return mascara


def resumo_eventos():
    """Impressão rápida para conferência da curadoria."""
    df = pd.DataFrame(EVENTOS, columns=["data", "categoria", "intensidade", "descricao"])
    return df


def _decaimento_v2(dias_corridos: np.ndarray) -> np.ndarray:
    return np.where(dias_corridos >= 0,
                    np.exp(-dias_corridos / config.TAU_DECIMENTO_EVENTO_V2), 0.0)


def _peso_evento_v2(idx, data_evento, intensidade, categoria):
    dias = np.asarray((idx - data_evento).days, dtype=float)
    if categoria in config.CATEGORIAS_AGENDADAS:
        # Agenda pública conhecida antes -> efeito começa ANTICIPACAO dias antes
        dias = dias + config.ANTICIPACAO_DIAS_AGENDADOS
    return (intensidade / 3.0) * _decaimento_v2(dias)


def matriz_eventos_v2(dias, polaridades: dict) -> pd.DataFrame:
    """
    3 canais exógenos diários:
      exo_dom_sent  : sentimento agregado dos eventos domésticos (com sinal)
      exo_glob_sent : sentimento agregado dos eventos globais (com sinal)
      exo_incerteza : magnitude do evento dominante (incerteza, sem sinal)
    """
    idx = pd.DatetimeIndex(dias)
    dom_sent = np.zeros(len(idx))
    glob_sent = np.zeros(len(idx))
    incerteza = np.zeros(len(idx))

    for data_str, categoria, intensidade, _desc in EVENTOS:
        pol = polaridades.get(f"{data_str}|{categoria}", {}).get("polaridade", 0.0)
        mag = _peso_evento_v2(idx, pd.Timestamp(data_str), intensidade, categoria)
        signed = mag * pol
        if categoria in config.CANAL_DOMESTICO:
            dom_sent += signed
        elif categoria in config.CANAL_GLOBAL:
            glob_sent += signed
        incerteza = np.maximum(incerteza, mag)

    return pd.DataFrame({
        "exo_dom_sent": np.clip(dom_sent, -1, 1),
        "exo_glob_sent": np.clip(glob_sent, -1, 1),
        "exo_incerteza": incerteza,
    }, index=idx)