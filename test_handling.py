"""Throw and drop rules on simulated tracks.

The simulator works in metres with real gravity, then projects to pixels with a random scale, parcel size,
box jitter and sampling phase. It is a side view with no perspective: results say nothing about real video.

    uv run python tests/test_handling.py   # table of results by fps
"""
from dataclasses import dataclass

import numpy as np
import pytest

from krisha.contracts import Analyzer, Detection, TrackPoint
from krisha.handling import ThrowAnalyzer
from krisha.track import IoUTracker

G = 9.81
RATES = (5, 10, 15, 30)


def ease(tau):
    """Minimum-jerk profile, the usual model of a hand moving something from rest to rest."""
    tau = np.clip(tau, 0, 1)
    return tau ** 3 * (10 - 15 * tau + 6 * tau ** 2)


@dataclass
class Scene:
    """Positions in metres (x right, height up) of a parcel and, optionally, a person, as functions of time."""
    parcel: callable
    person: callable
    size: float
    action: tuple[float, float]  # when the parcel is in motion
    duration: float


def flight(rng, name):
    """throw or drop: held still, released, ballistic, stops dead on the floor or a pile (may slide a little)."""
    size = rng.uniform(0.25, 0.5)
    walk = rng.uniform(-1.2, 1.2) if name == "drop_walking" else 0.0
    height = {"drop_knee": rng.uniform(0.4, 0.6), "drop_waist": rng.uniform(0.8, 1.1),
              "drop_chest": rng.uniform(1.2, 1.5), "drop_walking": rng.uniform(0.8, 1.1),
              "toss_short": rng.uniform(0.8, 1.2), "throw_long": rng.uniform(1.0, 1.4)}[name]
    vx, up = walk, 0.0
    if name == "toss_short":
        vx, up = rng.uniform(1.2, 2.5) * rng.choice([-1, 1]), rng.uniform(0.3, 1.2)
    if name == "throw_long":
        vx, up = rng.uniform(2.5, 4.0) * rng.choice([-1, 1]), rng.uniform(1.0, 2.2)
    release = 1.5
    air = (up + np.sqrt(up ** 2 + 2 * G * height)) / G
    slide = vx * rng.uniform(0, 0.08)

    def parcel(t):
        if t < release:
            return walk * (t - release), height
        s = min(t - release, air)
        after = max(t - release - air, 0)
        return vx * s + slide * ease(after / 0.2), max(height + up * s - G * s * s / 2, 0.0)

    def person(t):
        return walk * (t - release) - 0.25, 0.0

    return Scene(parcel, person, size, (release, release + air), release + air + 1.5)


def place(rng, name):
    """The parcel stays in the hands all the way down; the person bends with it."""
    size = rng.uniform(0.25, 0.5)
    height = rng.uniform(0.6, 1.0)
    # Hardest braking of the hand: well under gravity, or it would not be holding the parcel any more.
    braking = rng.uniform(1.0, 3.0) if name == "place_gentle" else rng.uniform(4.0, 7.0)  # m/s^2
    seconds = float(np.sqrt(5.77 * height / braking))  # minimum-jerk peak acceleration is 5.77 h / T^2
    start = 1.5

    def parcel(t):
        return 0.15 * ease((t - start) / seconds), height * (1 - ease((t - start) / seconds))

    def person(t):
        return -0.25, -0.35 * ease((t - start) / seconds)

    return Scene(parcel, person, size, (start, start + seconds), start + seconds + 1.5)


def carry(rng, name):
    """Walking with a parcel, stopping at the end. `hand_over` passes it to someone standing."""
    size = rng.uniform(0.25, 0.5)
    speed = rng.uniform(1.0, 2.0)
    height = rng.uniform(0.9, 1.2)
    if name == "hand_over":
        def parcel(t):
            return 0.8 * ease((t - 1.5) / 0.7), height + 0.15 * np.sin(np.pi * ease((t - 1.5) / 0.7))
        return Scene(parcel, lambda t: (-0.25, 0.0), size, (1.5, 2.2), 3.7)

    def walked(t):
        return speed * float(np.clip(t - 0.8, 0, 2.0))

    def parcel(t):
        return walked(t) + 0.2, height + 0.04 * np.sin(2 * np.pi * 1.8 * walked(t) / speed)

    return Scene(parcel, lambda t: (walked(t), 0.0), size, (0.8, 2.8), 4.3)


KINDS = {"drop_knee": flight, "drop_waist": flight, "drop_chest": flight, "drop_walking": flight,
         "toss_short": flight, "throw_long": flight,
         "place_gentle": place, "place_quick": place, "carry": carry, "hand_over": carry}
FLIGHTS = [k for k, make in KINDS.items() if make is flight]
NORMAL = [k for k in KINDS if k not in FLIGHTS]


def detections(scene, fps, rng, jitter=0.03, miss=0.0, hidden=(), with_person=True):
    """Per sampled frame: (t, parcel point or None, person point or None). jitter is a share of parcel size."""
    scale = rng.uniform(80, 250)  # pixels per metre
    x0, floor = 960.0, 800.0
    side = scene.size * scale

    def box(cx, bottom, width, tall):
        noise = rng.normal(0, jitter * side, 4)
        return tuple(np.array([cx - width / 2, bottom - tall, cx + width / 2, bottom]) + noise)

    phase = rng.uniform(0, 1 / fps)
    out = []
    for frame in range(int(scene.duration * fps)):
        t = phase + frame / fps
        parcel = person = None
        if not any(a <= t <= b for a, b in hidden) and rng.random() >= miss:
            x, h = scene.parcel(t)
            parcel = TrackPoint(camera_id="sim", frame=frame, t=t, label="parcel", score=0.8, track_id=1,
                                box=box(x0 + x * scale, floor - h * scale, side, side))
        if with_person:
            x, up = scene.person(t)
            person = TrackPoint(camera_id="sim", frame=frame, t=t, label="person", score=0.9, track_id=0,
                                box=box(x0 + x * scale, floor, 0.55 * scale, (1.7 + up) * scale))
        out.append((t, parcel, person))
    return out


def run(frames):
    analyzer = ThrowAnalyzer("sim")
    events = []
    for t, parcel, person in frames:
        events += analyzer.update([p for p in (person, parcel) if p is not None], None, t)
    return events


def simulate(kind, fps, seed, **kwargs):
    rng = np.random.default_rng([seed, list(KINDS).index(kind), fps])
    scene = KINDS[kind](rng, kind)
    return scene, run(detections(scene, fps, rng, **kwargs))


def share_flagged(kind, fps, trials=200, seed=1, **kwargs):
    return np.mean([bool(simulate(kind, fps, seed * 100_000 + i, **kwargs)[1]) for i in range(trials)])


# Minimum share of simulated falls that must be flagged, and maximum share of normal handling (per case).
# At 5 fps a knee drop is one or two samples, so the floor there is what the rules reach, not a goal.
MIN_RECALL = {5: 0.45, 10: 0.9, 15: 0.9, 30: 0.9}
MAX_FALSE = {5: 0.12, 10: 0.08, 15: 0.08, 30: 0.08}


@pytest.mark.parametrize("fps", RATES)
@pytest.mark.parametrize("kind", FLIGHTS)
def test_falls_are_flagged(kind, fps):
    assert share_flagged(kind, fps, 100) >= MIN_RECALL[fps]


@pytest.mark.parametrize("fps", RATES)
@pytest.mark.parametrize("kind", NORMAL)
def test_normal_handling_is_not(kind, fps):
    assert share_flagged(kind, fps, 100) <= MAX_FALSE[fps]


def fixed(kind, height=1.0, vx=0.0, up=0.0, size=0.35, release=1.5, seconds=3.6):
    """One exact flight, with a person standing by."""
    air = (up + np.sqrt(up ** 2 + 2 * G * height)) / G

    def parcel(t):
        s = float(np.clip(t - release, 0, air))
        return vx * s, max(height + up * s - G * s * s / 2, 0.0)

    return Scene(parcel, lambda t: (-0.25, 0.0), size, (release, release + air), seconds)


def play(scene, fps, seed=0, **kwargs):
    return run(detections(scene, fps, np.random.default_rng(seed), **{"jitter": 0.01} | kwargs))


# One exact case must pass at these rates. At 5 fps a single 1 m drop can be missed; see MIN_RECALL.
RELIABLE = (10, 15, 30)


@pytest.mark.parametrize("fps", RELIABLE)
def test_drop_and_throw_events(fps):
    drop, = play(fixed("drop"), fps)
    throw, = play(fixed("throw", vx=3.0, up=1.5), fps)
    assert (drop.type, throw.type) == ("drop", "throw")
    for event, scene in ((drop, fixed("drop")), (throw, fixed("throw", vx=3.0, up=1.5))):
        assert event.t_start == pytest.approx(scene.action[0], abs=0.25)
        assert event.t_end == pytest.approx(scene.action[1], abs=0.25)
        assert event.track_ids == [1, 0] and event.run_id == "sim" and event.camera_id == "sim"
        assert 0.5 <= event.score <= 0.95 and "person" in event.reason


@pytest.mark.parametrize("fps", RELIABLE)
def test_fall_with_no_person_is_still_flagged(fps):
    event, = play(fixed("drop"), fps, with_person=False)
    assert event.track_ids == [1] and "no person" in event.reason


def test_higher_fall_is_more_severe():
    low, = play(fixed("drop", height=0.4), 30)
    high, = play(fixed("drop", height=1.4), 30)
    assert (low.severity, high.severity) == ("low", "high")


@pytest.mark.parametrize("fps", RATES)
def test_still_parcel_with_box_jitter(fps):
    scene = Scene(lambda t: (0.0, 0.8), lambda t: (-0.25, 0.0), 0.35, (0, 0), 30.0)
    assert play(scene, fps, jitter=0.06) == []


@pytest.mark.parametrize("fps", (10, 15, 30))
def test_hidden_just_after_landing(fps):
    scene = fixed("drop")
    landed = scene.action[1]
    assert len(play(scene, fps, hidden=[(landed + 0.25, landed + 0.65)])) == 1


@pytest.mark.parametrize("fps", RATES)
def test_fall_hidden_from_view_raises_nothing(fps):
    """Seen held, then seen on the floor a second later: what happened between is unknown."""
    assert play(fixed("drop"), fps, hidden=[(1.45, 2.5)]) == []


@pytest.mark.parametrize("fps", RATES)
def test_hidden_while_carried_down_raises_nothing(fps):
    def parcel(t):
        return 0.0, 1.0 if t < 2.0 else 0.2

    scene = Scene(parcel, lambda t: (-0.25, 0.0), 0.35, (2.0, 2.0), 4.0)
    assert play(scene, fps, hidden=[(1.5, 2.5)]) == []


@pytest.mark.parametrize("fps,floor", [(10, 0.7), (15, 0.75), (30, 0.85)])
def test_missed_frames(fps, floor):
    """One detection in ten lost at random."""
    assert np.mean([share_flagged(k, fps, 50, miss=0.1) for k in FLIGHTS]) >= floor
    assert max(share_flagged(k, fps, 100, miss=0.1) for k in NORMAL) <= 0.15


def test_gap_filled_points_are_ignored():
    frames = detections(fixed("drop"), 15, np.random.default_rng(0), jitter=0.01)
    guessed = [(t, p and p.model_copy(update={"observed": False}), q) for t, p, q in frames]
    assert run(guessed) == []


def test_one_event_per_fall_and_parcels_are_separate():
    a = detections(fixed("drop", seconds=12.0), 15, np.random.default_rng(0), jitter=0.01)
    b = detections(fixed("drop", release=6.0, seconds=12.0), 15, np.random.default_rng(0), jitter=0.01)
    analyzer, events = ThrowAnalyzer("sim"), []
    for (t, parcel, person), (_, other, _) in zip(a, b):
        other = other.model_copy(update={"track_id": 2})
        events += analyzer.update([person, parcel, other], None, t)
    assert [e.track_ids[0] for e in events] == [1, 2]
    analyzer.update([], None, 100.0)
    assert not analyzer.parcels and not analyzer.people and not analyzer.reported


def through_tracker(frames, moving):
    """Replace the perfect parcel id with what krisha.track would give at this frame rate."""
    tracker = IoUTracker("parcel", 0.1, max_age=30.0, fill=12.0, moving=moving, ids=iter(range(1, 10_000)))
    for index, (t, parcel, person) in enumerate(frames):
        found = [] if parcel is None else [parcel.model_dump(exclude={"track_id", "observed"})]
        points = tracker.update([Detection(**d) for d in found], index, t)
        yield t, person, points


def share_flagged_tracked(kind, fps, trials, seed, moving):
    hits = 0
    for i in range(trials):
        rng = np.random.default_rng([seed * 100_000 + i, list(KINDS).index(kind), fps])
        analyzer, found = ThrowAnalyzer("sim"), False
        for t, person, points in through_tracker(detections(KINDS[kind](rng, kind), fps, rng), moving):
            found |= bool(analyzer.update(([person] if person else []) + points, None, t))
        hits += found
    return hits / trials


def table(title, share):
    print(f"\n{title}\n{'case':<14}" + "".join(f"{f'{fps} fps':>8}" for fps in RATES))
    for kind in KINDS:
        print(f"{kind:<14}" + "".join(f"{share(kind, fps):>8.0%}" for fps in RATES), flush=True)


if __name__ == "__main__":
    print("Share of 400 simulated trials flagged, seed 2 (thresholds were chosen on seed 1)")
    table("A. parcel keeps one track id", lambda k, f: share_flagged(k, f, 400, 2))
    table("B. as A, 10% of detections missed", lambda k, f: share_flagged(k, f, 400, 2, miss=0.1))
    table("C. ids from krisha.track, moving=False (as pipeline.py runs parcels today)",
          lambda k, f: share_flagged_tracked(k, f, 400, 2, False))
    table("D. ids from krisha.track, moving=True", lambda k, f: share_flagged_tracked(k, f, 400, 2, True))
