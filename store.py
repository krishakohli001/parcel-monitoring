"""Events in SQLite (data/out/events.db). One connection per call, so any thread may use it."""
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from krisha.contracts import Event

REVIEWED = ("confirmed", "rejected", "unsure")


class EventStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._run("CREATE TABLE IF NOT EXISTS events (event_id TEXT PRIMARY KEY, run_id TEXT, camera_id TEXT,"
                  " type TEXT, status TEXT, t_start REAL, data TEXT)")

    def _run(self, sql: str, values: tuple = ()) -> list[tuple]:
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            return db.execute(sql, values).fetchall()

    @staticmethod
    def _row(e: Event) -> tuple:
        return e.run_id, e.camera_id, e.type, e.status, e.t_start, e.model_dump_json(), e.event_id

    def add(self, event: Event) -> None:
        """A repeated event_id raises sqlite3.IntegrityError, so a review is never overwritten."""
        self._run("INSERT INTO events (run_id, camera_id, type, status, t_start, data, event_id)"
                  " VALUES (?,?,?,?,?,?,?)", self._row(event))

    def get(self, event_id: str) -> Event:
        rows = self._run("SELECT data FROM events WHERE event_id = ?", (event_id,))
        if not rows:
            raise KeyError(event_id)
        return Event.model_validate_json(rows[0][0])

    def list(self, *, run_id: str | None = None, camera_id: str | None = None, type: str | None = None,
             status: str | None = None) -> list[Event]:
        """Oldest first."""
        wanted = {k: v for k, v in dict(run_id=run_id, camera_id=camera_id, type=type, status=status).items()
                  if v is not None}
        where = " WHERE " + " AND ".join(f"{k} = ?" for k in wanted) if wanted else ""
        rows = self._run(f"SELECT data FROM events{where} ORDER BY t_start, event_id", tuple(wanted.values()))
        return [Event.model_validate_json(r[0]) for r in rows]

    def review(self, event_id: str, status: str, note: str | None = None) -> Event:
        """A person's decision. Reviewing again replaces the earlier one."""
        if status not in REVIEWED:
            raise ValueError(f"status must be one of {REVIEWED}")
        event = Event.model_validate(
            self.get(event_id).model_dump() | {"status": status, "review_note": note, "reviewed_at": time.time()})
        self._run("UPDATE events SET run_id=?, camera_id=?, type=?, status=?, t_start=?, data=? WHERE event_id=?",
                  self._row(event))
        return event
