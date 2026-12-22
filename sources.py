"""Video sources implementing contracts.Source: recorded clips and live RTSP streams."""
import logging
import os
import re
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np

log = logging.getLogger(__name__)
Frame = tuple[int, float, np.ndarray]


def redact(url: str) -> str:
    """Hide the user and password part of a stream URL."""
    return re.sub(r"(://)[^/]*@", r"\1***@", url)


class FileSource:
    """Every frame of a clip, with t = seconds from its start as stamped in the file.

    realtime=True waits so frames arrive no faster than they were recorded; a slow consumer
    falls behind but loses nothing."""

    def __init__(self, path: Path | str, realtime: bool = False):
        self.path, self.realtime = str(path), realtime

    def frames(self) -> Iterator[Frame]:
        capture = cv2.VideoCapture(self.path)
        if not capture.isOpened():
            raise OSError(f"cannot open video: {self.path}")
        try:
            start, index = time.monotonic(), 0
            while True:
                ok, image = capture.read()
                if not ok:
                    return
                t = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
                if self.realtime:
                    time.sleep(max(0, start + t - time.monotonic()))
                yield index, t, image
                index += 1
        finally:
            capture.release()


class RTSPSource:
    """The newest frame of a live stream; reconnects forever until close().

    A background thread reads continuously and keeps one frame, so a slow consumer skips frames
    instead of building a queue. frame_index counts every frame received, so gaps show skips.
    t is Unix time: the stream's own timestamps, anchored to the clock on each connection.
    ${VAR} in the URL is filled from the environment, keeping passwords out of the config."""

    def __init__(self, url: str, timeout: float = 5.0, max_backoff: float = 5.0):
        self.url, self.timeout, self.max_backoff = url, timeout, max_backoff
        self.reconnects = 0
        self._latest: Frame | None = None
        self._new = threading.Condition()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def frames(self) -> Iterator[Frame]:
        """One consumer only."""
        if self._thread is None:
            self._thread = threading.Thread(target=self._read, daemon=True)
            self._thread.start()
        while True:
            with self._new:
                self._new.wait_for(lambda: self._latest is not None or self._stop.is_set())
                if self._stop.is_set():
                    return
                frame, self._latest = self._latest, None
            yield frame

    def close(self) -> None:
        self._stop.set()
        with self._new:
            self._new.notify_all()
        if self._thread:
            self._thread.join(self.timeout * 2 + 1)

    def __enter__(self) -> "RTSPSource":
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def _open(self) -> cv2.VideoCapture:
        # TCP avoids the smeared frames that lost UDP packets cause.
        os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")
        ms = int(self.timeout * 1000)
        return cv2.VideoCapture(os.path.expandvars(self.url), cv2.CAP_FFMPEG,
                                [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, ms, cv2.CAP_PROP_READ_TIMEOUT_MSEC, ms])

    def _read(self) -> None:
        index, last_t, backoff, connected_before = 0, 0.0, 0.5, False
        while not self._stop.is_set():
            capture = self._open()
            anchor = None
            while not self._stop.is_set():
                ok, image = capture.read()
                if not ok:
                    break
                now, position = time.time(), capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
                if anchor is None:
                    log.info("connected: %s", redact(self.url))
                    self.reconnects += connected_before
                    connected_before, backoff = True, 0.5
                # A frame can arrive late but never early, so the smallest offset is the closest one
                # (opening a stream delivers a burst). Start again if it falls 2 s behind.
                if anchor is None or now - position - anchor > 2:
                    anchor = now - position
                anchor = min(anchor, now - position)
                last_t = max(anchor + position, last_t + 1e-3)  # t never goes backwards
                with self._new:
                    self._latest = (index, last_t, image)
                    self._new.notify()
                index += 1
            capture.release()
            if not self._stop.is_set():
                log.warning("stream lost, retrying in %.1f s: %s", backoff, redact(self.url))
                self._stop.wait(backoff)
                backoff = min(backoff * 2, self.max_backoff)


def open_source(source: str, realtime: bool = False) -> FileSource | RTSPSource:
    """A Camera.source from the config: a URL is live, anything else is a file."""
    return RTSPSource(source) if "://" in source else FileSource(source, realtime)
