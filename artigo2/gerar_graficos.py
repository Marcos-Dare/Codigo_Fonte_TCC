# artigo2/gerar_graficos.py
"""
Gera séries dia a dia (real vs previsto) em CSV e gráficos no estilo
das Figuras 1-2 do Artigo 1, com janelas turbulentas sombreadas.
Uso:
    python -m artigo2.gerar_graficos            # padrão: PETR4, janela 1
    python -m artigo2.gerar_graficos VALE3 3    # ativo e janela à escolha
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from artigo2 import config, dados, lstm, arima
from artigo2.eventos import janelas_turbulentas

DIR_SAIDA = config.DIR_CACHE / "previsoes"
DIR_SAIDA.mkdir(parents=True, exist_ok=True)


def gerar(ativo: str, look_back: int):
    m = dados.montar_matriz(ativo)
    m2 = dados.montar_matriz_v2(ativo)

    resultados = {
        "M0p":  lstm.treinar_e_avaliar(m,  look_back=look_back, modo="M0p"),
        "M1v2": lstm.treinar_e_avaliar(m2, look_back=look_back, modo="M1v2"),
        "ARIMA": arima.treinar_e_avaliar_arima(m),
    }

    # 1) CSV dia a dia (evidência auditável para o artigo)
    linhas = []
    for nome, r in resultados.items():
        for d, real, prev in zip(r["datas_teste"], r["real_teste"], r["prev_teste"]):
            linhas.append({"modelo": nome, "data": d, "real": real, "previsto": prev})
    df = pd.DataFrame(linhas)
    csv_path = DIR_SAIDA / f"previsoes_{ativo}_j{look_back}.csv"
    df.to_csv(csv_path, index=False)

    # 2) Gráfico real vs previsto com regimes turbulentos sombreados
    fig, ax = plt.subplots(figsize=(12, 5))
    cores = {"M0p": "#1f77b4", "M1v2": "#d62728", "ARIMA": "#2ca02c"}
    r0 = resultados["M0p"]
    ax.plot(r0["datas_teste"], r0["real_teste"], color="black", lw=1.8, label="Preço real")
    for nome, r in resultados.items():
        ax.plot(r["datas_teste"], r["prev_teste"], color=cores[nome], lw=1.0,
                label=f"{nome} (WMAPE {r['wmape_teste']*100:.2f}%)")
    for ini, fim in janelas_turbulentas():
        ax.axvspan(ini, fim, color="orange", alpha=0.15)
    ax.set_title(f"{ativo} — real vs previsto (janela {look_back} dia); "
                 f"faixas laranja = regimes turbulentos")
    ax.set_ylabel("Preço de fechamento (R$)")
    ax.legend(loc="best")
    fig.tight_layout()
    png_path = DIR_SAIDA / f"grafico_{ativo}_j{look_back}.png"
    fig.savefig(png_path, dpi=200)
    plt.close(fig)

    print(f"CSV salvo:   {csv_path}")
    print(f"Gráfico:     {png_path}")


if __name__ == "__main__":
    ativo = sys.argv[1] if len(sys.argv) > 1 else "PETR4"
    lb = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    gerar(ativo, lb)