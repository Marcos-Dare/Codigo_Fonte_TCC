# Previsão de Ativos da B3 com LSTM Híbrida e Variáveis Exógenas

Repositório com código-fonte e dados do estudo:
**"Modelagem Preditiva Híbrida para Ativos Financeiros na B3: Da Filtragem por Atenção de Mercado à Integração de Mudanças Políticas e Marcos Globais"**

## 📋 Descrição

Este repositório reproduz os experimentos de um estudo quasi-experimental que investiga o impacto da integração de variáveis exógenas (eventos políticos e marcos globais com polaridade quantificada por DistilBERT) na robustez preditiva de redes LSTM para previsão de ativos da B3 em regimes de volatilidade.

### Principais achados

- Na média global de 3 anos (set/2021 - ago/2024), o benchmark ARIMA supera as redes neurais.
- Nas janelas turbulentas, a arquitetura híbrida M1v2 reduz o erro de previsão em **32% para PETR4** e **18% para BBDC4**.
- O ganho é **condicional ao ativo**: ITUB4, VALE3 e BBSE3 não se beneficiam, sugerindo que o catálogo não captura adequadamente os fatores setoriais desses ativos.

## 🏗️ Estrutura
