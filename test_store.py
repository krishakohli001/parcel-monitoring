import sqlite3

import pytest

from krisha.contracts import Event
from krisha.store import EventStore


def event(**kw):
    return Event(**dict(run_id="r1", camera_id="nv26-0", type="throw", t_start=1.0, t_end=2.0, score=0.8,
                        severity="high", reason="Parcel fell.") | kw)


def test_add_get_list_and_filters(tmp_path):
    store = EventStore(tmp_path / "deep/events.db")
    late, early = event(t_start=5.0, t_end=6.0), event(type="damage", camera_id="nv27-0")
    store.add(late)
    store.add(early)
    assert store.get(early.event_id) == early
    assert store.list() == [early, late]
    assert store.list(type="damage", camera_id="nv27-0") == [early]
    assert store.list(run_id="other") == []
    with pytest.raises(KeyError):
        store.get("missing")


@pytest.mark.parametrize("status", ["confirmed", "rejected", "unsure"])
def test_review_is_saved(tmp_path, status):
    store = EventStore(tmp_path / "events.db")
    e = event()
    store.add(e)
    store.review(e.event_id, status, "seen the clip")
    saved = EventStore(tmp_path / "events.db").get(e.event_id)  # reopened
    assert (saved.status, saved.review_note) == (status, "seen the clip")
    assert saved.reviewed_at > 0
    assert store.list(status=status) == [saved] and store.list(status="new") == []


def test_bad_review_and_duplicate_rejected(tmp_path):
    store = EventStore(tmp_path / "events.db")
    e = event()
    store.add(e)
    for bad in ("new", "guilty"):
        with pytest.raises(ValueError):
            store.review(e.event_id, bad)
    with pytest.raises(KeyError):
        store.review("missing", "confirmed")
    store.review(e.event_id, "confirmed")
    with pytest.raises(sqlite3.IntegrityError):
        store.add(e)
    assert store.get(e.event_id).status == "confirmed"
