# setup_project.py
import os

def create_structure():
    directories = [
        "app/config", "app/collectors", "app/preprocessing", "app/entities",
        "app/nlp", "app/sentiment", "app/scoring", "app/market", "app/features",
        "app/models", "app/backtesting", "app/database", "app/scheduler",
        "app/dashboard/pages", "app/dashboard/components", "app/dashboard/utils",
        "app/utils", "data/raw", "data/processed", "data/labeled", "data/models",
        "data/cache", "tests/unit", "tests/integration", "tests/leakage", "notebooks"
    ]
    
    for d in directories:
        os.makedirs(d, exist_ok=True)
        # Cria __init__.py em diretórios de código python
        if d.startswith("app") or d.startswith("tests"):
            init_file = os.path.join(d, "__init__.py")
            if not os.path.exists(init_file):
                open(init_file, "w", encoding="utf-8").close()
                
    print("Estrutura de diretórios criada com sucesso.")

if __name__ == "__main__":
    create_structure()