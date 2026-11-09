"""A private, versioned transactional ledger; execution facts never grant authority."""
import os
import sqlite3
import stat
from pathlib import Path
from contextlib import contextmanager
from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical, loads, digest


class Ledger:
    def __init__(self, directory: Path, *, existing_only=False):
        self.directory = Path(os.path.abspath(directory))
        if self.directory.is_symlink():
            raise EOSValidationError("State directory cannot be a symlink", "denied")
        if not existing_only:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.directory = self.directory.resolve(strict=True)
        mode = self.directory.stat()
        if mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) & 0o077:
            raise EOSValidationError("State directory must be private to its local owner", "denied")
        self.path = self.directory / "state.sqlite3"
        if self.path.is_symlink():
            raise EOSValidationError("Ledger cannot be a symlink", "denied")
        flags = os.O_RDWR | os.O_NOFOLLOW
        fd = os.open(self.path, flags if existing_only else flags | os.O_CREAT, 0o600)
        os.close(fd)
        if self.path.stat().st_uid != os.getuid() or stat.S_IMODE(self.path.stat().st_mode) & 0o077:
            raise EOSValidationError("Ledger must be private", "denied")
        database = self.path.as_uri() + "?mode=rw" if existing_only else self.path
        self.db = sqlite3.connect(database, uri=existing_only, timeout=5, isolation_level=None)
        try:
            self.db.row_factory = sqlite3.Row
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA synchronous=FULL")
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1) or existing_only and version != 1:
                self.db.close()
                raise EOSValidationError("Unsupported state schema; stop and restore a compatible backup")
            if version == 0:
                if self.db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone():
                    self.db.close()
                    raise EOSValidationError("Refusing unversioned existing database")
                self.db.executescript('''BEGIN IMMEDIATE;
                    CREATE TABLE snapshots (id TEXT PRIMARY KEY, root TEXT NOT NULL, config_path TEXT NOT NULL, payload TEXT NOT NULL);
                    CREATE TABLE work (initiative TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL REFERENCES snapshots(id), state TEXT NOT NULL, generation INTEGER NOT NULL, binding TEXT, question TEXT);
                    CREATE TABLE attempts (id TEXT PRIMARY KEY, initiative TEXT NOT NULL REFERENCES work(initiative), state TEXT NOT NULL, payload TEXT NOT NULL);
                    CREATE UNIQUE INDEX active_attempt ON attempts(initiative) WHERE state IN ('intent-recorded','dispatched','result-received','outcome-uncertain');
                    CREATE TABLE events (sequence INTEGER PRIMARY KEY AUTOINCREMENT, initiative TEXT NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL);
                    CREATE TABLE decisions (id TEXT PRIMARY KEY, initiative TEXT NOT NULL, payload TEXT NOT NULL);
                    PRAGMA user_version=1; COMMIT;''')
        except BaseException as exc:
            self.db.close()
            if isinstance(exc, sqlite3.Error):
                raise EOSValidationError("Controller database unavailable or invalid", "unavailable") from exc
            raise

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def event(self, initiative, kind, payload):
        cursor = self.db.execute("INSERT INTO events(initiative,kind,payload) VALUES (?,?,?)",
                                 (initiative, kind, canonical(payload)))
        return cursor.lastrowid

    def save_snapshot(self, root, config_path, payload):
        ident = digest(payload)
        with self.transaction():
            self.db.execute("INSERT OR IGNORE INTO snapshots VALUES(?,?,?,?)", (ident, str(root), config_path, canonical(payload)))
            self.event(payload["initiative_id"], "snapshot", {"snapshot_id": ident})
        return ident

    def snapshot(self, ident):
        row = self.db.execute("SELECT * FROM snapshots WHERE id=?", (ident,)).fetchone()
        if not row:
            raise EOSValidationError("Unknown snapshot")
        data = loads(row["payload"])
        if digest(data) != ident:
            raise EOSValidationError("Snapshot integrity failure", "conflicting-authority")
        return {**dict(row), "payload": data}

    def work(self, initiative):
        row = self.db.execute("SELECT * FROM work WHERE initiative=?", (initiative,)).fetchone()
        if not row:
            raise EOSValidationError("Initiative has not been started")
        return dict(row)

    def export(self, initiative):
        work = self.work(initiative)
        return {"schema_version": 1, "work": work,
                "events": [{**dict(r), "payload": loads(r["payload"])} for r in self.db.execute("SELECT * FROM events WHERE initiative=? ORDER BY sequence", (initiative,))],
                "attempts": [{**dict(r), "payload": loads(r["payload"])} for r in self.db.execute("SELECT * FROM attempts WHERE initiative=? ORDER BY rowid", (initiative,))]}
