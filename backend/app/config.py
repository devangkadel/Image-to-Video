from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
QUALITIES: dict[str, tuple[int, int]] = {
    "480p": (854, 480),
    "720p": (1280, 720),
    "1080p": (1920, 1080),
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="IMG2VID_")

    storage_dir: Path = BACKEND_DIR.parent / "storage"
    database_url: str = f"sqlite:///{BACKEND_DIR.parent / 'storage' / 'app.db'}"
    max_files: int = 10
    max_file_mb: int = 10
    fps: int = 24
    scene_seconds: float = 3.0
    fade_seconds: float = 0.5
    workers: int = 2
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    # Preferred encoder order is fixed in pipeline.encoder; this only allows forcing the fallback.
    force_webm: bool = False


def get_settings() -> Settings:
    return Settings()
