"""The dashboard's HTTP API. It serves the blurred wall copies and evidence clips, never raw footage."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

from krisha.config import Config
from krisha.contracts import TrackPoint, camera_dir, read_jsonl
from krisha.store import EventStore
from krisha.web.prepare import wall_path

STATIC = Path(__file__).parent / "static"
SAMPLE_RUN = "demo"  # the run id of the fake events made while testing P1.3


class Review(BaseModel):
    status: Literal["confirmed", "rejected", "unsure"]
    reason: str = Field(max_length=500)

    @field_validator("reason")
    @classmethod
    def given(cls, reason: str) -> str:
        if not reason.strip():
            raise ValueError("a reason is required")
        return reason.strip()


@lru_cache(maxsize=64)
def _tracks(path: Path, mtime: float) -> dict:
    """tracks.jsonl grouped by label and time: {label: [[t, [[id, x1, y1, x2, y2, observed], ...]], ...]}."""
    groups: dict[str, dict[float, list]] = defaultdict(lambda: defaultdict(list))
    for p in read_jsonl(path, TrackPoint):
        groups[p.label][round(p.t, 3)].append([p.track_id, *(round(v) for v in p.box), int(p.observed)])
    return {label: sorted(times.items()) for label, times in groups.items()}


def create_app(config: Config, store: EventStore, evidence_root: Path, tracks_run: str) -> FastAPI:
    app = FastAPI(title="Krisha", docs_url=None, redoc_url=None, openapi_url=None)
    # Only local names, so another web page cannot reach this server through a rebound DNS name.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    camera_ids = {c.id for c in config.cameras}

    @app.middleware("http")
    async def revalidate(request: Request, call_next):
        response = await call_next(request)
        response.headers["cache-control"] = "no-cache"  # a browser must not show an old page or clip
        return response

    def known(camera_id: str) -> str:
        if camera_id not in camera_ids:
            raise HTTPException(404, "unknown camera")
        return camera_id

    def event_or_404(event_id: str):
        try:
            return store.get(event_id)
        except KeyError:
            raise HTTPException(404, "unknown event") from None

    def clip_of(event) -> Path | None:
        root = evidence_root.resolve()
        for relative in event.evidence:
            path = (root / relative).resolve()
            if path.suffix == ".mp4" and path.is_relative_to(root) and path.is_file():
                return path
        return None

    def described(event) -> dict:
        return event.model_dump() | {"has_clip": clip_of(event) is not None, "sample": event.run_id == SAMPLE_RUN}

    @app.get("/api/cameras")
    def cameras() -> list[dict]:
        return [{"id": c.id, "ready": wall_path(config.out_dir, c.id).is_file()} for c in config.cameras]

    @app.get("/api/cameras/{camera_id}/video")
    def video(camera_id: str) -> FileResponse:
        path = wall_path(config.out_dir, known(camera_id))
        if not path.is_file():
            raise HTTPException(404, "not prepared: run python -m krisha.web.prepare")
        return FileResponse(path, media_type="video/mp4")

    @app.get("/api/cameras/{camera_id}/tracks")
    def tracks(camera_id: str) -> dict:
        """Boxes are in the pixels of the original frame; size says what that frame is."""
        path = camera_dir(config.out_dir, tracks_run, known(camera_id)) / "tracks.jsonl"
        data = _tracks(path, path.stat().st_mtime) if path.is_file() else {}
        return {"size": frame_size(config.camera(camera_id).source), "labels": data}

    @app.get("/api/events")
    def events() -> list[dict]:
        return [described(e) for e in store.list()]

    @app.get("/api/events/{event_id}/clip")
    def clip(event_id: str) -> FileResponse:
        path = clip_of(event_or_404(event_id))
        if path is None:
            raise HTTPException(404, "no clip")
        return FileResponse(path, media_type="video/mp4")

    @app.post("/api/events/{event_id}/review")
    def review(event_id: str, body: Review, request: Request) -> dict:
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).netloc != request.headers.get("host"):
            raise HTTPException(403, "reviews are accepted from the dashboard only")
        event_or_404(event_id)
        return described(store.review(event_id, body.status, body.reason))

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


@lru_cache(maxsize=64)
def frame_size(source: str) -> list[int]:
    import cv2

    capture = cv2.VideoCapture(source)
    size = [int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1920, int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 1080]
    capture.release()
    return size
