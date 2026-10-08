# app/entities/asset_registry.py
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database.models import Asset, AssetAlias
import re
from app.utils.logger import logger

class AssetRegistry:
    def __init__(self, session: Session):
        self.assets = {}
        self.alias_to_asset_id = {}
        self.alias_info = {}  # Armazena info dos aliases
        self.ticker_regex = None
        self._load_data(session)
        
    def _load_data(self, session: Session):
        logger.info("Carregando dicionário de ativos e aliases...")
        aliases = session.execute(select(AssetAlias)).scalars().all()
        assets = session.execute(select(Asset)).scalars().all()
        
        for asset in assets:
            self.assets[asset.id] = asset
            
        tickers = []
        for alias in aliases:
            self.alias_to_asset_id[alias.normalized_alias] = alias.asset_id
            # ✅ CORRETO: usa self.alias_info
            self.alias_info[alias.normalized_alias] = {
                "alias_type": alias.alias_type,
                "length": len(alias.alias),
                "original": alias.alias
            }
            if alias.alias_type == "ticker":
                tickers.append(alias.alias)
                
        if tickers:
            tickers.sort(key=len, reverse=True)
            pattern = r'\b(' + '|'.join(re.escape(t) for t in tickers) + r')\b'
            self.ticker_regex = re.compile(pattern, re.IGNORECASE)
            
    def find_in_text(self, text: str, title: str) -> list[dict]:
        """
        Identifica ativos mencionados no texto/título.
        
        REGRAS PARA EVITAR FALSOS POSITIVOS:
        1. Ticker explícito: sempre aceita (alta confiança)
        2. Nome no título: aceita (alta confiança)
        3. Alias longo (>= 8 chars) no texto: aceita
        4. Alias curto (< 5 chars) no texto: REJEITA (evita "BB", "CSN" soltos)
        """
        found_assets = {}
        text_lower = text.lower()
        title_lower = title.lower()
        
        # 1. Busca por Tickers (ALTA CONFIANÇA - sempre aceita)
        if self.ticker_regex:
            for match in self.ticker_regex.finditer(text):
                ticker = match.group(1).upper()
                asset_id = self.alias_to_asset_id.get(ticker.lower())
                if asset_id:
                    is_title = ticker.lower() in title_lower
                    found_assets[asset_id] = {
                        "asset_id": asset_id,
                        "match_type": "ticker",
                        "match_score": 1.0,
                        "is_title_mention": is_title,
                        "is_direct_mention": True
                    }
        
        # 2. Busca por Aliases (com regras rigorosas)
        for alias_norm, asset_id in self.alias_to_asset_id.items():
            if asset_id in found_assets:
                continue
            
            # ✅ CORREÇÃO: usa self.alias_info em vez de session_alias_cache
            info = self.alias_info.get(alias_norm, {})
            alias_type = info.get("alias_type", "")
            alias_length = info.get("length", len(alias_norm))
            
            is_in_title = alias_norm in title_lower
            is_in_text = alias_norm in text_lower
            
            # REGRAS DE FILTRO RIGOROSAS:
            
            # Regra A: Alias muito curto (< 5 chars) só é aceito se estiver no título
            # Evita matches acidentais com palavras comuns (ex: "rio", "sul")
            if alias_length < 5 and not is_in_title:
                continue
            
            # Regra B: Alias tipo 'name' no texto precisa ser longo (>= 8 chars)
            # ou estar no título. Evita "Petrobras" em contextos genéricos.
            if alias_type == "name" and not is_in_title and alias_length < 8:
                continue
            
            # Regra C: Alias tipo 'legal' (razão social) precisa estar no título
            # Razões sociais são longas demais para match acidental
            if alias_type == "legal" and not is_in_title:
                continue
            
            if is_in_text:
                # Calcula score baseado em onde apareceu
                if is_in_title:
                    score = 0.9
                elif alias_length >= 10:
                    score = 0.75  # Nomes longos são muito específicos
                elif alias_length >= 8:
                    score = 0.6
                else:
                    score = 0.4
                
                found_assets[asset_id] = {
                    "asset_id": asset_id,
                    "match_type": "alias",
                    "match_score": score,
                    "is_title_mention": is_in_title,
                    "is_direct_mention": is_in_title or alias_length >= 8
                }
                
        return list(found_assets.values())