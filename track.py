"""A small IoU tracker (ByteTrack-style two passes). One instance per label, so people and parcels
can be detected at different rates. Position only: it does not look at appearance."""
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import count

import numpy as np
from scipy.optimize import linear_sum_assignment

from krisha.contracts import Detection, Label, TrackPoint


@dataclass
class _Track:
    id: int
    last: Detection
    velocity: np.ndarray  # pixels per second of the box centre

    def predict(self, t: float) -> np.ndarray:
        dt = min(t - self.last.t, 1.0)  # do not extrapolate far
        return np.array(self.last.box) + np.tile(self.velocity * dt, 2)


def _cost(a: np.ndarray, b) -> tuple[float, float]:
    """(IoU, centre distance in units of a's size)."""
    b = np.asarray(b)
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - w * h
    size = max(np.hypot(a[2] - a[0], a[3] - a[1]), 1.0)
    distance = np.hypot((a[0] + a[2] - b[0] - b[2]) / 2, (a[1] + a[3] - b[1] - b[3]) / 2)
    return w * h / union, distance / size


class IoUTracker:
    def __init__(self, label: Label, start_score: float, max_age: float, fill: float,
                 moving: bool = True, ids: Iterator[int] | None = None):
        """start_score: weaker detections keep a track but cannot start one. max_age: seconds unseen
        before a track is forgotten. fill: seconds a gap is filled with observed=False points.
        ids: share one counter between trackers so ids stay unique within a camera."""
        self.label, self.start_score, self.max_age, self.fill, self.moving = label, start_score, max_age, fill, moving
        self.ids = ids if ids is not None else count()
        self.tracks: list[_Track] = []

    def _match(self, tracks: list[_Track], detections: list[Detection], t: float) -> list[tuple[int, int]]:
        if not tracks or not detections:
            return []
        cost = np.full((len(tracks), len(detections)), 1e6)
        for i, track in enumerate(tracks):
            predicted = track.predict(t)
            for j, d in enumerate(detections):
                iou, distance = _cost(predicted, d.box)
                if iou >= 0.2:
                    cost[i, j] = 1 - iou
                elif self.moving and distance < 0.5:  # fast movers that barely overlap
                    cost[i, j] = 1 + distance
        return [(i, j) for i, j in zip(*linear_sum_assignment(cost)) if cost[i, j] < 1e6]

    def update(self, detections: list[Detection], frame: int, t: float) -> list[TrackPoint]:
        detections = [d for d in detections if d.label == self.label]
        self.tracks = [track for track in self.tracks if t - track.last.t <= self.max_age]
        strong = [d for d in detections if d.score >= self.start_score]
        weak = [d for d in detections if d.score < self.start_score]

        matched: dict[int, Detection] = {}
        for pool in (strong, weak):
            free = [track for track in self.tracks if track.id not in matched]
            used = set()
            for i, j in self._match(free, pool, t):
                matched[free[i].id] = pool[j]
                used.add(j)
            if pool is strong:
                new = [d for j, d in enumerate(strong) if j not in used]

        points = []
        for track in self.tracks:
            d = matched.get(track.id)
            if d is not None:
                dt = d.t - track.last.t
                if self.moving and dt > 0:
                    a, b = np.array(track.last.box), np.array(d.box)
                    step = (b[:2] + b[2:] - a[:2] - a[2:]) / 2 / dt
                    track.velocity = 0.5 * track.velocity + 0.5 * step
                track.last = d
                points.append(TrackPoint(**d.model_dump(), track_id=track.id))
            elif t - track.last.t <= self.fill:
                box = track.predict(t)
                if box[2] > box[0] and box[3] > box[1]:
                    points.append(TrackPoint(**track.last.model_dump() | {"frame": frame, "t": t, "box": tuple(box)},
                                             track_id=track.id, observed=False))
        for d in new:
            track = _Track(next(self.ids), d, np.zeros(2))
            self.tracks.append(track)
            points.append(TrackPoint(**d.model_dump(), track_id=track.id))
        return points
