from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    app_name: str = "PMP-Agent"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./pmp_agent.db"
    data_dir: Path = Path("../data")
    dicom_dir: Path = Path("../data/dicom")
    models_dir: Path = Path("../models")
    grading_model_path: Path = Path("../models/grading_model.joblib")

    model_config = {"env_file": ".env", "protected_namespaces": ("settings_",)}


settings = Settings()

# Ensure directories exist
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.dicom_dir.mkdir(parents=True, exist_ok=True)
settings.models_dir.mkdir(parents=True, exist_ok=True)
