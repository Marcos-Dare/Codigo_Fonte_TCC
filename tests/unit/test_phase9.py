# tests/unit/test_phase9.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
import numpy as np
import pandas as pd
from app.models.trainer import prepare_dataset

def test_prepare_dataset_handles_nan():
    """Verifica que prepare_dataset remove NaNs corretamente."""
    df = pd.DataFrame({
        "feature1": [1, 2, np.nan, 4, 5],
        "feature2": [1, 2, 3, 4, np.nan],
        "target_direction_1d": [1, 0, 1, 0, np.nan]
    })
    
    X, y, df_clean = prepare_dataset(df, ["feature1", "feature2"], "target_direction_1d")
    
    assert len(X) == 3  # Apenas linhas sem NaN
    assert len(y) == 3
    assert not np.isnan(X).any()
    assert not np.isnan(y).any()

def test_prepare_dataset_preserves_order():
    """Verifica que a ordem temporal é preservada."""
    df = pd.DataFrame({
        "feature1": [1, 2, 3, 4, 5],
        "target_direction_1d": [1, 0, 1, 0, 1]
    })
    
    X, y, df_clean = prepare_dataset(df, ["feature1"], "target_direction_1d")
    
    # Ordem deve ser preservada para validação temporal
    assert list(X[:, 0]) == [1, 2, 3, 4, 5]
    assert list(y) == [1, 0, 1, 0, 1]