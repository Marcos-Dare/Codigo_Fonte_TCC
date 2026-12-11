# app_previsao_streamlit.py
"""
Interface de previsão de preços do Artigo 2.
Uso: streamlit run app_previsao_streamlit.py
"""
import datetime as dt
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from artigo2 import config, dados, lstm, janelas

try:
    from keras.callbacks import EarlyStopping
except ImportError:
    from tensorflow.keras.callbacks import EarlyStopping

st.set_page_config(page_title="Previsão de Preços - Artigo 2", page_icon="🔮", layout="wide")

ATIVOS_UI = config.ATIVOS + ["BPAC11", "RENT3", "BBAS3", "WEGE3"]
MODOS_UI = {
    "M0p - somente preço": "M0p",
    "M1v2 - preço + eventos políticos/globais": "M1v2",
    "M3 - preço + sentimento de notícias": "M3",
}
MAX_PASSOS_FUTURO = 60  # limite de dias úteis de previsão recursiva


# ----------------------------- Dados -----------------------------
@st.cache_data(show_spinner="Baixando preços...")
def baixar_serie(ticker: str, inicio: dt.date, fim: dt.date) -> pd.Series:
    s = dados.baixar_precos_periodo(
        ticker, inicio.isoformat(), (fim + dt.timedelta(days=1)).isoformat()
    )
    return s


@st.cache_data(show_spinner="Montando matriz de features...")
def montar_matriz(ticker: str, inicio: dt.date, fim: dt.date, modo: str) -> pd.DataFrame:
    close = baixar_serie(ticker, inicio, fim)
    if close.empty:
        return pd.DataFrame()
    df = pd.DataFrame({"close": close})
    if modo == "M1v2":
        from artigo2.eventos import matriz_eventos_v2
        from artigo2.sentimento_eventos import polaridade_eventos
        exo = matriz_eventos_v2(df.index, polaridade_eventos())
        df = df.join(exo)
    elif modo == "M3":
        from artigo2.sentimento_noticias import serie_sentimento_ativo
        sent = serie_sentimento_ativo(ticker, inicio.isoformat(), fim.isoformat())
        df["exo_noticia"] = sent.reindex(df.index).fillna(0.0) if not sent.empty else 0.0
    return df.dropna()


# ----------------------------- Treino -----------------------------
@st.cache_resource(show_spinner="Treinando LSTM (pode levar 1-3 min)...")
def treinar_modelo(ticker, inicio, fim, modo, look_back, epochs):
    hoje = dt.date.today()
    matriz_completa = montar_matriz(ticker, inicio, hoje, modo)
    if matriz_completa.empty or len(matriz_completa) < 60:
        return None, None, None, None, None
    matriz_treino = matriz_completa[matriz_completa.index <= pd.Timestamp(fim)]
    if len(matriz_treino) < 60:
        return None, None, None, None, None

    val = matriz_treino.to_numpy(dtype="float32")
    minimos = val.min(axis=0)
    amp = val.max(axis=0) - minimos
    amp[amp == 0] = 1.0
    norm = (val - minimos) / amp

    X, y = janelas.criar_conjunto_dados_multivariado(norm, look_back)
    dropout = config.DROPOUT_V2 if modo == "M1v2" else 0.0
    modelo = lstm.construir_modelo(X.shape[1:], dropout=dropout)
    early = EarlyStopping(monitor="loss", patience=config.PACIENCIA_EARLY_STOPPING,
                          restore_best_weights=True)
    hist = modelo.fit(X, y, epochs=epochs, batch_size=config.BATCH_SIZE,
                      verbose=0, callbacks=[early])
    info = {
        "obs_treino": len(matriz_treino),
        "epocas_executadas": len(hist.history["loss"]),
        "rmse_treino_insample": float(np.sqrt(np.mean(
            (modelo.predict(X, verbose=0)[:, 0] - y) ** 2)) * amp[0]),
    }
    return modelo, minimos, amp, matriz_completa, info


# ----------------------------- Previsão -----------------------------
def _norm_df(df: pd.DataFrame, minimos, amp) -> np.ndarray:
    return (df.to_numpy(dtype="float32") - minimos) / amp


def prever_data_passada(modelo, matriz, minimos, amp, look_back, data: pd.Timestamp):
    idx = matriz.index.get_loc(data)
    janela = matriz.iloc[idx - look_back:idx]
    x = _norm_df(janela, minimos, amp).reshape(1, look_back, janela.shape[1])
    p = float(modelo.predict(x, verbose=0)[0, 0])
    return p * amp[0] + minimos[0], janela


def prever_futuro(modelo, matriz, minimos, amp, look_back, n_passos: int):
    norm = _norm_df(matriz, minimos, amp)
    janela = norm[-look_back:].copy()
    n_feats = janela.shape[1]
    preds = []
    for _ in range(n_passos):
        x = janela.reshape(1, look_back, n_feats)
        p = float(modelo.predict(x, verbose=0)[0, 0])
        nova = janela[-1].copy()
        nova[0] = p
        nova[1:] = 0.0  # exógenas futuras = neutras (sem evento / sem notícia)
        janela = np.vstack([janela[1:], nova])
        preds.append(p)
    return np.array(preds) * amp[0] + minimos[0]


# ----------------------------- UI -----------------------------
st.title("🔮 Previsão de Preços de Ações - Artigo 2")
st.caption("LSTM treinada no período escolhido | previsão 1 dia à frente (recursiva para múltiplos dias)")

hoje = dt.date.today()

with st.sidebar:
    st.header("⚙️ Configuração")
    ticker = st.selectbox("Ativo", ATIVOS_UI, index=ATIVOS_UI.index("PETR4") if "PETR4" in ATIVOS_UI else 0)
    modo_ui = st.selectbox("Modelo", list(MODOS_UI.keys()), index=0)
    modo = MODOS_UI[modo_ui]
    look_back = st.selectbox("Janela (look-back)", [1, 3], index=0)
    periodo = st.date_input(
        "Período de treinamento",
        value=(hoje - dt.timedelta(days=3 * 365), hoje),
        min_value=dt.date(2010, 1, 1), max_value=hoje,
    )
    epochs = st.slider("Épocas máximas", 50, 200, 100, 10)
    botao = st.button("🚀 Treinar modelo", type="primary")

if isinstance(periodo, tuple) and len(periodo) == 2:
    ini, fim = periodo
else:
    st.info("Selecione o período de treinamento completo (início e fim) na barra lateral.")
    st.stop()

if not botao:
    st.info("Configure os parâmetros na barra lateral e clique em **Treinar modelo**.")
    st.stop()

modelo, minimos, amp, matriz, info = treinar_modelo(ticker, ini, fim, modo, look_back, epochs)
if modelo is None:
    st.error("Dados insuficientes para o período escolhido (mínimo 60 observações).")
    st.stop()

ultima_data = matriz.index[-1].date()
st.success(
    f"Modelo treinado: **{ticker}** | {info['obs_treino']} obs de treino | "
    f"{info['epocas_executadas']} épocas | RMSE in-sample R$ {info['rmse_treino_insample']:.2f} | "
    f"último preço disponível: **{ultima_data.strftime('%d/%m/%Y')}**"
)

st.markdown("### 📅 Data da previsão")
data_alvo = st.date_input(
    "Escolha a data para prever o preço de fechamento",
    value=hoje + dt.timedelta(days=2),
    min_value=ini + dt.timedelta(days=look_back + 1),
    max_value=hoje + dt.timedelta(days=90),
)
if isinstance(data_alvo, tuple):
    data_alvo = data_alvo[0]
ts_alvo = pd.Timestamp(data_alvo)

# Ajusta para dia útil disponível / dia útil de pregão
if ts_alvo <= matriz.index[-1]:
    candidatos = matriz.index[matriz.index <= ts_alvo]
    if len(candidatos) == 0:
        st.error("Data anterior ao início dos dados.")
        st.stop()
    ts_usada = candidatos[-1]
    if ts_usada != ts_alvo:
        st.warning(f"A data escolhida não é dia de pregão. Usando o dia útil anterior: **{ts_usada.date().strftime('%d/%m/%Y')}**")
    caso = "passado"
else:
    bdays = pd.bdate_range(matriz.index[-1] + pd.offsets.BDay(1), ts_alvo)
    if len(bdays) == 0:
        st.error("Não há dias úteis entre o último preço e a data escolhida.")
        st.stop()
    if len(bdays) > MAX_PASSOS_FUTURO:
        st.error(f"Limite de {MAX_PASSOS_FUTURO} dias úteis de previsão recursiva. Escolha uma data mais próxima.")
        st.stop()
    ts_usada = bdays[-1]
    if ts_usada != ts_alvo:
        st.warning(f"A data escolhida não é dia de pregão. Prevendo até o dia útil anterior: **{ts_usada.date().strftime('%d/%m/%Y')}**")
    caso = "futuro"

# ----------------------------- CASO PASSADO -----------------------------
if caso == "passado":
    previsto, janela = prever_data_passada(modelo, matriz, minimos, amp, look_back, ts_usada)
    real = float(matriz.loc[ts_usada, "close"])
    erro_abs = previsto - real
    erro_pct = erro_abs / real * 100

    dentro_treino = ts_usada <= pd.Timestamp(fim)
    if dentro_treino:
        st.warning("⚠️ Comparação **dentro da amostra de treino** (otimista). Para comparação honesta, escolha uma data posterior ao fim do treinamento.")
    else:
        st.info("✅ Comparação **fora da amostra de treino** (o modelo não viu estes dias durante o treinamento).")

    c1, c2, c3 = st.columns(3)
    c1.metric("Preço REAL", f"R$ {real:.2f}")
    c2.metric("Preço PREVISTO", f"R$ {previsto:.2f}")
    c3.metric("Erro", f"{erro_pct:+.2f}%", f"R$ {erro_abs:+.2f}")

    st.markdown("#### Janela de look-back usada como entrada (preços reais)")
    tab_janela = janela[["close"]].copy()
    tab_janela.columns = ["Preço real (entrada)"]
    tab_janela.index = tab_janela.index.strftime("%d/%m/%Y")
    st.table(tab_janela.round(2))

    st.markdown("#### Comparação no dia alvo")
    tab_comp = pd.DataFrame({
        "Dia": [ts_usada.strftime("%d/%m/%Y"), ts_usada.strftime("%d/%m/%Y")],
        "Tipo": ["Real", "Previsto"],
        "Preço (R$)": [round(real, 2), round(previsto, 2)],
    })
    st.table(tab_comp)

    fig = go.Figure()
    serie_vis = matriz["close"].iloc[max(0, matriz.index.get_loc(ts_usada) - 60):]
    fig.add_trace(go.Scatter(x=serie_vis.index, y=serie_vis.values, name="Preço real", line=dict(color="black")))
    fig.add_trace(go.Scatter(x=[ts_usada], y=[previsto], mode="markers", name="Previsto",
                             marker=dict(color="red", size=12, symbol="star")))
    fig.add_trace(go.Scatter(x=[ts_usada], y=[real], mode="markers", name="Real no dia",
                             marker=dict(color="green", size=10, symbol="circle")))
    fig.update_layout(title=f"{ticker} - real vs previsto em {ts_usada.date().strftime('%d/%m/%Y')}",
                      yaxis_title="Preço (R$)")
    st.plotly_chart(fig, use_container_width=True)

# ----------------------------- CASO FUTURO -----------------------------
else:
    n_passos = len(bdays)
    preds = prever_futuro(modelo, matriz, minimos, amp, look_back, n_passos)
    preco_alvo = preds[-1]

    st.info(
        f"🔮 Previsão recursiva de **{n_passos} dia(s) útil(eis)** à frente. "
        f"Exógenas futuras assumidas como neutras (sem evento/notícia conhecida). "
        f"Quanto mais passos, maior a incerteza."
    )
    st.metric(
        f"Preço previsto para {ts_usada.date().strftime('%d/%m/%Y')}",
        f"R$ {preco_alvo:.2f}",
        delta=f"{(preco_alvo / float(matriz['close'].iloc[-1]) - 1) * 100:+.2f}% vs último preço",
    )

    df_prev = pd.DataFrame({"data": bdays, "previsto": preds})
    df_prev["tipo"] = "PREVISTO"
    df_real = matriz["close"].reset_index()
    df_real.columns = ["data", "close"]
    df_real["tipo"] = "REAL"

    st.markdown("#### Preços reais (existentes) + preços previstos")
    fig = go.Figure()
    serie_vis = matriz["close"].iloc[-120:]
    fig.add_trace(go.Scatter(x=serie_vis.index, y=serie_vis.values, name="Preço real", line=dict(color="black")))
    fig.add_trace(go.Scatter(
        x=[matriz.index[-1]] + list(bdays),
        y=[float(matriz["close"].iloc[-1])] + list(preds),
        name="Previsão", line=dict(color="red", dash="dash"),
    ))
    fig.add_trace(go.Scatter(x=[ts_usada], y=[preco_alvo], mode="markers", name="Alvo",
                             marker=dict(color="red", size=14, symbol="star")))
    fig.update_layout(title=f"{ticker} - reais até {ultima_data.strftime('%d/%m/%Y')} e previstos até {ts_usada.date().strftime('%d/%m/%Y')}",
                      yaxis_title="Preço (R$)", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Tabela dia a dia (reais recentes + previstos)")
    tab = pd.concat([
        df_real.tail(10).rename(columns={"close": "preco"})[["data", "preco", "tipo"]],
        df_prev.rename(columns={"previsto": "preco"})[["data", "preco", "tipo"]],
    ], ignore_index=True)
    tab["data"] = tab["data"].dt.strftime("%d/%m/%Y")
    tab["preco"] = tab["preco"].round(2)
    st.table(tab)

    csv = df_prev.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Baixar previsões (CSV)", csv, f"previsoes_{ticker}_{ts_usada.date()}.csv", "text/csv")

st.markdown("---")
st.caption(
    "⚠️ Aviso: ferramenta de pesquisa acadêmica. Previsões de preços são incertas e "
    "NÃO constituem recomendação de investimento."
)