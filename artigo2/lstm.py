# artigo2/lstm.py
"""
Modelos LSTM do Artigo 2.

Configurações:
- M0  : réplica do Artigo 1 — univariado, shape (samples, 1, look_back)
- M0' : univariado em formato temporal — shape (samples, look_back, 1)
- M1  : multivariado (preço + 3 exógenas) — shape (samples, look_back, 1+K)

Protocolo FIXO (sem tuning -> anti-overfitting):
- LSTM(10) + Dense(1); loss=MSE; Adam(lr=0.001); epochs<=100; batch=1
- EarlyStopping(patience=10, restore_best_weights=True)  [descrito no Art. 1]
- seed=7; Min-Max fitado SOMENTE no treino; split cronológico 67/33
"""
import numpy as np
import pandas as pd
import tensorflow as tf

try:  # Keras 3 (TF >= 2.16) ou Keras standalone
    from keras.models import Sequential
    from keras.layers import LSTM, Dense, Dropout
    from keras.callbacks import EarlyStopping
    from keras.optimizers import Adam
except ImportError:  # fallback para TF antigo
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    from tensorflow.keras.callbacks import EarlyStopping
    from tensorflow.keras.optimizers import Adam

from sklearn.metrics import mean_squared_error

from artigo2 import config, dados
from artigo2.janelas import (
    criar_conjunto_dados_univariado,
    criar_conjunto_dados_multivariado,
    indices_alvo,
)


def calcular_wmape(valores_reais, valores_previstos, pesos=None):
    """WMAPE — replicado verbatim do código do Artigo 1 (2024)."""
    if pesos is None:
        pesos = np.ones_like(valores_reais)
    erro_absoluto_ponderado = pesos * np.abs(valores_reais - valores_previstos)
    soma_erros_absolutos_ponderados = np.sum(erro_absoluto_ponderado)
    soma_valores_reais_ponderados = np.sum(pesos * np.abs(valores_reais))
    return soma_erros_absolutos_ponderados / soma_valores_reais_ponderados


def _sementes():
    tf.random.set_seed(config.SEMENTE)
    np.random.seed(config.SEMENTE)


def _minmax_treino(treino_matriz):
    """Min-Max [0,1] ajustado SOMENTE no treino (anti-vazamento)."""
    minimos = treino_matriz.min(axis=0)
    amplitude = treino_matriz.max(axis=0) - minimos
    amplitude[amplitude == 0] = 1.0
    return minimos, amplitude


def preparar_dados(matriz: pd.DataFrame, look_back: int, modo: str) -> dict:
    """
    Prepara tensores de treino/teste para uma configuração (M0/M0p/M1).
    """
    if modo in ("M0", "M0p"):
        colunas = ["close"]
    elif modo == "M1":
        colunas = dados.COLUNAS_MATRIZ
    elif modo == "M1v2":
        colunas = config.COLUNAS_M1V2
    elif modo == "M3":
        colunas = ["close", "exo_noticia"]
    else:
        raise ValueError(f"modo desconhecido: {modo}")

    valores = matriz[colunas].to_numpy(dtype="float32")

    # Split cronológico ANTES de normalizar
    corte = int(len(valores) * config.FRACAO_TREINO)
    treino_bruto, teste_bruto = valores[:corte], valores[corte:]

    minimos, amplitude = _minmax_treino(treino_bruto)
    treino_norm = (treino_bruto - minimos) / amplitude
    teste_norm = (teste_bruto - minimos) / amplitude

    if modo == "M0":
        treinoX, treinoY = criar_conjunto_dados_univariado(treino_norm, look_back)
        testeX, testeY = criar_conjunto_dados_univariado(teste_norm, look_back)
        treinoX = treinoX.reshape(treinoX.shape[0], 1, treinoX.shape[1])
        testeX = testeX.reshape(testeX.shape[0], 1, testeX.shape[1])
    else:  # M0p e M1: formato temporal (samples, look_back, F)
        treinoX, treinoY = criar_conjunto_dados_multivariado(treino_norm, look_back)
        testeX, testeY = criar_conjunto_dados_multivariado(teste_norm, look_back)

    # Datas dos alvos de teste (necessárias p/ análise de robustez por regime)
    datas_teste = matriz.index[corte:][indices_alvo(len(teste_norm), look_back)]

    return {
        "treinoX": treinoX, "treinoY": treinoY,
        "testeX": testeX, "testeY": testeY,
        "datas_teste": datas_teste,
        "min_close": float(minimos[0]), "amp_close": float(amplitude[0]),
        "input_shape": treinoX.shape[1:],
    }


def construir_modelo(input_shape, dropout: float = 0.0):
    _sementes()
    modelo = Sequential()
    modelo.add(LSTM(config.LSTM_UNIDADES, input_shape=input_shape))
    if dropout > 0:
        modelo.add(Dropout(dropout))
    modelo.add(Dense(1))
    modelo.compile(loss="mean_squared_error",
                   optimizer=Adam(learning_rate=config.TAXA_APRENDIZADO))
    return modelo


def treinar_e_avaliar(matriz: pd.DataFrame, look_back: int, modo: str,
                      epocas: int = None) -> dict:
    """
    Treina uma configuração e retorna métricas (RMSE/WMAPE) + previsões
    em escala de preço, alinhadas às datas de teste.
    """
    prep = preparar_dados(matriz, look_back, modo)
    dropout = config.DROPOUT_V2 if modo == "M1v2" else 0.0
    modelo = construir_modelo(prep["input_shape"], dropout=dropout)

    early = EarlyStopping(
        monitor="loss",
        patience=config.PACIENCIA_EARLY_STOPPING,
        restore_best_weights=True,
    )
    modelo.fit(
        prep["treinoX"], prep["treinoY"],
        epochs=epocas or config.EPOCAS,
        batch_size=config.BATCH_SIZE,
        verbose=0,
        callbacks=[early],
    )

    prev_treino_norm = modelo.predict(prep["treinoX"], verbose=0)[:, 0]
    prev_teste_norm = modelo.predict(prep["testeX"], verbose=0)[:, 0]

    # Inversão para escala de preço (coluna close)
    inv = lambda v: v * prep["amp_close"] + prep["min_close"]
    real_treino, real_teste = inv(prep["treinoY"]), inv(prep["testeY"])
    prev_treino, prev_teste = inv(prev_treino_norm), inv(prev_teste_norm)

    return {
        "modo": modo,
        "look_back": look_back,
        "rmse_treino": float(np.sqrt(mean_squared_error(real_treino, prev_treino))),
        "rmse_teste": float(np.sqrt(mean_squared_error(real_teste, prev_teste))),
        "wmape_treino": float(calcular_wmape(real_treino, prev_treino)),
        "wmape_teste": float(calcular_wmape(real_teste, prev_teste)),
        "datas_teste": prep["datas_teste"],
        "real_teste": real_teste,
        "prev_teste": prev_teste,
        "epocas_executadas": int(len(modelo.history.history["loss"])),
    }