# app/dashboard/pages/4_🤖_ML.py
import streamlit as st
import pandas as pd
import plotly.express as px
from app.dashboard.utils.data_loader import load_dashboard_data

st.set_page_config(page_title="Machine Learning", page_icon="🤖", layout="wide")

st.title("🤖 Resultados de Machine Learning")
st.markdown("---")

# Carrega dados
with st.spinner("Carregando dados..."):
    data = load_dashboard_data()
    df_models = data['models']

if df_models.empty:
    st.warning("⚠️ Nenhum modelo treinado encontrado.")
    st.info("Execute `python -m app.scripts.run_ml_experiment` para treinar os modelos.")
    st.stop()

# Pivota os dados para ter métricas como colunas
df_pivot = df_models.pivot_table(
    index=['feature_set', 'model_type', 'target_name'],
    columns='metric_name',
    values='metric_value'
).reset_index()

st.subheader("📊 Comparação de Modelos")

# Filtros
col1, col2 = st.columns(2)

with col1:
    target_options = df_pivot['target_name'].unique().tolist()
    selected_target = st.selectbox("Target:", target_options)

with col2:
    metric_options = [c for c in df_pivot.columns if c not in ['feature_set', 'model_type', 'target_name']]
    selected_metric = st.selectbox("Métrica Principal:", metric_options, index=metric_options.index('accuracy') if 'accuracy' in metric_options else 0)

# Filtra pelo target
df_filtered = df_pivot[df_pivot['target_name'] == selected_target].copy()

# Gráfico de comparação
fig_compare = px.bar(
    df_filtered,
    x='model_type',
    y=selected_metric,
    color='feature_set',
    barmode='group',
    title=f"Comparação de Modelos - {selected_metric.upper()}",
    labels={
        'model_type': 'Modelo',
        selected_metric: selected_metric.upper(),
        'feature_set': 'Feature Set'
    }
)

st.plotly_chart(fig_compare, use_container_width=True)

st.markdown("---")

# Tabela detalhada
st.subheader("📋 Métricas Detalhadas")

# Formata para exibição
display_df = df_filtered.copy()
display_df.columns = [c.replace('_', ' ').title() for c in display_df.columns]

st.dataframe(
    display_df.style.format({
        col: '{:.4f}' for col in display_df.columns 
        if col not in ['Feature Set', 'Model Type', 'Target Name']
    }),
    use_container_width=True
)

st.markdown("---")

# Interpretação
st.subheader("🔍 Interpretação dos Resultados")

st.info("""
**Sobre os Feature Sets:**

- **A_market_only**: Usa apenas features de mercado (preço, volume, retornos, volatilidade)
- **B_news_only**: Usa apenas features de notícias (sentimento, impacto, relevância)
- **C_combined**: Combina features de mercado e notícias

**Hipótese testada:** As features de notícias (C_combined) agregam valor preditivo além do baseline de mercado (A_market_only)?

**Resultado:** Com a amostra atual limitada, a diferença entre os modelos não é estatisticamente significativa. Estudos futuros com mais dados são necessários para validar a hipótese.
""")

# Análise específica
if not df_filtered.empty:
    market_best = df_filtered[df_filtered['feature_set'] == 'A_market_only'][selected_metric].max()
    combined_best = df_filtered[df_filtered['feature_set'] == 'C_combined'][selected_metric].max()
    
    improvement = combined_best - market_best
    
    st.metric(
        "Melhoria de C_combined sobre A_market_only",
        f"{improvement:+.4f}",
        delta=f"{100*improvement/market_best:+.2f}%" if market_best > 0 else None
    )

st.markdown("---")

# Aviso
st.warning("""
**⚠️ Limitações Importantes:**

1. **Amostra pequena**: Apenas 5 dias-ativos com notícias disponíveis
2. **TimeSeriesSplit**: Validação temporal pode ter folds com poucas amostras de notícias
3. **Resultados experimentais**: Não devem ser interpretados como garantia de performance futura
4. **Não é recomendação de investimento**: Este é um sistema de pesquisa
""")