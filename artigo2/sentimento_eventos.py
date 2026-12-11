# artigo2/sentimento_eventos.py
"""
Polaridade (sentimento) de cada evento do catálogo, calculada com o MESMO
Transformer multilíngue validado no pipeline de sentimento do projeto
(app.sentiment.sentiment_runner). Resultados cacheados em JSON.
"""
import json
from artigo2 import config
from artigo2.eventos import EVENTOS

CACHE = config.DIR_CACHE / "eventos_sentimento.json"


def polaridade_eventos(usar_cache: bool = True) -> dict:
    """Retorna {\"data|categoria\": {polaridade, label}} para todos os eventos."""
    if usar_cache and CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))

    from app.sentiment.sentiment_runner import SentimentRunner
    runner = SentimentRunner()

    out = {}
    for data, categoria, _intensidade, descricao in EVENTOS:
        res = runner.analyze(descricao)
        out[f"{data}|{categoria}"] = {
            "polaridade": float(res["sentiment_score"]) if res else 0.0,
            "label": res["label"] if res else "NEUTRO",
        }

    CACHE.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out