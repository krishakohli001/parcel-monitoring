"""Loads the camera list from YAML."""
from pathlib import Path

import yaml
from pydantic import Field, field_validator

from krisha.contracts import Contract

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "configs/cameras.yaml"


class Camera(Contract):
    id: str = Field(pattern=r"^[a-z0-9-]+$")  # used as a folder name
    source: str = Field(min_length=1)  # clip path or stream URL


class Config(Contract):
    out_dir: str = "data/out"
    cameras: list[Camera] = Field(min_length=1)

    @field_validator("cameras")
    @classmethod
    def unique_ids(cls, cameras: list[Camera]) -> list[Camera]:
        ids = [c.id for c in cameras]
        if len(ids) != len(set(ids)):
            raise ValueError("camera ids must be unique")
        return cameras

    def camera(self, camera_id: str) -> Camera:
        for camera in self.cameras:
            if camera.id == camera_id:
                return camera
        raise KeyError(camera_id)


def load_config(path: Path | str = DEFAULT_CONFIG, root: Path = ROOT) -> Config:
    """Read the YAML; relative file paths are resolved against the project root."""
    config = Config.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))
    config.out_dir = str(root / config.out_dir)
    for camera in config.cameras:
        if "://" not in camera.source:
            camera.source = str(root / camera.source)
    return config
