# tests/unit/test_phase1.py
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

import pytest
from sqlalchemy import select
from app.database.connection import engine, SessionLocal, init_db
from app.database.models import Base, Asset, Source, AssetAlias
from app.database.seed import seed_initial_data

@pytest.fixture(scope="module")
def setup_test_db():
    # Usa um banco em memória para testes rápidos
    test_engine = engine
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    
    session = SessionLocal()
    seed_initial_data(session)
    yield session
    session.close()
    Base.metadata.drop_all(bind=test_engine)

def test_database_creation(setup_test_db):
    session = setup_test_db
    # Verifica se há ativos inseridos
    assets = session.execute(select(Asset)).scalars().all()
    assert len(assets) == 15, "Deve haver exatamente 15 ativos blue chips cadastrados."

def test_aliases_creation(setup_test_db):
    session = setup_test_db
    # Verifica se a Petrobras possui aliases
    petr4 = session.execute(select(Asset).where(Asset.ticker == "PETR4")).scalar_one()
    aliases = session.execute(select(AssetAlias).where(AssetAlias.asset_id == petr4.id)).scalars().all()
    
    assert len(aliases) > 1, "Petr4 deve possuir múltiplos aliases."
    alias_texts = [a.normalized_alias for a in aliases]
    assert "petrobras" in alias_texts, "O alias 'Petrobras' deve estar normalizado e presente."

def test_sources_creation(setup_test_db):
    session = setup_test_db
    sources = session.execute(select(Source)).scalars().all()
    assert len(sources) == 7, "Deve haver 7 fontes de notícias cadastradas."
    
    valor = session.execute(select(Source).where(Source.name == "Valor Econômico")).scalar_one()
    assert valor.source_weight == 1.2, "O peso da fonte Valor Econômico deve ser 1.2 conforme seed."