# tests/unit/test_phase3.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
from app.database.connection import engine, SessionLocal, init_db
from app.database.models import Base
from app.database.seed import seed_initial_data
from app.entities.asset_registry import AssetRegistry

@pytest.fixture(scope="module")
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    seed_initial_data(session)
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)

def test_asset_registry_ticker_match(setup_test_db):
    session = setup_test_db
    registry = AssetRegistry(session)
    
    text = "As ações da PETR4 subiram hoje com a alta do petróleo."
    title = "Petrobras em alta"
    
    matches = registry.find_in_text(text, title)
    assert len(matches) >= 1
    
    petr_match = next((m for m in matches if registry.assets[m['asset_id']].ticker == 'PETR4'), None)
    assert petr_match is not None
    assert petr_match['match_type'] == 'ticker'
    assert petr_match['match_score'] == 1.0

def test_asset_registry_alias_match(setup_test_db):
    session = setup_test_db
    registry = AssetRegistry(session)
    
    # Texto sem ticker, apenas o nome
    text = "O lucro do Banco do Brasil surpreendeu os analistas."
    title = "Resultados bancários"
    
    matches = registry.find_in_text(text, title)
    bb_match = next((m for m in matches if registry.assets[m['asset_id']].ticker == 'BBAS3'), None)
    
    assert bb_match is not None
    assert bb_match['match_type'] == 'alias'
    assert bb_match['match_score'] > 0.5