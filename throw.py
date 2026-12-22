"""Throw and drop rules on tracks: a parcel falls freely, the fall stops suddenly, and it stays there.

Cameras are uncalibrated, so every length is in units of the parcel's own size (square root of its box
area) and every speed in sizes per second. Only observed points are used: tracker-filled ones are guesses.
"""
from collections import deque
from dataclasses import dataclass

import numpy as np

from krisha.contracts import Event, TrackPoint


@dataclass(frozen=True)
class ThrowRules:
    """Set on simulated tracks only (P2.2); P2.3 tunes them on staged video. Lengths in parcel sizes."""
    velocity_window: float = 0.09  # s, shortest span a speed is measured over, so box jitter averages out
    max_gap: float = 0.45          # s unseen, beyond which the motion in between is unknown
    fall_speed: float = 3.2        # sizes/s downward that a fall must reach
    min_fall: float = 0.8          # sizes of height lost
    move_speed: float = 1.5        # sizes/s, below which the parcel is not in flight
    stop_ratio: float = 0.35       # landed when downward speed falls below this share of its peak
    stop_time: float = 0.12        # s the slow-down may take (at least 1.3 sample intervals)
    late_peak: float = 0.75        # a free fall is fastest near its end; a hand lowering it, in the middle
    rest_time: float = 0.3         # s the parcel must stay put afterwards
    rest_radius: float = 0.3       # sizes
    settle_time: float = 1.5       # s after landing in which it may slide before resting
    reach: float = 0.8             # sizes around a person's box that count as within their hands
    with_person: float = 0.5       # carried if speed relative to a person is under this share of its own
    throw_distance: float = 1.5    # sizes sideways (beyond the holder's own motion) that make it a throw
    throw_rise: float = 0.4        # sizes of rise before falling that make it a throw
    history: float = 4.0           # s of track kept


def _centre(box) -> np.ndarray:
    return np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])


def _velocities(t: np.ndarray, p: np.ndarray, window: float) -> np.ndarray:
    """Velocity at each sample, measured back to the latest sample at least `window` older."""
    v = np.zeros_like(p)
    for i in range(1, len(t)):
        j = max(int(np.searchsorted(t, t[i] - window, side="right")) - 1, 0)
        v[i] = (p[i] - p[j]) / (t[i] - t[j])
    return v


class ThrowAnalyzer:
    """An `Analyzer`. Give it every person and parcel point, in time order; one instance per run.

    A parcel that is never seen at rest after falling (hidden, or thrown out of view) raises nothing.
    """

    def __init__(self, run_id: str, rules: ThrowRules = ThrowRules()):
        self.run_id, self.rules = run_id, rules
        self.parcels: dict[tuple[str, int], deque[TrackPoint]] = {}
        self.people: dict[tuple[str, int], deque[TrackPoint]] = {}
        self.reported: dict[tuple[str, int], float] = {}  # landing time of the last event per parcel

    def update(self, track_points: list[TrackPoint], image_bgr: np.ndarray | None, t: float) -> list[Event]:
        changed = []
        for point in track_points:
            if not point.observed or point.label not in ("person", "parcel"):
                continue
            store = self.people if point.label == "person" else self.parcels
            key = (point.camera_id, point.track_id)
            history = store.setdefault(key, deque())
            if history and point.t <= history[-1].t:
                continue
            history.append(point)
            if store is self.parcels:
                changed.append(key)
        for store in (self.parcels, self.people):
            for key in list(store):
                while store[key] and t - store[key][0].t > self.rules.history:
                    store[key].popleft()
                if not store[key]:
                    del store[key]
                    if store is self.parcels:
                        self.reported.pop(key, None)
        events = []
        for key in changed:
            if key in self.parcels:
                event = self._check(key)
                if event is not None:
                    events.append(event)
        return events

    def _check(self, key: tuple[str, int]) -> Event | None:
        """Look for the latest fall in one parcel track that has now come to rest."""
        r = self.rules
        points = list(self.parcels[key])
        if len(points) < 4:
            return None
        t = np.array([q.t for q in points])
        boxes = np.array([q.box for q in points])
        p = (boxes[:, :2] + boxes[:, 2:]) / 2
        size = float(np.median(np.sqrt((boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1]))))
        p = p / size
        v = _velocities(t, p, r.velocity_window)

        # At rest now: the trailing samples that stay around the latest position.
        still = len(t) - 1
        while still > 0 and np.linalg.norm(p[still - 1] - p[-1]) <= r.rest_radius and t[still] - t[still - 1] <= r.max_gap:
            still -= 1
        if t[-1] - t[still] < r.rest_time:
            return None

        # The fastest downward moment shortly before the rest began.
        candidates = [i for i in range(1, min(still + 2, len(t))) if t[still] - t[i] <= r.settle_time]
        if not candidates:
            return None
        peak = max(candidates, key=lambda i: v[i, 1])
        fall = v[peak, 1]
        if fall < r.fall_speed or t[peak] - t[peak - 1] > r.max_gap:
            return None

        # Landing: the fall stops, and quickly.
        land = next((i for i in range(peak + 1, len(t)) if v[i, 1] < r.stop_ratio * fall), None)
        if land is None:
            return None
        fast = max(i for i in range(peak, land) if v[i, 1] >= 0.7 * fall)
        interval = float(np.median(np.diff(t)))
        if t[land] - t[fast] > max(r.stop_time, 1.3 * interval) + r.velocity_window:
            return None

        # Take-off: walk back while it keeps moving without a long gap.
        start = peak
        while start > 0 and np.linalg.norm(v[start]) >= r.move_speed and t[start] - t[start - 1] <= r.max_gap:
            start -= 1
        if land - start < 2:
            return None
        top = start + int(np.argmin(p[start:land, 1]))
        height = float(p[land, 1] - p[top, 1])
        if height < r.min_fall:
            return None
        # When it first reached the landing height. The speed is a windowed one, so it dies a little later.
        end = next(i for i in range(top, land + 1) if p[i, 1] >= p[land, 1] - 0.15)
        duration = t[end] - t[top]
        if duration > 3 * interval and (t[min(peak, end)] - t[top]) / duration < r.late_peak:
            return None
        landed_at = float(t[end])
        if t[top] <= self.reported.get(key, -np.inf):
            return None

        near = self._people_near(key[0], points[start], size) + self._people_near(key[0], points[peak], size)
        for person in near:
            moving = self._velocity_of(person, float(t[peak]))
            if moving is not None and np.linalg.norm(v[peak] - moving / size) < r.with_person * np.linalg.norm(v[peak]):
                return None  # moving with someone: still in their hands
        holder = self._velocity_of(near[0], float(t[start])) if near else None
        sideways = p[land, 0] - p[start, 0]
        if holder is not None:
            sideways -= holder[0] / size * (landed_at - t[start])
        rise = float(p[start, 1] - p[top, 1])
        kind = "throw" if abs(sideways) >= r.throw_distance or rise >= r.throw_rise else "drop"

        self.reported[key] = landed_at
        margin = min(fall / r.fall_speed - 1, 1.0)
        seen = sum(1 for q in points[start:land + 1]) / max((t[land] - t[start]) / interval + 1, 1)
        score = float(np.clip(0.5 + 0.25 * margin + 0.1 * bool(near) + 0.1 * min(seen, 1.0), 0.0, 0.95))
        severity = "high" if height >= 3 else "medium" if height >= 1.5 or kind == "throw" else "low"
        who = "near a person" if near else "with no person seen nearby"
        verb = "was thrown" if kind == "throw" else "was dropped or fell"
        return Event(
            run_id=self.run_id, camera_id=key[0], type=kind, t_start=float(t[start]), t_end=landed_at,
            track_ids=[key[1]] + sorted({person[0] for person in near}), score=score, severity=severity,
            reason=f"Parcel {verb} {who}: it fell about {height:.1f} times its own size and stopped suddenly.")

    def _people_near(self, camera_id: str, parcel: TrackPoint, size: float) -> list[tuple[int, list[TrackPoint]]]:
        """(track id, history) of people whose box is within reach of the parcel at that moment."""
        x, y = _centre(parcel.box)
        found = []
        for (camera, track_id), history in self.people.items():
            if camera != camera_id:
                continue
            nearest = min(history, key=lambda q: abs(q.t - parcel.t))
            if abs(nearest.t - parcel.t) > self.rules.max_gap:
                continue
            x1, y1, x2, y2 = nearest.box
            margin = self.rules.reach * size
            if x1 - margin <= x <= x2 + margin and y1 - margin <= y <= y2 + margin:
                found.append((track_id, list(history)))
        return found

    def _velocity_of(self, person: tuple[int, list[TrackPoint]], at: float) -> np.ndarray | None:
        """Pixels per second of a person's box centre around `at`."""
        window = [q for q in person[1] if abs(q.t - at) <= 0.25]
        if len(window) < 2:
            return None
        return (_centre(window[-1].box) - _centre(window[0].box)) / (window[-1].t - window[0].t)
