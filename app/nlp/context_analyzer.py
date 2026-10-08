# app/nlp/context_analyzer.py
from app.config.financial_terms import MACRO_KEYWORDS, SECTOR_KEYWORDS, TOPIC_KEYWORDS
from app.utils.logger import logger

class ContextAnalyzer:
    def analyze(self, text: str, title: str, assets_found: list[dict]) -> dict:
        """
        Analisa o texto para determinar escopo e tópicos.
        """
        text_lower = (title + " " + text).lower()
        
        # 1. Detecção de Tópicos
        topic_scores = {}
        for topic, keywords in TOPIC_KEYWORDS.items():
            # Conta ocorrências de palavras-chave
            count = sum(text_lower.count(kw) for kw in keywords)
            if count > 0:
                # Score simples baseado na frequência relativa ao número de keywords
                topic_scores[topic] = round(min(1.0, count / 3.0), 3)
        
        # 2. Detecção de Escopo
        macro_score = sum(text_lower.count(kw) for kw in MACRO_KEYWORDS)
        
        sector_scores = {}
        for sector, keywords in SECTOR_KEYWORDS.items():
            score = sum(text_lower.count(kw) for kw in keywords)
            if score > 0:
                sector_scores[sector] = score
                
        max_sector_score = max(sector_scores.values()) if sector_scores else 0
        
        # Lógica de Decisão
        has_asset = len(assets_found) > 0
        
        if has_asset:
            # Se encontrou ativo, verifica se o título foca no ativo ou em macro
            title_lower = title.lower()
            asset_in_title = any(a['is_title_mention'] for a in assets_found)
            
            # Se o título é puramente macro (ex: "Dólar fecha em alta"), rebaixa o escopo
            if any(kw in title_lower for kw in MACRO_KEYWORDS) and not asset_in_title:
                scope = "MACRO"
            else:
                scope = "ASSET_SPECIFIC"
        elif macro_score > max_sector_score:
            scope = "MACRO"
        elif max_sector_score > 0:
            scope = "SECTOR"
        else:
            scope = "OTHER"
            
        return {
            "scope": scope,
            "topics": topic_scores
        }