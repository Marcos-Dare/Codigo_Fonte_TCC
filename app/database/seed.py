# app/database/seed.py
from sqlalchemy.orm import Session
from app.database.models import Asset, AssetAlias, Source
from app.utils.logger import logger
import unicodedata

def normalize_text(text: str) -> str:
    text = unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode('utf-8')
    return text.lower().strip()

def seed_initial_data(session: Session):
    logger.info("Iniciando seed do banco de dados...")
    
    # Fontes com URLs de RSS válidas e testadas
    sources_data = [
        {"name": "InfoMoney", "base_url": "https://www.infomoney.com.br", "rss_url": "https://www.infomoney.com.br/feed/", "collection_method": "rss", "source_weight": 1.0},
        {"name": "Money Times", "base_url": "https://www.moneytimes.com.br", "rss_url": "https://www.moneytimes.com.br/feed/", "collection_method": "rss", "source_weight": 1.0},
        {"name": "Valor Econômico", "base_url": "https://valor.globo.com", "rss_url": "https://valor.globo.com/rss/rss.xml", "collection_method": "rss", "source_weight": 1.2},
        {"name": "Exame", "base_url": "https://exame.com", "rss_url": "https://exame.com/feed/", "collection_method": "rss", "source_weight": 1.0},
        {"name": "Investing Brasil", "base_url": "https://br.investing.com", "rss_url": "https://br.investing.com/rss/news.rss", "collection_method": "rss", "source_weight": 0.9},
        # Fontes sem RSS fácil ou com bloqueio forte deixadas como scraping manual/futuro
        {"name": "B3", "base_url": "https://www.b3.com.br", "rss_url": None, "collection_method": "manual", "source_weight": 1.5},
        {"name": "ADVFN Brasil", "base_url": "https://br.advfn.com", "rss_url": None, "collection_method": "manual", "source_weight": 0.8},
    ]
    
    for src in sources_data:
        existing = session.query(Source).filter(Source.name == src["name"]).first()
        if not existing:
            session.add(Source(**src))
        else:
            # Atualiza URL do RSS se mudar
            if existing.rss_url != src["rss_url"]:
                existing.rss_url = src["rss_url"]
                session.add(existing)
            
    # Ativos (Mantém a lógica anterior, mas resumida para brevidade)
    assets_data = [
        {"ticker": "PETR4", "company_name": "Petrobras", "legal_name": "Petróleo Brasileiro S.A.", "sector": "Petróleo e Gás", "aliases": ["Petrobras", "PETR3", "PETR4.SA"]},
        {"ticker": "VALE3", "company_name": "Vale", "legal_name": "Vale S.A.", "sector": "Mineração", "aliases": ["Vale", "VALE3.SA"]},
        {"ticker": "ITUB4", "company_name": "Itaú Unibanco", "legal_name": "Banco Itaú Unibanco S.A.", "sector": "Financeiro", "aliases": ["Itaú", "ITUB4.SA"]},
        {"ticker": "BBDC4", "company_name": "Bradesco", "legal_name": "Banco Bradesco S.A.", "sector": "Financeiro", "aliases": ["Bradesco", "BBDC4.SA"]},
        {"ticker": "BBAS3", "company_name": "Banco do Brasil", "legal_name": "Banco do Brasil S.A.", "sector": "Financeiro", "aliases": ["Banco do Brasil", "BB", "BBAS3.SA"]},
        {"ticker": "ABEV3", "company_name": "Ambev", "legal_name": "Ambev S.A.", "sector": "Bens de Consumo", "aliases": ["Ambev", "ABEV3.SA"]},
        {"ticker": "WEGE3", "company_name": "WEG", "legal_name": "WEG S.A.", "sector": "Bens Industriais", "aliases": ["WEG", "WEGE3.SA"]},
        {"ticker": "RENT3", "company_name": "Localiza", "legal_name": "Localiza Rent a Car S.A.", "sector": "Serviços", "aliases": ["Localiza", "RENT3.SA"]},
        {"ticker": "ELET3", "company_name": "Eletrobras", "legal_name": "Centrais Elétricas Brasileiras S.A.", "sector": "Energia Elétrica", "aliases": ["Eletrobras", "ELET3.SA", "ELET6"]},
        {"ticker": "SUZB3", "company_name": "Suzano", "legal_name": "Suzano S.A.", "sector": "Papel e Celulose", "aliases": ["Suzano", "SUZB3.SA"]},
        {"ticker": "PRIO3", "company_name": "Prio", "legal_name": "Prio S.A.", "sector": "Petróleo e Gás", "aliases": ["Prio", "PetroRio", "PRIO3.SA"]},
        {"ticker": "BPAC11", "company_name": "BTG Pactual", "legal_name": "Banco BTG Pactual S.A.", "sector": "Financeiro", "aliases": ["BTG Pactual", "BPAC11.SA"]},
        {"ticker": "JBSS3", "company_name": "JBS", "legal_name": "JBS S.A.", "sector": "Alimentos", "aliases": ["JBS", "JBSS3.SA"]},
        {"ticker": "GGBR4", "company_name": "Gerdau", "legal_name": "Gerdau S.A.", "sector": "Siderurgia", "aliases": ["Gerdau", "GGBR4.SA"]},
        {"ticker": "CSNA3", "company_name": "CSN", "legal_name": "Companhia Siderúrgica Nacional", "sector": "Siderurgia", "aliases": ["CSN", "CSNA3.SA"]},
    ]
    
    for asset_data in assets_data:
        aliases = asset_data.pop("aliases")
        asset = session.query(Asset).filter(Asset.ticker == asset_data["ticker"]).first()
        
        if not asset:
            asset = Asset(**asset_data)
            session.add(asset)
            session.flush()
            session.add(AssetAlias(asset_id=asset.id, alias=asset_data["ticker"], alias_type="ticker", normalized_alias=normalize_text(asset_data["ticker"]), source="seed"))
            for alias in aliases:
                session.add(AssetAlias(asset_id=asset.id, alias=alias, alias_type="name", normalized_alias=normalize_text(alias), source="seed"))

    try:
        session.commit()
        logger.info("Seed concluído.")
    except Exception as e:
        session.rollback()
        logger.error(f"Erro no seed: {e}")
        raise