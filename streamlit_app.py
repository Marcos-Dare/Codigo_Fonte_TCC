# app.py
import streamlit as st
import sys
from pathlib import Path

# Adiciona o diretório raiz ao path
sys.path.append(str(Path(__file__).resolve().parent))

st.set_page_config(
    page_title="B3 Sentiment Analysis",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Sidebar com navegação
st.sidebar.title("📈 B3 Sentiment")
st.sidebar.markdown("---")

st.sidebar.markdown("""
### Navegação

📊 **Dashboard**  
Visão geral do sistema

📰 **Notícias**  
Explorar notícias por filtros

🎯 **Análise por Ativo**  
Deep-dive em cada ticker

🤖 **Machine Learning**  
Resultados dos modelos
""")

st.sidebar.markdown("---")

st.sidebar.markdown("""
### ⚙️ Status do Sistema

Este dashboard mostra dados coletados automaticamente.

**Última atualização:**  
Dados carregados sob demanda (cache de 5 min)
""")

# Conteúdo principal
st.title("📈 Sistema de Análise de Sentimento B3")

st.markdown("""
## Bem-vindo ao Dashboard

Este sistema investiga empiricamente a relação entre **sentimento de notícias financeiras** 
e o **comportamento de ações da B3**.

### O que este sistema faz:

1. **Coleta** notícias de fontes financeiras brasileiras
2. **Identifica** quais ativos são mencionados
3. **Classifica** o sentimento usando Transformers (BERT)
4. **Calcula** scores de relevância, recência e impacto
5. **Treina** modelos de ML para testar a hipótese
6. **Apresenta** os resultados de forma transparente

### Como navegar:

- Use o menu lateral para explorar diferentes aspectos
- Filtre notícias por ativo, sentimento, data ou relevância
- Veja análises detalhadas por ticker
- Compare modelos de ML com diferentes conjuntos de features

### Metodologia Científica:

Os resultados apresentados são **experimentais**. O sistema:
- ✅ Não assume que "sentimento positivo = ação vai subir"
- ✅ Compara modelos com e sem features de notícias
- ✅ Valida temporalmente (sem lookahead bias)
- ✅ Documenta limitações explicitamente
- ❌ Não constitui recomendação de investimento

### Limitações Conhecidas:

- Amostra limitada de notícias (coleta recente)
- Modelos treinados com poucos dados de notícias
- Fontes com paywall/bloqueio reduzem cobertura
- Resultados devem ser interpretados com cautela

---

**Comece explorando o 📊 Dashboard para uma visão geral!**
""")

# Métricas rápidas
st.markdown("## 📊 Visão Rápida")

try:
    from app.dashboard.utils.data_loader import load_dashboard_data, get_summary_stats
    
    with st.spinner("Carregando estatísticas..."):
        data = load_dashboard_data()
        stats = get_summary_stats(data['news'], data['features'])
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Notícias", stats['total_news'])
    with col2:
        st.metric("Ativos", stats['total_assets'])
    with col3:
        st.metric("Sentimento Médio", f"{stats['avg_sentiment']:+.3f}")
    with col4:
        st.metric("Dias c/ Notícias", stats['total_days_with_news'])
        
except Exception as e:
    st.error(f"Erro ao carregar dados: {e}")
    st.info("Certifique-se de que o pipeline foi executado: `python -m app.main`")