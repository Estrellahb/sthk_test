"""模拟远端账本。每次提交以 plan_id 为键，回执与业务行一同提交。"""
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


class Ledger:
    def __init__(self, out: Path):
        self.path = out / "ledger.sqlite3"
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS receipts (
                    plan_id TEXT PRIMARY KEY, receipt TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS disabled (
                    version TEXT PRIMARY KEY, evidence TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    seq INTEGER PRIMARY KEY, timestamp_ns INTEGER, plan_id TEXT,
                    run_id TEXT, event TEXT, detail TEXT
                );
            """)

    @contextmanager
    def db(self):
        conn = sqlite3.connect(self.path, timeout=8)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def commit(self, record: dict) -> dict:
        receipt = {"receipt_id": uuid4().hex, "record": record}
        key = record["plan_id"]
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO receipts VALUES (?,?)",
                       (key, json.dumps(receipt)))
            row = db.execute("SELECT receipt FROM receipts WHERE plan_id=?", (key,)).fetchone()
            return json.loads(row[0])

    def fetch(self, key: str) -> dict | None:
        with self.db() as db:
            row = db.execute("SELECT receipt FROM receipts WHERE plan_id=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def disable(self, version: str, evidence: str) -> None:
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO disabled VALUES (?,?)", (version, evidence))

    def disabled(self) -> set[str]:
        with self.db() as db:
            return {r[0] for r in db.execute("SELECT version FROM disabled")}

    def log(self, plan: str, run: str, event: str, **details) -> str:
        with self.db() as db:
            seq = db.execute("INSERT INTO events VALUES (NULL,?,?,?,?,?)", (
                time.time_ns(), plan, run, event, json.dumps(details, ensure_ascii=False)
            )).lastrowid
        return f"event-{seq}"

    def events(self) -> list[dict]:
        with self.db() as db:
            db.row_factory = sqlite3.Row
            return [{**dict(row), "detail": json.loads(row["detail"])}
                    for row in db.execute("SELECT * FROM events ORDER BY seq")]
