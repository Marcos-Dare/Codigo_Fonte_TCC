# 📋 Guia de Comandos — Sistema de Análise de Sentimento B3

Este documento lista **todos os comandos do projeto**, organizados por categoria,
com a explicação do que cada um faz. Use-o como referência diária e como
documentação de reprodutibilidade.

> ⚠️ **Regra de ouro:** antes de qualquer comando, ative o ambiente virtual:
> ```bash
> source venv/bin/activate
> ```

---

## 1. Setup Inicial (roda apenas 1 vez)

Comandos executados na primeira instalação do projeto.

| Comando | O que faz |
|---------|-----------|
| `python setup_project.py` | Cria toda a estrutura de pastas (`app/`, `data/`, `tests/`, etc.) e os arquivos `__init__.py` |
| `python -m venv venv` | Cria o ambiente virtual isolado |
| `source venv/bin/activate` | Ativa o ambiente virtual (Linux/Mac) |
| `venv\Scripts\activate` | Ativa o ambiente virtual (Windows) |
| `pip install --upgrade pip` | Atualiza o gerenciador de pacotes |
| `pip install -r requirements.txt` | Instala todas as dependências (SQLAlchemy, transformers, torch, streamlit, etc.) |
| `cp .env.example .env` | Cria o arquivo de configurações locais a partir do template |
| `python -m app.main` | **Primeira execução:** cria o banco SQLite, popula ativos/fontes (seed) e faz a primeira coleta de notícias |

---

## 2. Rotina Diária (segunda a sexta, após 17h)

Comandos que devem rodar **todo dia útil** para acumular dados.
**Nenhum deles apaga dados anteriores** — todos pulam duplicatas.

| Ordem | Comando | O que faz |
|-------|---------|-----------|
| 1 | `python -m app.main` | Coleta notícias dos últimos 7 dias, identifica ativos, classifica sentimento (Transformer), calcula scores de impacto. Pula URLs já existentes. |
| 2 | `python -m app.scripts.run_market_pipeline` | Baixa/atualiza preços OHLCV dos 15 ativos via yfinance. Pula datas já existentes. |
| 3 | `python -m app.scripts.rebuild_features_only` | Reconstrói a feature store (tabela `features_daily`) unindo notícias + mercado. **Não apaga notícias nem preços.** |

### Atalho (tudo em uma linha)
```bash
source venv/bin/activate && python -m app.main && python -m app.scripts.run_market_pipeline && python -m app.scripts.rebuild_features_only
```

### Por que após 17h?
O pregão da B3 fecha às 17h. A maioria dos fatos relevantes e balanços sai
**após o fechamento**, então rodar às 19h captura o dia completo.

---

## 3. Diagnóstico e Verificação

Comandos para inspecionar o estado do sistema **sem modificar nada**.

| Comando | O que faz |
|---------|-----------|
| `python -m app.scripts.diagnose_pipeline` | Relatório completo: quantas notícias, vínculos, sentimentos, scores e se as datas das notícias estão dentro do range da feature store |
| `python -m app.scripts.verify_features` | Verifica diretamente a tabela `features_daily`: quantos registros existem e quantos têm notícias |
| `python -m app.scripts.query_db` | Relatório por ativo (menções), tópicos, scores de impacto e top notícias |
| `python -m app.scripts.debug_merge` | Debug detalhado do merge notícias+mercado (mostra onde o join falha, se falhar) |

---

## 4. Coleta Extra / Recuperação

| Comando | O que faz |
|---------|-----------|
| `python -m app.scripts.force_news_collection` | Coleta com janela de **30 dias** (em vez de 7). Útil para recuperar lacunas se você ficar vários dias sem rodar a rotina diária |

---

## 5. Machine Learning

| Comando | O que faz |
|---------|-----------|
| `python -m app.scripts.run_sentiment_benchmark` | Compara os 3 modelos de sentimento (DistilBERT multilíngue, TabularisAI, BERT-PT) no dataset rotulado e mostra acurácia de cada um |
| `python -m app.scripts.run_ml_experiment` | Treina os 27 modelos (3 feature sets × 3 algoritmos) com validação temporal (TimeSeriesSplit) e salva métricas no banco |
| `python -m app.scripts.report_ml_results` | Relatório comparativo: acurácia, F1, ROC-AUC de cada modelo, e a análise A vs B vs C |

> 💡 **Quando retreinar?** Só vale a pena rodar `run_ml_experiment` novamente quando
> você tiver **100+ dias com notícias** acumulados. Antes disso, a amostra é pequena demais.

---

## 6. Dashboard

| Comando | O que faz |
|---------|-----------|
| `streamlit run streamlit_app.py` | Abre o dashboard interativo em `http://localhost:8501` com 4 páginas (Dashboard, Notícias, Ativo, ML) |

---

## 7. Testes

| Comando | O que faz |
|---------|-----------|
| `pytest tests/unit/test_phase1.py -v` | Testes da Fase 1 (banco, seed, aliases) |
| `pytest tests/unit/test_phase3.py -v` | Testes da Fase 3 (identificação de ativos) |
| `pytest tests/unit/test_phase5.py -v` | Testes da Fase 5 (sentimento) |
| `pytest tests/unit/test_phase6.py -v` | Testes da Fase 6 (scores de impacto) |
| `pytest tests/unit/test_phase7.py -v` | Testes da Fase 7 (mercado, anti-lookahead) |
| `pytest tests/unit/test_phase8.py -v` | Testes da Fase 8 (feature store, targets) |
| `pytest tests/ -v` | **Todos os testes de uma vez** |

---

## 8. Git (versionamento)

| Comando | O que faz |
|---------|-----------|
| `git status` | Mostra o que mudou e o que será commitado |
| `git add .` | Adiciona todas as mudanças (respeitando o `.gitignore`) |
| `git commit -m "mensagem"` | Cria um commit com as mudanças |
| `git push` | Envia os commits para o GitHub |
| `git rm -r --cached .` | Limpa o cache do Git **sem apagar arquivos locais** (use se commitou algo errado) |

---

## 9. 🚫 COMANDOS PERIGOSOS (use com extremo cuidado)

| Comando | O que faz | Quando usar |
|---------|-----------|-------------|
| `python -m app.scripts.rebuild_all` | **APAGA TODAS as notícias** e reconstrói tudo do zero | **NUNCA no dia a dia.** Apenas em emergências de corrupção de dados |
| `rm data/finance_sentiment.db` | **Apaga o banco de dados inteiro** (notícias, preços, scores) | Apenas se quiser recomeçar do zero absoluto |
| `git push --force` | Sobrescreve o histórico remoto | Quase nunca |

---

## 10. Fluxo de Dados (resumo visual)

```text
RSS das fontes
     ↓  (app.main)
Notícias brutas → Identificação de ativos → Sentimento (Transformer) → Scores
     ↓  (run_market_pipeline)
Preços OHLCV (yfinance)
     ↓  (rebuild_features_only)
Feature Store (notícias + mercado + targets)
     ↓  (run_ml_experiment)
Modelos A / B / C → Métricas → Dashboard
```

---

## 11. Troubleshooting Rápido

| Problema | Solução |
|----------|---------|
| `ModuleNotFoundError` | Ative o venv: `source venv/bin/activate` e rode `pip install -r requirements.txt` |
| Dashboard não mostra páginas | Confirme que a pasta `pages/` está na **raiz** e que o arquivo principal se chama `streamlit_app.py` (não `app.py`) |
| `Registros c/ notícias: 0` | Rode `python -m app.scripts.rebuild_features_only` e depois `verify_features` |
| Erro de timezone (tz-naive vs tz-aware) | Já corrigido via `app/utils/time_utils.py`; se reaparecer, verifique se está usando `to_naive_datetime()` |
| Modelo de sentimento não carrega | Verifique conexão com a internet (o modelo baixa do Hugging Face na 1ª vez) |
| Cron não rodou | O computador precisa estar **ligado** no horário agendado |

---

## 12. Estrutura de Pastas (resumo)

```text
b3_sentiment_system/
├── streamlit_app.py        ← entrada do dashboard
├── pages/                  ← 4 páginas do Streamlit
├── app/                    ← código principal (coletores, NLP, scoring, ML)
│   ├── collectors/         ← coleta de notícias
│   ├── entities/           ← identificação de ativos
│   ├── sentiment/          ← modelos Transformer
│   ├── scoring/            ← relevância, recência, impacto
│   ├── features/           ← feature store
│   ├── models/             ← treinamento ML
│   └── scripts/            ← scripts executáveis (pipelines, relatórios)
├── data/                   ← banco, logs, modelos (NÃO versionado)
├── docs/                   ← documentação (este arquivo)
├── tests/                  ← testes unitários
├── requirements.txt
├── .env.example
└── README.md
```

---

**Última atualização:** 2026-10-08
**Versão do projeto:** Fases 1–10 concluídas