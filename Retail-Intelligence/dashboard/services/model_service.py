from pathlib import Path
from typing import Any

from dashboard.utils.paths import MODELS_DIR


def get_model_status() -> dict[str, Any]:
    """
    Inspect model artifact availability without loading or modifying files.
    """

    if not MODELS_DIR.exists():
        return {
            "status": "not_configured",
            "message": "Models directory does not exist.",
            "artifact_count": 0,
            "artifacts": [],
        }

    artifacts = sorted(
        path.relative_to(MODELS_DIR).as_posix()
        for path in MODELS_DIR.rglob("*")
        if path.is_file()
    )

    if not artifacts:
        return {
            "status": "empty",
            "message": "No model artifacts were found.",
            "artifact_count": 0,
            "artifacts": [],
        }

    return {
        "status": "artifacts_found",
        "message": "Model files were found. Their formats and loading requirements have not been validated.",
        "artifact_count": len(artifacts),
        "artifacts": artifacts[:100],
    }


def get_model_directory() -> Path:
    """Return the configured models directory."""
    return MODELS_DIR
