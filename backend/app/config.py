from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    database_url: str = Field(
        default="postgresql+psycopg://fpds:fpds_dev_password@localhost:5432/fpds"
    )

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    storage_dir: Path = Path("./storage")

    device: str = "cuda"
    yolo_model: str = "yolov8x.pt"
    yolo_conf_threshold: float = 0.4
    yolo_tracker: str = "botsort.yaml"
    insightface_model: str = "buffalo_l"
    reid_model: str = "osnet_ain_x1_0"
    reid_weights: str = ""

    face_match_threshold: float = 0.55
    body_match_threshold: float = 0.75
    body_match_recent_minutes: int = 10
    embed_every_n_frames: int = 15
    min_face_size: int = 40

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def faces_dir(self) -> Path:
        return self.storage_dir / "faces"

    @property
    def bodies_dir(self) -> Path:
        return self.storage_dir / "bodies"

    @property
    def sightings_dir(self) -> Path:
        return self.storage_dir / "sightings"

    def ensure_dirs(self) -> None:
        for d in (self.faces_dir, self.bodies_dir, self.sightings_dir):
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
