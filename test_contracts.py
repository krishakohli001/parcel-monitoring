from pathlib import Path

import pytest
from pydantic import ValidationError

from krisha.config import DEFAULT_CONFIG, ROOT, load_config
from krisha.contracts import Detection, Event, TrackPoint, camera_dir, read_jsonl, write_jsonl

DETECTION = dict(camera_id="nv26-0", frame=3, t=0.1, box=(1, 2, 30, 40), label="parcel", score=0.5)
EVENT = dict(run_id="r1", camera_id="nv26-0", type="throw", t_start=1.0, t_end=2.5, score=0.8,
             severity="high", reason="Parcel left the hands and fell.")


@pytest.mark.parametrize("item", [
    Detection(**DETECTION),
    TrackPoint(**DETECTION, track_id=7, observed=False),
    Event(**EVENT),
    Event(**EVENT, subtype="tear", track_ids=[1, 2], evidence=["r1/nv26-0/clips/a.mp4"], parcel_id="P-1",
          status="confirmed", reviewed_at=1_800_000_000.0, review_note="पार्सल फटा"),
])
def test_round_trip(tmp_path, item):
    path = tmp_path / "deep/items.jsonl"
    write_jsonl(path, [item])
    write_jsonl(path, [item], append=True)
    assert list(read_jsonl(path, type(item))) == [item, item]


def test_write_replaces_by_default(tmp_path):
    path = tmp_path / "items.jsonl"
    write_jsonl(path, [Detection(**DETECTION)])
    write_jsonl(path, [])
    assert list(read_jsonl(path, Detection)) == []


def test_event_defaults():
    a, b = Event(**EVENT), Event(**EVENT)
    assert a.event_id != b.event_id
    assert (a.status, a.parcel_id, a.evidence) == ("new", None, [])


@pytest.mark.parametrize("change", [
    {"box": (30, 2, 1, 40)}, {"score": 1.2}, {"label": "dog"}, {"frame": -1},
    {"t": float("nan")}, {"extra_field": 1},
])
def test_bad_detection_rejected(change):
    with pytest.raises(ValidationError):
        Detection(**DETECTION | change)


@pytest.mark.parametrize("change", [
    {"type": "theft"}, {"t_end": 0.5}, {"reason": ""}, {"status": "done"},
    {"evidence": ["/etc/passwd"]}, {"evidence": ["../secret.mp4"]},
])
def test_bad_event_rejected(change):
    with pytest.raises(ValidationError):
        Event(**EVENT | change)


def test_camera_dir():
    assert camera_dir("data/out", "r1", "nv26-0") == Path("data/out/r1/nv26-0")


def test_config_lists_the_11_clips():
    config = load_config()
    expected = [f"nv26-{i}" for i in range(4)] + [f"nv27-{i}" for i in range(7)]
    assert [c.id for c in config.cameras] == expected
    for c in config.cameras:
        warehouse, number = c.id.removeprefix("nv").split("-")
        assert c.source == str(ROOT / f"data/raw/nvidia/Warehouse_0{warehouse}/Camera_000{number}.mp4")
    assert config.camera("nv27-6").source.endswith("Camera_0006.mp4")


@pytest.mark.skipif(not (ROOT / "data/raw/nvidia").exists(), reason="data/ is not versioned")
def test_configured_clips_exist():
    assert all(Path(c.source).is_file() for c in load_config().cameras)


def test_stream_url_kept_and_duplicate_ids_rejected(tmp_path):
    path = tmp_path / "c.yaml"
    path.write_text("cameras:\n  - {id: site-01, source: 'rtsp://10.0.0.2/x'}\n")
    assert load_config(path).cameras[0].source == "rtsp://10.0.0.2/x"
    path.write_text(DEFAULT_CONFIG.read_text().replace("nv26-1", "nv26-0"))
    with pytest.raises(ValidationError):
        load_config(path)
