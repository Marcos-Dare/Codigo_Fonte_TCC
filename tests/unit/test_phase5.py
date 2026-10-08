# tests/unit/test_phase5.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
from app.sentiment.sentiment_runner import SentimentRunner

@pytest.fixture(scope="module")
def runner():
    return SentimentRunner(model_name="distilbert_multilingual_sentiment")

def test_sentiment_returns_valid_structure(runner):
    text = "A empresa teve um lucro recorde e aprovou dividendos."
    result = runner.analyze(text)
    assert result is not None
    assert result['label'] in ["POSITIVO", "NEGATIVO", "NEUTRO"]
    assert -1.0 <= result['sentiment_score'] <= 1.0
    assert 0.0 <= result['confidence_score'] <= 1.0
    assert abs(result['prob_positive'] + result['prob_neutral'] + result['prob_negative'] - 1.0) < 0.01

def test_sentiment_negative_text(runner):
    text = "A companhia reportou prejuízo bilionário e aumento preocupante da dívida."
    result = runner.analyze(text)
    assert result is not None
    # O score deve ser negativo ou no máximo neutro
    assert result['sentiment_score'] <= 0.1

def test_sentiment_empty_text(runner):
    result = runner.analyze("")
    assert result is None

def test_sentiment_short_text(runner):
    result = runner.analyze("oi")
    assert result is None