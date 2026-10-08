# tests/unit/test_phase7.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
import pandas as pd
import numpy as np
from datetime import datetime
from app.market.features import calculate_returns, calculate_future_returns

@pytest.fixture
def sample_market_data():
    """Cria dados de mercado sintéticos para teste."""
    dates = pd.date_range(start="2024-01-01", periods=50, freq="B")  # dias úteis
    np.random.seed(42)
    
    close_prices = 100 * np.cumprod(1 + np.random.normal(0, 0.02, 50))
    
    df = pd.DataFrame({
        "date": dates,
        "open": close_prices * (1 + np.random.normal(0, 0.005, 50)),
        "high": close_prices * (1 + np.abs(np.random.normal(0, 0.01, 50))),
        "low": close_prices * (1 - np.abs(np.random.normal(0, 0.01, 50))),
        "close": close_prices,
        "adj_close": close_prices,
        "volume": np.random.randint(100000, 1000000, 50),
        "ticker": "TEST4"
    })
    
    return df

def test_calculate_returns(sample_market_data):
    result = calculate_returns(sample_market_data)
    
    # Verifica que as colunas foram criadas
    assert "return_1d" in result.columns
    assert "return_3d" in result.columns
    assert "return_5d" in result.columns
    assert "volatility_21d" in result.columns
    assert "volume_zscore" in result.columns
    
    # Verifica que não há NaNs após o preenchimento
    assert not result["return_1d"].isna().any()
    assert not result["volatility_21d"].isna().any()

def test_calculate_future_returns(sample_market_data):
    result = calculate_future_returns(sample_market_data, horizons=[1, 3, 5])
    
    # Verifica que as colunas futuras foram criadas
    assert "future_return_1d" in result.columns
    assert "future_direction_1d" in result.columns
    assert "future_return_3d" in result.columns
    assert "future_return_5d" in result.columns
    
    # Os últimos registros devem ter NaN nos retornos futuros (não há futuro)
    assert pd.isna(result["future_return_1d"].iloc[-1])
    assert pd.isna(result["future_return_5d"].iloc[-1])

def test_future_returns_no_lookahead(sample_market_data):
    """
    Teste CRÍTICO: garante que retornos futuros NÃO vazam para features.
    
    O retorno futuro de t deve usar o close de t+h, não de t.
    """
    result = calculate_future_returns(sample_market_data, horizons=[1])
    
    # Para a linha 0, future_return_1d deve ser close[1]/close[0] - 1
    expected = result["close"].iloc[1] / result["close"].iloc[0] - 1
    actual = result["future_return_1d"].iloc[0]
    
    assert abs(expected - actual) < 1e-10, "Retorno futuro calculado incorretamente"

def test_returns_direction(sample_market_data):
    """Verifica que a direção futura é binária (0 ou 1)."""
    result = calculate_future_returns(sample_market_data, horizons=[1])
    
    valid_directions = result["future_direction_1d"].dropna()
    assert set(valid_directions.unique()).issubset({0, 1})