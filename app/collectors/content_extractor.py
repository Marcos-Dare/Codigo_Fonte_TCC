# app/collectors/content_extractor.py
import requests
import trafilatura
import hashlib
from app.utils.logger import logger

def extract_article(url: str) -> dict | None:
    """
    Baixa o HTML da URL simulando um navegador e extrai o texto principal.
    """
    # Headers de um navegador real para evitar bloqueios simples de User-Agent
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
    }
    
    try:
        # 1. Baixa o HTML
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        # 2. Extrai o texto limpo (agora sem o parâmetro output_format problemático)
        text = trafilatura.extract(
            response.text,
            include_comments=False,
            include_tables=True,
            no_fallback=False,
            include_links=False,
            include_images=False
        )
        
        # 3. Validação de tamanho mínimo (filtra paywalls e páginas de erro)
        if not text or len(text.strip()) < 200:
            logger.warning(f"Conteúdo vazio, muito curto ou paywall em {url}")
            return None
            
        # 4. Hash para deduplicação
        content_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
        
        return {
            "url": url,
            "text": text,
            "content_hash": content_hash
        }
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Erro de rede/bloqueio ao acessar {url}: {e}")
        return None
    except Exception as e:
        logger.error(f"Erro inesperado ao extrair conteúdo de {url}: {e}")
        return None