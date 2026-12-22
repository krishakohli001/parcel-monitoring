"""The only types modules exchange. Described in docs/CONTRACTS.md: change both together."""
from collections.abc import Iterable, Iterator
from pathlib import Path, PurePosixPath
from typing import Literal, Protocol, TypeVar
from uuid import uuid4

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 in pixels of the original frame
Label = Literal["person", "parcel", "forklift", "pallet"]
EventType = Literal["throw", "drop", "bad_stack", "damage"]
Severity = Literal["low", "medium", "high"]
Status = Literal["new", "confirmed", "rejected", "unsure"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=False, allow_inf_nan=False)


class Detection(Contract):
    camera_id: str = Field(min_length=1)
    frame: int = Field(ge=0)
    t: float  # seconds from clip start (file) or Unix time (live), from the source
    box: Box
    label: Label
    score: float = Field(ge=0, le=1)

    @field_validator("box")
    @classmethod
    def ordered(cls, box: Box) -> Box:
        if box[2] <= box[0] or box[3] <= box[1]:
            raise ValueError("box must be [x1, y1, x2, y2] with x2 > x1 and y2 > y1")
        return box


class TrackPoint(Detection):
    track_id: int = Field(ge=0)  # unique within camera and run
    observed: bool = True  # False when the tracker filled a gap


class Event(Contract):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    run_id: str = Field(min_length=1)
    camera_id: str = Field(min_length=1)
    type: EventType
    subtype: str | None = None
    t_start: float
    t_end: float
    track_ids: list[int] = []
    score: float = Field(ge=0, le=1)
    severity: Severity
    reason: str = Field(min_length=1)
    evidence: list[str] = []  # paths relative to data/out/
    parcel_id: str | None = None
    status: Status = "new"
    reviewed_at: float | None = None  # Unix time
    review_note: str | None = None

    @field_validator("evidence")
    @classmethod
    def relative(cls, paths: list[str]) -> list[str]:
        for path in paths:
            if PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts:
                raise ValueError(f"evidence path must stay under data/out/: {path}")
        return paths

    @model_validator(mode="after")
    def times_ordered(self) -> "Event":
        if self.t_end < self.t_start:
            raise ValueError("t_end is before t_start")
        return self


class Source(Protocol):
    def frames(self) -> Iterator[tuple[int, float, np.ndarray]]:
        """Yield (frame_index, t, image_bgr)."""


class Detector(Protocol):
    def detect(self, image_bgr: np.ndarray, camera_id: str, frame: int, t: float) -> list[Detection]: ...


class Tracker(Protocol):
    def update(self, detections: list[Detection], frame: int, t: float) -> list[TrackPoint]: ...


class Analyzer(Protocol):
    def update(self, track_points: list[TrackPoint], image_bgr: np.ndarray, t: float) -> list[Event]: ...


M = TypeVar("M", bound=BaseModel)


def write_jsonl(path: Path | str, items: Iterable[BaseModel], append: bool = False) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a" if append else "w", encoding="utf-8") as f:
        for item in items:
            f.write(item.model_dump_json() + "\n")


def read_jsonl(path: Path | str, model: type[M]) -> Iterator[M]:
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield model.model_validate_json(line)


def camera_dir(out_dir: Path | str, run_id: str, camera_id: str) -> Path:
    """data/out/<run_id>/<camera_id>/, holding tracks.jsonl, clips/ and snapshots/."""
    return Path(out_dir) / run_id / camera_id
