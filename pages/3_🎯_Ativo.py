# app/dashboard/pages/3_🎯_Ativo.py
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from app.dashboard.utils.data_loader import load_dashboard_data

st.set_page_config(page_title="Análise por Ativo", page_icon="🎯", layout="wide")

st.title("🎯 Análise por Ativo")
st.markdown("---")

# Carrega dados
with st.spinner("Carregando dados..."):
    data = load_dashboard_data()
    df_news = data['news']
    df_features = data['features']

# Seleciona ativo
tickers = sorted(df_news['ticker'].unique().tolist()) if not df_news.empty else []

if not tickers:
    st.warning("⚠️ Nenhum ativo com notícias encontrado.")
    st.stop()

selected_ticker = st.selectbox("Selecione o ativo:", tickers)

# Filtra dados do ativo
df_asset_news = df_news[df_news['ticker'] == selected_ticker].copy()

if df_asset_news.empty:
    st.info(f"ℹ️ Nenhuma notícia encontrada para {selected_ticker}.")
    st.stop()

# Informações do ativo
company_name = df_asset_news['company_name'].iloc[0]
st.subheader(f"{selected_ticker} - {company_name}")

# Métricas do ativo
col1, col2, col3, col4 = st.columns(4)

total_news = df_asset_news['news_id'].nunique()
avg_sentiment = df_asset_news['sentiment_score'].mean()
avg_impact = df_asset_news['impact_score'].mean()
avg_confidence = df_asset_news['confidence_score'].mean()

with col1:
    st.metric("Total de Notícias", total_news)
with col2:
    delta_color = "normal" if avg_sentiment > 0 else "inverse"
    st.metric("Sentimento Médio", f"{avg_sentiment:+.3f}", delta=None)
with col3:
    st.metric("Impacto Médio", f"{avg_impact:+.3f}")
with col4:
    st.metric("Confiança Média", f"{avg_confidence:.2f}")

st.markdown("---")

# Distribuição de Sentimentos
st.subheader("🎭 Distribuição de Sentimentos")

col1, col2 = st.columns([1, 2])

with col1:
    # Remove duplicatas por news_id
    df_unique = df_asset_news.drop_duplicates(subset=['news_id'])
    label_counts = df_unique['label'].value_counts().reset_index()
    label_counts.columns = ['Sentimento', 'Quantidade']
    
    fig_pie = px.pie(
        label_counts,
        values='Quantidade',
        names='Sentimento',
        color='Sentimento',
        color_discrete_map={
            'POSITIVO': '#10b981',
            'NEUTRO': '#6b7280',
            'NEGATIVO': '#ef4444'
        },
        hole=0.4
    )
    fig_pie.update_layout(margin=dict(t=0, b=0, l=0, r=0))
    st.plotly_chart(fig_pie, use_container_width=True)

with col2:
    # Timeline de sentimento
    df_unique['date'] = pd.to_datetime(df_unique['published_at']).dt.date
    
    daily_data = df_unique.groupby('date').agg({
        'sentiment_score': ['mean', 'count']
    }).reset_index()
    daily_data.columns = ['date', 'avg_sentiment', 'count']
    
    fig_timeline = go.Figure()
    
    fig_timeline.add_trace(go.Bar(
        x=daily_data['date'],
        y=daily_data['count'],
        name='Qtd. Notícias',
        marker_color='#94a3b8',
        opacity=0.6
    ))
    
    fig_timeline.add_trace(go.Scatter(
        x=daily_data['date'],
        y=daily_data['avg_sentiment'],
        name='Sentimento Médio',
        mode='lines+markers',
        line=dict(color='#3b82f6', width=3),
        yaxis='y2'
    ))
    
    fig_timeline.update_layout(
        yaxis=dict(title='Quantidade', side='left'),
        yaxis2=dict(title='Sentimento', overlaying='y', side='right'),
        hovermode='x unified',
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(t=30, b=30, l=50, r=50)
    )
    
    st.plotly_chart(fig_timeline, use_container_width=True)

st.markdown("---")

# Tópicos mais frequentes
if 'topic' in df_asset_news.columns and not df_asset_news['topic'].isna().all():
    st.subheader("🏷️ Tópicos Mais Frequentes")
    
    all_topics = []
    for topics_list in df_asset_news['topic']:
        if isinstance(topics_list, list):
            all_topics.extend(topics_list)
    
    if all_topics:
        topic_counts = pd.Series(all_topics).value_counts().head(10).reset_index()
        topic_counts.columns = ['Tópico', 'Frequência']
        
        fig_topics = px.bar(
            topic_counts,
            x='Frequência',
            y='Tópico',
            orientation='h',
            title="Top 10 Tópicos",
            color='Frequência',
            color_continuous_scale='blues'
        )
        fig_topics.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_topics, use_container_width=True)

st.markdown("---")

# Top 5 Notícias
st.subheader("📰 Top 5 Notícias por Impacto")

top_news = df_asset_news.nlargest(5, 'impact_score')[[
    'published_at', 'title', 'label', 'sentiment_score', 
    'impact_score', 'relevance_score', 'url'
]].copy()

top_news['published_at'] = pd.to_datetime(top_news['published_at']).dt.strftime('%Y-%m-%d %H:%M')

for _, row in top_news.iterrows():
    with st.container():
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            # Badge de sentimento
            sentiment_color = {
                'POSITIVO': '🟢',
                'NEUTRO': '⚪',
                'NEGATIVO': '🔴'
            }.get(row['label'], '⚪')
            
            st.markdown(f"**{sentiment_color} {row['title']}**")
            st.caption(f"{row['published_at']}")
        
        with col2:
            st.metric("Impacto", f"{row['impact_score']:+.3f}")
        
        with col3:
            st.markdown(f"[🔗 Abrir]({row['url']})")
        
        st.divider()