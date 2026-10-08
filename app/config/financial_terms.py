# app/config/financial_terms.py

MACRO_KEYWORDS = [
    "selic", "copom", "ipca", "inflação", "juros", "dólar", "real", "câmbio",
    "pib", "fiscal", "governo", "banco central", "mercado", "ibovespa", "bolsa",
    "investidores", "economia brasileira", "recessão", "superávit", "déficit"
]

SECTOR_KEYWORDS = {
    "Financeiro": ["bancos", "crédito", "inadimplência", "seguros", "fintech", "cartão de crédito", "spread bancário"],
    "Petróleo e Gás": ["petróleo", "brent", "wti", "combustíveis", "refinarias", "gás natural", "anp"],
    "Mineração": ["minério de ferro", "mineração", "alumínio", "cobre", "níquel", "litio"],
    "Varejo": ["varejo", "consumo", "supermercados", "e-commerce", "shopping", "black friday"],
    "Energia Elétrica": ["energia elétrica", "geração", "distribuição", "chuvas", "reservatórios", "tarifa"],
    "Siderurgia": ["aço", "siderurgia", "gusa", "laminação", "placas"],
    "Alimentos": ["frigoríficos", "proteína", "carne", "soja", "milho", "agronegócio"],
}

TOPIC_KEYWORDS = {
    "RESULTADO_FINANCEIRO": ["lucro", "prejuízo", "receita", "ebitda", "margem", "balanço", "resultado trimestral", "lucro líquido"],
    "DIVIDENDOS": ["dividendos", "jcp", "juros sobre capital", "proventos", "remuneração aos acionistas", "payout", "data com"],
    "MACROECONOMIA": ["selic", "copom", "ipca", "inflação", "juros", "dólar", "pib", "fiscal", "cenário macroeconômico"],
    "M&A": ["fusão", "aquisição", "compra", "venda de ativos", "incorporação", "opa", "oferta pública"],
    "REGULAÇÃO": ["cvm", "regulação", "licitação", "concessão", "privatização", "leilão", "multa", "processo"],
    "GUIDANCE": ["guidance", "projeção", "estimativa", "meta", "expectativa de crescimento"],
    "ENDIVIDAMENTO": ["dívida", "alavancagem", "dívida líquida", "rating", "agência de risco", "debêntures"],
}