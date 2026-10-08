# Limitações do Experimento de Machine Learning

## Data do Experimento
- **Executado em**: 2026-10-08
- **Período de notícias**: 26/09/2026 a 02/10/2026 (7 dias)
- **Período de mercado**: 03/10/2024 a 02/10/2026 (2 anos)

## Estatísticas da Amostra
- **Total de notícias coletadas**: 94
- **Vínculos com ativos**: 20
- **Dias-ativos com notícias**: 5 (apenas em 2026-10-02)
- **Total de registros na feature store**: 6.422

## Resultados do Experimento

### Modelo A: Apenas Mercado (Baseline)
- **Melhor modelo**: XGBoost
- **Accuracy**: 0.5140
- **F1-Score**: 0.5278
- **ROC-AUC**: 0.5099
- **Interpretação**: Ligeiramente melhor que aleatório, consistente com a hipótese de mercados eficientes para horizontes curtos.

### Modelo B: Apenas Notícias
- **Melhor modelo**: (todos equivalentes)
- **Accuracy**: 0.5022
- **F1-Score**: 0.6217
- **ROC-AUC**: 0.4799
- **Interpretação**: Amostra insuficiente (5 registros) para treino robusto. Modelos convergiram para estratégia de classe majoritária.

### Modelo C: Mercado + Notícias (Combinado)
- **Melhor modelo**: XGBoost
- **Accuracy**: 0.5140
- **F1-Score**: 0.5278
- **ROC-AUC**: 0.5099
- **Interpretação**: Performance idêntica ao Modelo A, indicando que as features de notícias não agregaram valor preditivo adicional nesta amostra.

## Implicações Metodológicas

1. **Poder estatístico limitado**: Com apenas 5 amostras de notícias, não há poder suficiente para detectar efeitos pequenos ou moderados.

2. **Validação temporal**: O TimeSeriesSplit com 5 folds resultou em folds com 0-1 amostras de notícias cada, tornando as métricas instáveis.

3. **Não rejeição da hipótese nula**: Os resultados não permitem rejeitar a hipótese nula de que "notícias não têm efeito preditivo". Isso NÃO significa que a hipótese é falsa, apenas que a amostra é insuficiente para testá-la.

4. **Baseline robusto**: O Modelo A (apenas mercado) funciona como referência sólida para comparação futura.

## Recomendações para Produção

### Curto Prazo
- Coletar notícias continuamente por pelo menos 3-6 meses
- Re-treinar modelos quando houver >100 dias-ativos com notícias
- Validar em diferentes regimes de mercado (alta, baixa, lateral)

### Longo Prazo
- Expandir fontes de notícias (APIs pagas, se necessário)
- Implementar fine-tuning do modelo de sentimento com dados rotulados manualmente
- Testar horizontes temporais diferentes (1 dia, 5 dias, 10 dias)

## Aviso Legal

⚠️ **Este sistema é experimental e destinado a fins de pesquisa.**

Os resultados apresentados:
- NÃO constituem recomendação de investimento
- NÃO garantem retornos futuros
- NÃO devem ser usados como única base para decisões financeiras

O usuário é responsável por suas próprias decisões de investimento e deve consultar um profissional financeiro qualificado.

## Reprodutibilidade

Este experimento pode ser reproduzido executando:

```bash
# 1. Configurar ambiente
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Inicializar banco
python -m app.main

# 3. Coletar notícias
python -m app.scripts.force_news_collection

# 4. Atualizar mercado
python -m app.scripts.run_market_pipeline

# 5. Reconstruir features
python -m app.scripts.rebuild_features_only

# 6. Treinar modelos
python -m app.scripts.run_ml_experiment

# 7. Ver resultados
python -m app.scripts.report_ml_results