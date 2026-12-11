# artigo2/janelas.py
"""
Construção de janelas deslizantes (sliding window) para os modelos LSTM.

- M0  (réplica 2024): a janela vira FEATURES em 1 passo de tempo -> (samples, 1, look_back)
- M0' e M1 (temporal): a janela vira TIME STEPS com F features por passo -> (samples, look_back, F)

Anti-vazamento: as janelas são montadas DENTRO de cada split (treino/teste),
exatamente como no código de 2024; exógenas de t+j (j>0) nunca entram na
janela que prevê t+1.
"""
import numpy as np


def criar_conjunto_dados_univariado(conjunto_dados, look_back):
    """Réplica fiel da função criar_conjunto_dados do Artigo 1 (2024)."""
    dadosX, dadosY = [], []
    for i in range(len(conjunto_dados) - look_back - 1):
        a = conjunto_dados[i:(i + look_back), 0]
        dadosX.append(a)
        dadosY.append(conjunto_dados[i + look_back, 0])
    return np.array(dadosX), np.array(dadosY)


def criar_conjunto_dados_multivariado(matriz, look_back):
    """
    matriz: array 2D (T, F) já normalizado; coluna 0 = preço (target).
    Retorna X (samples, look_back, F) e y (samples,) = preço normalizado de t+1.
    """
    dadosX, dadosY = [], []
    for i in range(len(matriz) - look_back - 1):
        dadosX.append(matriz[i:(i + look_back), :])
        dadosY.append(matriz[i + look_back, 0])
    return np.array(dadosX), np.array(dadosY)


def indices_alvo(tamanho_conjunto, look_back):
    """
    Posições (dentro do split) de cada alvo gerado, para alinhar
    previsões com datas: a amostra k prevê o índice k + look_back.
    """
    return np.arange(tamanho_conjunto - look_back - 1) + look_back