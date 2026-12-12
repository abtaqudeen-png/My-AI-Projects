
from pathlib import Path


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DASHBOARD_ROOT = PROJECT_ROOT / "dashboard"

# Data and model directories
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

# RAG knowledge base directories
KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "knowledge_base"
DOCUMENTS_DIR = KNOWLEDGE_BASE_DIR / "documents"
VECTOR_STORE_DIR = KNOWLEDGE_BASE_DIR / "vector_store"

# Dashboard assets and resources
ASSETS_DIR = DASHBOARD_ROOT / "assets"
LOCALES_DIR = DASHBOARD_ROOT / "locales"
STYLES_DIR = ASSETS_DIR / "styles"


def get_project_path(*parts: str) -> Path:
    """Return a path relative to the project root."""
    return PROJECT_ROOT.joinpath(*parts)


def get_dashboard_path(*parts: str) -> Path:
    """Return a path relative to the dashboard directory."""
    return DASHBOARD_ROOT.joinpath(*parts)
