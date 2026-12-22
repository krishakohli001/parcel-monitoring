"""Detect and track every configured camera into data/out/<run>/<camera>/tracks.jsonl.

    uv run python -m krisha.pipeline --run NAME [--cameras nv26-0 nv27-0]
"""
import argparse
import json
import time
from itertools import count

from krisha.config import DEFAULT_CONFIG, load_config
from krisha.contracts import Detector, Source, camera_dir, write_jsonl
from krisha.sources import open_source
from krisha.track import IoUTracker


def run_camera(camera_id: str, source: Source, folder, people: Detector, parcels: Detector | None,
               person_every: int = 3, parcel_every: int = 150) -> dict:
    """People every few frames; parcels rarely, since most are static. Returns timing and counts."""
    ids = count()
    jobs = [{"name": "person", "detector": people, "every": person_every, "next": 0, "seconds": 0.0, "calls": 0,
             "tracker": IoUTracker("person", getattr(people, "threshold", 0.3), max_age=2.0, fill=0.5, ids=ids)}]
    if parcels is not None:
        jobs.append({"name": "parcel", "detector": parcels, "every": parcel_every, "next": 0, "seconds": 0.0,
                     "calls": 0, "tracker": IoUTracker("parcel", getattr(parcels, "threshold", 0.1), max_age=30.0,
                                                       fill=12.0, moving=False, ids=ids)})
    path = folder / "tracks.jsonl"
    write_jsonl(path, [])
    start, frames, seen = time.perf_counter(), 0, set()
    for index, t, image in source.frames():
        frames += 1
        for job in jobs:
            if index < job["next"]:  # live sources skip indexes, so no modulo
                continue
            job["next"] = index + job["every"]
            began = time.perf_counter()
            detections = job["detector"].detect(image, camera_id, index, t)
            job["seconds"] += time.perf_counter() - began
            job["calls"] += 1
            points = job["tracker"].update(detections, index, t)
            seen.update((job["name"], p.track_id) for p in points)
            write_jsonl(path, points, append=True)
    wall = time.perf_counter() - start
    stats = {"camera": camera_id, "frames": frames, "wall_s": round(wall, 1), "fps": round(frames / wall, 1)}
    for job in jobs:
        stats[f"{job['name']}_calls"] = job["calls"]
        stats[f"{job['name']}_ms"] = round(1000 * job["seconds"] / max(job["calls"], 1))
        stats[f"{job['name']}_tracks"] = sum(1 for name, _ in seen if name == job["name"])
    return stats


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", required=True, help="name of the output folder under data/out/")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--cameras", nargs="*", help="camera ids (default: all)")
    parser.add_argument("--person-every", type=int, default=3, help="frames between person detections")
    parser.add_argument("--parcel-every", type=int, default=150, help="frames between parcel detections")
    args = parser.parse_args(argv)

    from krisha.detect import ParcelDetector, PersonDetector
    config = load_config(args.config)
    cameras = [config.camera(c) for c in args.cameras] if args.cameras else config.cameras
    people, parcels = PersonDetector(), ParcelDetector()
    all_stats = []
    for camera in cameras:
        stats = run_camera(camera.id, open_source(camera.source), camera_dir(config.out_dir, args.run, camera.id),
                           people, parcels, args.person_every, args.parcel_every)
        all_stats.append(stats)
        print(json.dumps(stats), flush=True)
    with open(f"{config.out_dir}/{args.run}/stats.json", "w") as f:
        json.dump(all_stats, f, indent=1)


if __name__ == "__main__":
    main()
