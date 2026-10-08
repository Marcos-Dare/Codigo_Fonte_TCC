# Sistema de Análise de Sentimento Financeiro e Impacto de Notícias na B3

Sistema projetado para investigar empiricamente a relação entre o sentimento de notícias financeiras brasileiras e o comportamento subsequente de ações da B3.

## Fase 1: Arquitetura e Banco de Dados

Esta fase estabelece a fundação do projeto: estrutura de diretórios, configurações, logs e o modelo de banco de dados relacional (SQLite para desenvolvimento, migrável para PostgreSQL).

### Requisitos
- Python 3.10+
- pip

### Instalação e Execução

1. Crie um ambiente virtual e ative-o:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows