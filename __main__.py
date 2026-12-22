"""Run the dashboard on this machine only.

    uv run python -m krisha.web            # real events in data/out/events.db
    uv run python -m krisha.web --sample   # a fresh copy of the fake P1.3 events
"""
import argparse
import shutil
from pathlib import Path

import uvicorn

from krisha.config import load_config
from krisha.store import EventStore
from krisha.web.app import create_app

HOST = "127.0.0.1"  # not configurable: there is no login, so this must not be reachable from the network


def sample_copy(out_dir: Path) -> Path:
    """Copy the P1.3 demo events (marked unreviewed again), so reviewing them leaves the originals alone."""
    source, target = out_dir / "p13-demo", out_dir / "web" / "sample"
    if not (source / "events.db").is_file():
        raise SystemExit(f"no sample events in {source}")
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(source / "demo", target / "demo")
    store = EventStore(target / "events.db")
    for event in EventStore(source / "events.db").list():
        fresh = event.model_dump() | {"status": "new", "reviewed_at": None, "review_note": None}
        store.add(type(event).model_validate(fresh))
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--tracks-run", default="p12", help="run whose tracks.jsonl the wall draws")
    parser.add_argument("--sample", action="store_true", help="show fake sample events instead of real ones")
    args = parser.parse_args()
    config = load_config()
    root = sample_copy(Path(config.out_dir)) if args.sample else Path(config.out_dir)
    app = create_app(config, EventStore(root / "events.db"), root, args.tracks_run)
    uvicorn.run(app, host=HOST, port=args.port)


if __name__ == "__main__":
    main()
