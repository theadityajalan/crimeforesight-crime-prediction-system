from pathlib import Path
import os


BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "crime-intelligence-dev-key")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{BASE_DIR / 'data' / 'crime_intelligence.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DATA_DIR = BASE_DIR / "data"
    ARTIFACT_DIR = BASE_DIR / "artifacts"
    DATASET_PATH = DATA_DIR / "crime_records.csv"
    LOG_PATH = BASE_DIR / "logs" / "app.log"
    RECORD_COUNT = int(os.environ.get("CRIME_RECORD_COUNT", "100000"))
    RANDOM_SEED = int(os.environ.get("CRIME_RANDOM_SEED", "42"))
    TRAINING_SAMPLE_SIZE = int(os.environ.get("TRAINING_SAMPLE_SIZE", "100000"))
