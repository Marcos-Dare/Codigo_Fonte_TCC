# app/dashboard/pages/1_📊_Dashboard.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from app.dashboard.utils.data_loader import load_dashboard_data, get_summary_stats

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")

st.title("📊 Dashboard - Análise de Sentimento B3")
st.markdown("---")

# Carrega dados
with st.spinner("Carregando dados..."):
    data = load_dashboard_data()
    df_news = data['news']
    df_features = data['features']
    df_assets = data['assets']
    
stats = get_summary_stats(df_news, df_features)

# Métricas principais
st.subheader("📈 Métricas Principais")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total de Notícias", stats['total_news'])
with col2:
    st.metric("Ativos Mencionados", stats['total_assets'])
with col3:
    st.metric("Sentimento Médio", f"{stats['avg_sentiment']:+.3f}")
with col4:
    st.metric("Dias com Notícias", stats['total_days_with_news'])

st.markdown("---")

# Distribuição de Sentimentos
st.subheader("🎭 Distribuição de Sentimentos")

col1, col2 = st.columns([1, 2])

with col1:
    # Gráfico de pizza
    sentiment_data = {
        'Sentimento': ['Positivo', 'Neutro', 'Negativo'],
        'Porcentagem': [stats['positive_pct'], stats['neutral_pct'], stats['negative_pct']]
    }
    
    fig_pie = px.pie(
        sentiment_data, 
        values='Porcentagem', 
        names='Sentimento',
        color='Sentimento',
        color_discrete_map={
            'Positivo': '#10b981',
            'Neutro': '#6b7280',
            'Negativo': '#ef4444'
        },
        hole=0.4
    )
    fig_pie.update_layout(margin=dict(t=0, b=0, l=0, r=0))
    st.plotly_chart(fig_pie, use_container_width=True)

with col2:
    # Top 10 ativos por número de menções
    if not df_news.empty:
        top_assets = df_news['ticker'].value_counts().head(10).reset_index()
        top_assets.columns = ['Ticker', 'Menções']
        
        fig_bar = px.bar(
            top_assets,
            x='Ticker',
            y='Menções',
            title="Top 10 Ativos Mencionados",
            color='Menções',
            color_continuous_scale='blues'
        )
        fig_bar.update_layout(xaxis_title="Ticker", yaxis_title="Menções")
        st.plotly_chart(fig_bar, use_container_width=True)

st.markdown("---")

# Timeline de Sentimentos
st.subheader("📅 Timeline de Sentimentos")

if not df_news.empty:
    df_news_copy = df_news.copy()
    df_news_copy['date'] = pd.to_datetime(df_news_copy['published_at']).dt.date
    
    daily_sentiment = df_news_copy.groupby('date').agg({
        'sentiment_score': 'mean',
        'news_id': 'nunique'
    }).reset_index()
    daily_sentiment.columns = ['date', 'avg_sentiment', 'news_count']
    
    fig_timeline = go.Figure()
    
    fig_timeline.add_trace(go.Bar(
        x=daily_sentiment['date'],
        y=daily_sentiment['news_count'],
        name='Qtd. Notícias',
        yaxis='y',
        marker_color='#94a3b8',
        opacity=0.6
    ))
    
    fig_timeline.add_trace(go.Scatter(
        x=daily_sentiment['date'],
        y=daily_sentiment['avg_sentiment'],
        name='Sentimento Médio',
        yaxis='y2',
        mode='lines+markers',
        line=dict(color='#3b82f6', width=3),
        marker=dict(size=8)
    ))
    
    fig_timeline.update_layout(
        title='Volume de Notícias e Sentimento Médio por Dia',
        yaxis=dict(title='Quantidade de Notícias', side='left'),
        yaxis2=dict(title='Sentimento Médio', overlaying='y', side='right'),
        hovermode='x unified',
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    
    st.plotly_chart(fig_timeline, use_container_width=True)

st.markdown("---")

# Aviso Metodológico
st.info("""
**⚠️ Aviso Metodológico**

Este dashboard apresenta resultados experimentais baseados em dados coletados automaticamente. 

**Limitações conhecidas:**
- Amostra limitada de notícias (atualmente {} notícias)
- Apenas {} dias com dados de sentimento agregados
- Modelos de ML treinados com amostra insuficiente para validação robusta

**Os resultados NÃO constituem recomendação de investimento.**
""".format(stats['total_news'], stats['total_days_with_news']))