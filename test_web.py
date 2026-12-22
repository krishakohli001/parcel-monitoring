from fastapi.testclient import TestClient

from krisha.config import Camera, Config
from krisha.contracts import Event, TrackPoint, write_jsonl
from krisha.store import EventStore
from krisha.web.app import create_app
from krisha.web.prepare import wall_path


def event(**changes):
    return Event(**dict(run_id="r1", camera_id="c1", type="throw", t_start=1.0, t_end=2.0, score=0.5,
                        severity="low", reason="test") | changes)


def client(tmp_path, *events):
    config = Config(out_dir=str(tmp_path), cameras=[Camera(id="c1", source=str(tmp_path / "raw.mp4"))])
    store = EventStore(tmp_path / "events.db")
    for e in events:
        store.add(e)
    return TestClient(create_app(config, store, tmp_path, "r1"), base_url="http://localhost"), store


def test_wall_serves_only_the_prepared_copy(tmp_path):
    (tmp_path / "raw.mp4").write_bytes(b"raw")
    web, _ = client(tmp_path)
    assert web.get("/api/cameras").json() == [{"id": "c1", "ready": False}]
    assert web.get("/api/cameras/c1/video").status_code == 404
    wall = wall_path(tmp_path, "c1")
    wall.parent.mkdir(parents=True)
    wall.write_bytes(b"blurred")
    assert web.get("/api/cameras/c1/video").content == b"blurred"
    assert web.get("/api/cameras/nope/video").status_code == 404


def test_tracks_are_grouped_by_label_and_time(tmp_path):
    point = TrackPoint(camera_id="c1", frame=3, t=0.1, box=(1.2, 2, 30, 40), label="person", score=0.9, track_id=7)
    write_jsonl(tmp_path / "r1" / "c1" / "tracks.jsonl", [point])
    web, _ = client(tmp_path)
    assert web.get("/api/cameras/c1/tracks").json()["labels"] == {"person": [[0.1, [[7, 1, 2, 30, 40, 1]]]]}


def test_review_is_saved_and_needs_a_reason(tmp_path):
    e = event()
    web, store = client(tmp_path, e)
    url = f"/api/events/{e.event_id}/review"
    assert web.post(url, json={"status": "confirmed", "reason": "  "}).status_code == 422
    assert web.post(url, json={"status": "new", "reason": "x"}).status_code == 422
    assert web.post(url, json={"status": "confirmed", "reason": "thrown"},
                    headers={"origin": "http://evil.example"}).status_code == 403
    assert store.get(e.event_id).status == "new"
    assert web.post(url, json={"status": "confirmed", "reason": " thrown "}).json()["status"] == "confirmed"
    assert store.get(e.event_id).review_note == "thrown"


def test_clip_and_unknown_event(tmp_path):
    with_clip = event(evidence=["r1/c1/clips/a.mp4"])
    (tmp_path / "r1/c1/clips").mkdir(parents=True)
    (tmp_path / "r1/c1/clips/a.mp4").write_bytes(b"clip")
    web, _ = client(tmp_path, with_clip, event())
    assert web.get(f"/api/events/{with_clip.event_id}/clip").content == b"clip"
    assert sorted(e["has_clip"] for e in web.get("/api/events").json()) == [False, True]
    assert web.get("/api/events/nope/clip").status_code == 404


def test_other_host_names_are_refused(tmp_path):
    web, _ = client(tmp_path)
    assert web.get("/api/events", headers={"host": "evil.example"}).status_code == 400
