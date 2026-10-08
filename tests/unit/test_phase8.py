# tests/unit/test_phase8.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
import pandas as pd
import numpy as np
from app.features.target_builder import build_targets

@pytest.fixture
def sample_price_data():
    """Dados de preço sintéticos para 2 ativos."""
    dates = pd.date_range(start="2024-01-01", periods=30, freq="B")
    
    data = []
    for ticker in ["TEST3", "TEST4"]:
        np.random.seed(hash(ticker) % 1000)
        close = 100 * np.cumprod(1 + np.random.normal(0, 0.02, 30))
        for i, date in enumerate(dates):
            data.append({
                "ticker": ticker,
                "date": date,
                "close": close[i],
                "volume": np.random.randint(100000, 1000000)
            })
    
    return pd.DataFrame(data)

def test_build_targets_creates_columns(sample_price_data):
    result = build_targets(sample_price_data, horizons=[1, 3, 5])
    
    assert "target_return_1d" in result.columns
    assert "target_direction_1d" in result.columns
    assert "target_return_3d" in result.columns
    assert "target_return_5d" in result.columns

def test_no_lookahead_in_targets(sample_price_data):
    """
    TESTE CRÍTICO: Verifica que o target do dia T
    usa APENAS o close do dia T+h (futuro).
    """
    result = build_targets(sample_price_data, horizons=[1])
    
    # Filtra um ativo específico
    asset_data = result[result["ticker"] == "TEST3"].reset_index(drop=True)
    
    # Para o dia 0, o target deve ser close[1]/close[0] - 1
    expected_return = asset_data["close"].iloc[1] / asset_data["close"].iloc[0] - 1
    actual_return = asset_data["target_return_1d"].iloc[0]
    
    assert abs(expected_return - actual_return) < 1e-10

def test_last_days_have_nan_targets(sample_price_data):
    """Últimos dias não devem ter target (não há futuro)."""
    result = build_targets(sample_price_data, horizons=[5])
    
    asset_data = result[result["ticker"] == "TEST3"]
    
    # Últimos 5 dias devem ter NaN no target de 5 dias
    last_5 = asset_data.tail(5)
    assert last_5["target_return_5d"].isna().all()

def test_direction_is_binary(sample_price_data):
    """Direção futura deve ser 0 ou 1 (ou NaN)."""
    result = build_targets(sample_price_data, horizons=[1])
    
    valid_directions = result["target_direction_1d"].dropna()
    assert set(valid_directions.unique()).issubset({0.0, 1.0})