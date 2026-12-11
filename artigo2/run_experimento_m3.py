# artigo2/run_experimento_m3.py
"""
Experimento M3: sentimento real de notícias como exógena contínua.
Janela: set/2026 → hoje (caso ilustrativo, amostra pequena).
Compara: M0p (baseline) vs M3 (com sentimento de notícias).
"""
import os
import warnings
import pandas as pd

from artigo2 import dados, lstm
from artigo2.sentimento_noticias import sentimento_diario_por_ativo

warnings.filterwarnings("ignore", category=FutureWarning)
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

# Janela M3: últimas semanas (onde há notícias)
DATA_INICIO_M3 = "2026-09-22"
DATA_FIM_M3 = "2026-10-20"


def main():
    print("="*80)
    print("EXPERIMENTO M3 — Sentimento de notícias como exógena contínua")
    print("="*80)
    print(f"Janela: {DATA_INICIO_M3} → {DATA_FIM_M3}")
    print("⚠️  Caso ilustrativo: amostra pequena (~3-4 semanas)")
    print()

    # Descobre quais ativos têm notícias no período
    df_noticias = sentimento_diario_por_ativo(DATA_INICIO_M3, DATA_FIM_M3)
    if df_noticias.empty:
        print("❌ Nenhuma notícia encontrada no período.")
        return

    # Pega ativos com pelo menos 1 dia com notícia
    ativos_com_noticias = (
        df_noticias[df_noticias['news_count'] > 0]['ticker'].unique().tolist()
    )
    print(f"Ativos com notícias no período: {ativos_com_noticias}")
    print()

    # Resumo das notícias
    print("Resumo das notícias por ativo:")
    resumo = (df_noticias[df_noticias['news_count'] > 0]
              .groupby('ticker')
              .agg(dias_com_noticias=('news_count', 'count'),
                   total_noticias=('news_count', 'sum'),
                   sent_medio=('mean_sentiment', 'mean'))
              .round(3))
    print(resumo.to_string())
    print()

    resultados = []
    for ativo in ativos_com_noticias:
        print(f"\n{'='*60}")
        print(f"Ativo: {ativo}")
        print(f"{'='*60}")

        m = dados.montar_matriz_m3(ativo, DATA_INICIO_M3, DATA_FIM_M3)
        if len(m) < 10:
            print(f"  ⚠️ Série muito curta ({len(m)} obs) — pulando")
            continue

        print(f"  Série: {len(m)} observações")

        # M0p (baseline sem notícias)
        try:
            r_m0p = lstm.treinar_e_avaliar(m, look_back=1, modo="M0p", epocas=50)
            print(f"  M0p  | RMSE {r_m0p['rmse_teste']:.4f} | "
                  f"WMAPE {r_m0p['wmape_teste']*100:.2f}% | "
                  f"épocas {r_m0p['epocas_executadas']}")
        except Exception as e:
            print(f"  M0p falhou: {e}")
            r_m0p = None

        # M3 (com sentimento)
        try:
            r_m3 = lstm.treinar_e_avaliar(m, look_back=1, modo="M3", epocas=50)
            print(f"  M3   | RMSE {r_m3['rmse_teste']:.4f} | "
                  f"WMAPE {r_m3['wmape_teste']*100:.2f}% | "
                  f"épocas {r_m3['epocas_executadas']}")
        except Exception as e:
            print(f"  M3 falhou: {e}")
            r_m3 = None

        if r_m0p and r_m3:
            ganho = (r_m0p['wmape_teste'] - r_m3['wmape_teste']) / r_m0p['wmape_teste'] * 100
            print(f"  → Ganho de M3 sobre M0p: {ganho:+.1f}%")
            resultados.append({
                'ativo': ativo,
                'M0p_WMAPE': r_m0p['wmape_teste'],
                'M3_WMAPE': r_m3['wmape_teste'],
                'ganho_%': ganho,
                'n_dias_noticia': int(resumo.loc[ativo, 'dias_com_noticias'])
                    if ativo in resumo.index else 0,
            })

    if resultados:
        print("\n" + "="*80)
        print("CONSOLIDADO M3")
        print("="*80)
        df_res = pd.DataFrame(resultados)
        print(df_res.to_string(index=False))
        print()
        print("📝 Interpretação: caso ilustrativo. Resultados descritivos;")
        print("   testes estatísticos formais exigem amostras maiores.")
    else:
        print("\n⚠️ Nenhum ativo produziu resultados comparáveis.")


if __name__ == "__main__":
    main()