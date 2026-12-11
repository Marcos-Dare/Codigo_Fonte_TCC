# artigo2/dados.py
"""
Aquisição e preparação de dados do Artigo 2.

Travas anti-vazamento / anti-overfitting:
- Escaladores Min-Max ajustados SOMENTE no conjunto de TREINO.
- Volatilidade realizada em t usa apenas retornos até o fechamento de t.
- Exógenas de eventos nunca antecedem a data do evento.
- Cache local de preços para reprodutibilidade e velocidade.
"""
import pandas as pd
import yfinance as yf
from artigo2 import config
from artigo2.eventos import matriz_eventos

COLUNAS_MATRIZ = ["close", "exo_domestico", "exo_global", "vol21"]


def baixar_precos(ticker: str, usar_cache: bool = True) -> pd.Series:
    """Preço de fechamento AJUSTADO (auto_adjust=True) via yfinance, com cache."""
    arquivo = config.DIR_CACHE / f"precos_{ticker}.csv"
    if usar_cache and arquivo.exists():
        serie = pd.read_csv(arquivo, index_col=0, parse_dates=True)["close"]
        serie.name = "close"
        return serie

    df = yf.download(
        f"{ticker}.SA",
        start=config.DATA_INICIO,
        end=config.DATA_FIM,
        auto_adjust=True,      # 'Close' já ajustado p/ dividendos/splits
        progress=False,
    )
    if df.empty:
        raise ValueError(f"Sem dados de {ticker}.SA no período.")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    serie = df["Close"].dropna().astype(float)
    serie.name = "close"
    serie.index = pd.to_datetime(serie.index).tz_localize(None)
    serie.to_csv(arquivo, header=True)
    return serie


def montar_matriz(ticker: str) -> pd.DataFrame:
    """
    Matriz diária do ativo: [close, exo_domestico, exo_global, vol21].
    Ordem das colunas = ordem das features de entrada da LSTM (item 2).
    """
    close = baixar_precos(ticker)
    df = pd.DataFrame({"close": close})

    # Volatilidade realizada: std dos retornos diários em janela de 21 dias.
    # Em t, usa retornos até t (fechamento de t é conhecido em t) -> sem lookahead.
    retornos = df["close"].pct_change()
    df["vol21"] = retornos.rolling(config.VOL_JANELA).std()

    # Exógenas de eventos alinhadas pelo índice de dias da série.
    df = df.join(matriz_eventos(df.index))

    # Remove warm-up inicial sem volatilidade (NaN).
    df = df.dropna(subset=["vol21"])

    return df[COLUNAS_MATRIZ]


def split_cronologico(matriz: pd.DataFrame):
    """Split temporal 67/33, estritamente cronológico (igual ao Artigo 1)."""
    corte = int(len(matriz) * config.FRACAO_TREINO)
    return matriz.iloc[:corte].copy(), matriz.iloc[corte:].copy()


def ajustar_escalador(treino: pd.DataFrame):
    """
    Min-Max [0,1] ajustado SOMENTE no treino.
    Retorna (minimos, amplitude) por coluna.
    """
    minimos = treino.min()
    amplitude = (treino.max() - minimos).replace(0, 1.0)
    return minimos, amplitude


def aplicar_escalador(df: pd.DataFrame, minimos, amplitude) -> pd.DataFrame:
    return (df - minimos) / amplitude


def inverter_preco(valores_normalizados, minimos, amplitude):
    """Volta previsões normalizadas para a escala de preço do ativo."""
    return valores_normalizados * amplitude["close"] + minimos["close"]


def carregar_todos_ativos() -> dict:
    """Dict ticker -> matriz pronta (usa cache de preços)."""
    return {t: montar_matriz(t) for t in config.ATIVOS}


def resumo(matrizes: dict) -> pd.DataFrame:
    """Conferência rápida: tamanho, período e dias em regime turbulento."""
    from artigo2.eventos import mascara_regime
    linhas = []
    for ticker, m in matrizes.items():
        turb = mascara_regime(m.index).sum()
        linhas.append({
            "ticker": ticker,
            "obs": len(m),
            "inicio": m.index.min().date(),
            "fim": m.index.max().date(),
            "dias_turbulentos": int(turb),
        })
    return pd.DataFrame(linhas)

def montar_matriz_v2(ticker: str) -> pd.DataFrame:
    """Matriz do M1v2: close + 3 exógenas com sentimento (sem vol21)."""
    from artigo2.sentimento_eventos import polaridade_eventos
    from artigo2.eventos import matriz_eventos_v2

    close = baixar_precos(ticker)
    df = pd.DataFrame({"close": close})
    df = df.join(matriz_eventos_v2(df.index, polaridade_eventos()))
    return df[config.COLUNAS_M1V2]

def baixar_precos_periodo(ticker: str, data_inicio: str, data_fim: str) -> pd.Series:
    """Versão parametrizada de baixar_precos para janelas arbitrárias."""
    import yfinance as yf
    df = yf.download(
        f"{ticker}.SA",
        start=data_inicio, end=data_fim,
        auto_adjust=True, progress=False,
    )
    if df.empty:
        return pd.Series(dtype=float, name="close")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    serie = df["Close"].dropna().astype(float)
    serie.name = "close"
    serie.index = pd.to_datetime(serie.index).tz_localize(None)
    return serie


def montar_matriz_m3(ticker: str, data_inicio: str, data_fim: str) -> pd.DataFrame:
    """
    Matriz M3: close + sentimento diário de notícias (1 exógena contínua).
    Alinhamento por data; dias sem notícia = sentimento 0.
    """
    from artigo2.sentimento_noticias import serie_sentimento_ativo

    close = baixar_precos_periodo(ticker, data_inicio, data_fim)
    if close.empty:
        return pd.DataFrame()

    df = pd.DataFrame({"close": close})
    sent = serie_sentimento_ativo(ticker, data_inicio, data_fim)
    if not sent.empty:
        df["exo_noticia"] = sent
    else:
        df["exo_noticia"] = 0.0
    df["exo_noticia"] = df["exo_noticia"].fillna(0.0)

    return df[["close", "exo_noticia"]]