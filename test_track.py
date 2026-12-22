from itertools import count

from krisha.contracts import Detection
from krisha.track import IoUTracker


def det(frame, x, y=100, score=0.9, label="person", w=50, h=120):
    return Detection(camera_id="c", frame=frame, t=frame / 10, box=(x, y, x + w, y + h), label=label, score=score)


def tracker(**kw):
    return IoUTracker(**{"label": "person", "start_score": 0.3, "max_age": 2.0, "fill": 0.5} | kw)


def step(tr, frame, *dets):
    return tr.update(list(dets), frame, frame / 10)


def test_moving_person_keeps_one_id():
    tr = tracker()
    ids = {p.track_id for f in range(20) for p in step(tr, f, det(f, 100 + 15 * f))}
    assert ids == {0}


def test_two_people_crossing_keep_their_ids():
    tr = tracker()
    for f in range(21):
        points = step(tr, f, det(f, 100 + 10 * f), det(f, 300 - 10 * f, y=110))
        if f == 0:
            start = {p.box[1]: p.track_id for p in points}
    assert {p.box[1]: p.track_id for p in points} == start


def test_gap_is_filled_then_forgotten():
    tr = tracker()
    step(tr, 0, det(0, 100))
    step(tr, 1, det(1, 110))
    filled = step(tr, 3)
    assert [(p.track_id, p.observed, p.frame) for p in filled] == [(0, False, 3)]
    assert filled[0].box[0] > 110  # carries on in the same direction
    assert step(tr, 10) == []  # past the fill time, not yet forgotten
    assert step(tr, 40) == []
    assert step(tr, 41, det(41, 120))[0].track_id == 1  # forgotten, so a new id


def test_weak_box_keeps_a_track_but_cannot_start_one():
    tr = tracker()
    assert step(tr, 0, det(0, 100, score=0.2)) == []
    step(tr, 1, det(1, 100))
    assert [(p.track_id, p.observed) for p in step(tr, 2, det(2, 102, score=0.2))] == [(0, True)]


def test_labels_separate_and_ids_shared():
    ids = count()
    people = tracker(ids=ids)
    parcels = tracker(label="parcel", moving=False, ids=ids)
    mixed = [det(0, 100), det(0, 400, label="parcel")]
    a, b = people.update(mixed, 0, 0.0), parcels.update(mixed, 0, 0.0)
    assert [(p.label, p.track_id) for p in a + b] == [("person", 0), ("parcel", 1)]
