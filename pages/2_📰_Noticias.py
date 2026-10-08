# app/dashboard/pages/2_📰_Noticias.py
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from app.dashboard.utils.data_loader import load_dashboard_data

st.set_page_config(page_title="Notícias", page_icon="📰", layout="wide")

st.title("📰 Notícias Financeiras")
st.markdown("---")

# Carrega dados
with st.spinner("Carregando notícias..."):
    data = load_dashboard_data()
    df_news = data['news']

if df_news.empty:
    st.warning("⚠️ Nenhuma notícia encontrada no banco de dados.")
    st.stop()

# Sidebar - Filtros
st.sidebar.header("🔍 Filtros")

# Filtro por ativo
tickers = ['Todos'] + sorted(df_news['ticker'].unique().tolist())
selected_ticker = st.sidebar.selectbox("Ativo", tickers)

# Filtro por sentimento
sentimentos = ['Todos', 'POSITIVO', 'NEUTRO', 'NEGATIVO']
selected_sentiment = st.sidebar.selectbox("Sentimento", sentimentos)

# Filtro por data
min_date = df_news['published_at'].min().date()
max_date = df_news['published_at'].max().date()

date_range = st.sidebar.date_input(
    "Período",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Filtro por relevância mínima
min_relevance = st.sidebar.slider("Relevância Mínima", 0.0, 1.0, 0.0, 0.05)

# Aplica filtros
df_filtered = df_news.copy()

if selected_ticker != 'Todos':
    df_filtered = df_filtered[df_filtered['ticker'] == selected_ticker]

if selected_sentiment != 'Todos':
    df_filtered = df_filtered[df_filtered['label'] == selected_sentiment]

if len(date_range) == 2:
    start_date, end_date = date_range
    df_filtered = df_filtered[
        (df_filtered['published_at'].dt.date >= start_date) &
        (df_filtered['published_at'].dt.date <= end_date)
    ]

df_filtered = df_filtered[df_filtered['relevance_score'] >= min_relevance]

# Métricas
st.subheader(f"📊 {len(df_filtered)} notícias encontradas")

col1, col2, col3 = st.columns(3)
with col1:
    avg_sent = df_filtered['sentiment_score'].mean() if not df_filtered.empty else 0
    st.metric("Sentimento Médio", f"{avg_sent:+.3f}")
with col2:
    avg_impact = df_filtered['impact_score'].mean() if not df_filtered.empty else 0
    st.metric("Impacto Médio", f"{avg_impact:+.3f}")
with col3:
    avg_conf = df_filtered['confidence_score'].mean() if not df_filtered.empty else 0
    st.metric("Confiança Média", f"{avg_conf:.2f}")

st.markdown("---")

# Tabela de notícias
st.subheader("📋 Lista de Notícias")

if df_filtered.empty:
    st.info("Nenhuma notícia atende aos filtros selecionados.")
else:
    # Prepara dados para exibição
    display_df = df_filtered[[
        'published_at', 'ticker', 'company_name', 'title', 
        'label', 'sentiment_score', 'confidence_score',
        'impact_score', 'relevance_score', 'url'
    ]].copy()
    
    display_df['published_at'] = pd.to_datetime(display_df['published_at']).dt.strftime('%Y-%m-%d %H:%M')
    display_df = display_df.sort_values('published_at', ascending=False)
    
    # Formata para exibição
    display_df.columns = [
        'Data/Hora', 'Ticker', 'Empresa', 'Título',
        'Sentimento', 'Score', 'Confiança',
        'Impacto', 'Relevância', 'URL'
    ]
    
    # Color coding
    def color_sentiment(val):
        if val == 'POSITIVO':
            return 'background-color: #d1fae5; color: #065f46'
        elif val == 'NEGATIVO':
            return 'background-color: #fee2e2; color: #991b1b'
        return 'background-color: #f3f4f6; color: #374151'
    
    styled_df = display_df.style.applymap(
        color_sentiment, subset=['Sentimento']
    ).format({
        'Score': '{:+.3f}',
        'Confiança': '{:.2f}',
        'Impacto': '{:+.3f}',
        'Relevância': '{:.2f}'
    })
    
    st.dataframe(
        styled_df,
        use_container_width=True,
        height=600,
        column_config={
            "URL": st.column_config.LinkColumn("URL", display_text="🔗 Abrir")
        }
    )
    
    # Download CSV
    csv = display_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        "📥 Baixar CSV",
        csv,
        "noticias_filtradas.csv",
        "text/csv",
        key='download-csv'
    )