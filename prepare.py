"""Make the camera-wall videos: every configured clip with heads pixelated, scaled down.

    uv run python -m krisha.web.prepare

The dashboard serves only these copies, never the raw footage. Blurring is the same best-effort
head pixelation as the evidence clips (krisha.clips)."""
import argparse
import subprocess
import time
from pathlib import Path

import cv2

from krisha.clips import BlurDetector, encoder, write_clip
from krisha.config import load_config
from krisha.contracts import Detector
from krisha.sources import FileSource

WIDTH = 640  # eleven of these decode together comfortably


def wall_path(out_dir: Path | str, camera_id: str) -> Path:
    return Path(out_dir) / "web" / "wall" / f"{camera_id}.mp4"


def prepare_camera(camera_id: str, source: str, target: Path, detector: Detector) -> int:
    capture = cv2.VideoCapture(source)
    fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    capture.release()
    full = target.with_suffix(".full.mp4")
    small = target.with_suffix(".small.mp4")
    try:
        count = write_clip(full, FileSource(source).frames(), fps, detector, camera_id)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(full), "-vf", f"scale={WIDTH}:-2",
                        "-c:v", encoder(), "-b:v", "1M", "-g", str(round(fps)), "-pix_fmt", "yuv420p", "-an",
                        "-movflags", "+faststart", str(small)], check=True)
        small.replace(target)
    finally:
        full.unlink(missing_ok=True)
        small.unlink(missing_ok=True)
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="remake copies that already exist")
    args = parser.parse_args()
    config = load_config()
    detector = None
    for camera in config.cameras:
        target = wall_path(config.out_dir, camera.id)
        if "://" in camera.source or (target.exists() and not args.force):
            print(f"{camera.id}: skipped", flush=True)
            continue
        detector = detector or BlurDetector()
        start = time.monotonic()
        count = prepare_camera(camera.id, camera.source, target, detector)
        print(f"{camera.id}: {count} frames in {time.monotonic() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
