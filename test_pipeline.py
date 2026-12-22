import numpy as np

from krisha.contracts import Detection, TrackPoint, read_jsonl
from krisha.pipeline import run_camera


class Frames:
    def __init__(self, indexes):
        self.indexes = indexes

    def frames(self):
        for i in self.indexes:
            yield i, i / 30, np.zeros((100, 100, 3), np.uint8)


class Fake:
    threshold = 0.3

    def __init__(self, label):
        self.label, self.calls = label, []

    def detect(self, image_bgr, camera_id, frame, t):
        self.calls.append(frame)
        return [Detection(camera_id=camera_id, frame=frame, t=t, box=(10, 10, 40, 60), label=self.label, score=0.9)]


def test_cadence_output_and_rerun(tmp_path):
    people, parcels = Fake("person"), Fake("parcel")
    for _ in range(2):  # a second run replaces the file
        people.calls, parcels.calls = [], []
        stats = run_camera("c1", Frames(range(12)), tmp_path, people, parcels, person_every=3, parcel_every=10)
    assert people.calls == [0, 3, 6, 9] and parcels.calls == [0, 10]
    points = list(read_jsonl(tmp_path / "tracks.jsonl", TrackPoint))
    assert len(points) == 6
    assert {(p.label, p.track_id) for p in points} == {("person", 0), ("parcel", 1)}
    assert (stats["frames"], stats["person_tracks"], stats["parcel_tracks"]) == (12, 1, 1)


def test_live_sources_that_skip_indexes_still_get_detections(tmp_path):
    people = Fake("person")
    run_camera("c1", Frames([1, 2, 7, 8, 20]), tmp_path, people, None, person_every=3)
    assert people.calls == [1, 7, 20]
