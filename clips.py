"""Evidence clips: 5 s before to 5 s after an event, with heads pixelated.

No face recognition and no face model: the top of every detected person box is pixelated, which also
covers faces turned away or half hidden. A person missed for a short spell while staying put is bridged; one the detector never sees, or misses
while walking for more than a moment, is NOT covered. Pass a BlurDetector."""
import shutil
import subprocess
from collections import deque
from collections.abc import Iterable, Iterator
from functools import cache, lru_cache
from pathlib import Path

import cv2
import numpy as np
import torch
from torchvision.ops import box_iou, nms

from krisha.contracts import Detector, Event, camera_dir
from krisha.detect import PersonDetector
from krisha.sources import FileSource

PAD = 5.0  # seconds either side of the event
ENCODERS = ("h264_videotoolbox", "h264_nvenc", "libopenh264")  # not libx264: GPL (D-02)


def head_region(box, width: int, height: int) -> tuple[int, int, int, int] | None:
    """The top of a person box. Upright people: 30%. Wide boxes (bending, sitting): 55%."""
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    share = 0.3 if h > 1.5 * w else 0.55
    region = (max(int(x1 - 0.05 * w), 0), max(int(y1 - 0.05 * h), 0),
              min(int(np.ceil(x2 + 0.05 * w)), width), min(int(np.ceil(y1 + share * h)), height))
    return region if region[2] > region[0] and region[3] > region[1] else None


def pixelate(image: np.ndarray, boxes) -> np.ndarray:
    """Replace each head region with blocks an eighth of its width."""
    out = image.copy()
    for box in boxes:
        region = head_region(box, image.shape[1], image.shape[0])
        if region is None:
            continue
        x1, y1, x2, y2 = region
        block = max((x2 - x1) // 8, 8)
        part = out[y1:y2, x1:x2]
        small = cv2.resize(part, (max((x2 - x1) // block, 1), max((y2 - y1) // block, 1)),
                           interpolation=cv2.INTER_AREA)
        out[y1:y2, x1:x2] = cv2.resize(small, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)
    return out


@lru_cache(maxsize=1)
def encoder() -> str:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed")
    for name in ENCODERS:
        test = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=640x360:d=0.2",
                               "-c:v", name, "-f", "null", "-"], capture_output=True)
        if test.returncode == 0:
            return name
    raise RuntimeError(f"no usable H.264 encoder among {ENCODERS}")


def covering(samples: list[list], k: int, hold: int) -> list:
    """Boxes to blur at sample k: those seen just before, at and after it, plus any that were at the
    same place both earlier and later (within `hold` samples), which bridges a short missed spell."""
    def gather(part) -> list:
        return [box for boxes in part for box in boxes]

    near = gather(samples[max(k - 1, 0):k + 2])
    earlier = gather(samples[max(k - hold, 0):max(k - 1, 0)])
    later = gather(samples[k + 2:k + hold + 1])
    if not earlier or not later:
        return near
    overlaps = box_iou(torch.tensor(earlier).float(), torch.tensor(later).float()) > 0.3
    bridged = [box for box, ok in zip(earlier, overlaps.any(1).tolist()) if ok] + \
              [box for box, ok in zip(later, overlaps.any(0).tolist()) if ok]
    if not bridged:
        return near
    boxes = torch.tensor(bridged).float()
    keep = nms(boxes, torch.ones(len(boxes)), 0.8)  # many samples hold nearly the same box
    return near + [bridged[i] for i in keep.tolist()]


def _blurred(frames: Iterable[tuple[int, float, np.ndarray]], detector: Detector, camera_id: str,
             every: int, hold: int) -> Iterator[np.ndarray]:
    """Detect on every `every`-th frame and hold frames back until `hold` later samples are known."""
    waiting: deque[list[np.ndarray]] = deque()  # one group per sample: that frame and the ones after it
    samples: list[list] = []
    done, last = 0, None

    @cache
    def cover(k: int) -> tuple:  # only called once the samples it needs are in
        return tuple(covering(samples, k, hold))

    def release(k: int) -> Iterator[np.ndarray]:
        for n, image in enumerate(waiting.popleft()):
            boxes = cover(k)
            if n:  # between two samples: cover what either of them covers
                boxes += cover(min(k + 1, len(samples) - 1))
            yield pixelate(image, dict.fromkeys(boxes))

    for count, (index, t, image) in enumerate(frames):
        last = index, t, image
        if count % every == 0:
            samples.append([d.box for d in detector.detect(image, camera_id, index, t)])
            waiting.append([image])
            while len(samples) - done > hold + 1:  # cover(done + 1) needs done + 1 + hold
                yield from release(done)
                done += 1
        else:
            waiting[-1].append(image)
    if last is None:
        return
    if len(waiting[-1]) > 1:  # sample the final frame so the tail is covered from both sides
        samples.append([d.box for d in detector.detect(last[2], camera_id, last[0], last[1])])
    while waiting:
        yield from release(done)
        done += 1


class BlurDetector(PersonDetector):
    """For hiding heads, extra boxes are harmless and missed ones are not: keep overlapping boxes."""
    nms_iou = 0.8


def write_clip(path: Path | str, frames: Iterable[tuple[int, float, np.ndarray]], fps: float,
               detector: Detector, camera_id: str, every: int = 3, hold_s: float = 2.0) -> int:
    """Blur and encode frames (from a file or a live buffer) as H.264 mp4. Returns the frame count."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part.mp4")
    process, count = None, 0
    try:
        for image in _blurred(frames, detector, camera_id, every, max(round(hold_s * fps / every), 1)):
            if process is None:
                height, width = image.shape[:2]
                process = subprocess.Popen(
                    ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                     "-s", f"{width}x{height}", "-r", str(fps), "-i", "-", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                     "-c:v", encoder(), "-b:v", "6M", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                     str(partial)], stdin=subprocess.PIPE)
            process.stdin.write(image.tobytes())
            count += 1
        if process is None:
            raise ValueError("no frames in the requested time range")
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("ffmpeg failed to encode the clip")
        partial.replace(path)  # a half-written clip never appears under the final name
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait()
        partial.unlink(missing_ok=True)
    return count


def clip_event(event: Event, source_path: Path | str, out_dir: Path | str, detector: Detector,
               pad: float = PAD) -> Event:
    """Cut the event's clip from a recorded file. Returns the event with the clip added to evidence."""
    start, end = max(event.t_start - pad, 0.0), event.t_end + pad
    capture = cv2.VideoCapture(str(source_path))
    fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    capture.release()

    def wanted():
        for index, t, image in FileSource(source_path).frames():
            if t > end + 1e-3:
                return
            if t >= start - 1e-3:
                yield index, t, image

    path = camera_dir(out_dir, event.run_id, event.camera_id) / "clips" / f"{event.event_id}.mp4"
    write_clip(path, wanted(), fps, detector, event.camera_id)
    relative = path.relative_to(out_dir).as_posix()
    return Event.model_validate(event.model_dump() | {"evidence": [*event.evidence, relative]})
