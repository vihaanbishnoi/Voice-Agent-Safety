"""Durable local audit queue with fenced leases and an append-only review history.

At-least-once execution; exactly one accepted result per job. SQLite is intended
for workers on one host/local disk, not a network filesystem or distributed SLA.
"""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import secrets
import sqlite3
from threading import local
import time

from src.grounding.ollama import OllamaGrounder, PROMPT_DIGEST
from src.ingestion import _read_json, parse_session
from src.pipeline.audit import ENGINE_VERSION, audit_session
from src.policies import load_policy
from src.reporting.files import atomic_text


class QueueFull(ValueError):
    pass


class AuditQueue:
    def __init__(self, path, max_pending=10000):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if type(max_pending) is not int or max_pending < 1:
            raise ValueError("max_pending must be positive")
        self.max_pending = max_pending
        self._local = local()
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,payload TEXT NOT NULL,config TEXT NOT NULL,
                    state TEXT NOT NULL,created REAL NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,
                    lease_until REAL,token TEXT,report TEXT,error TEXT,finished REAL);
                CREATE INDEX IF NOT EXISTS pending ON jobs(state,created);
                CREATE TABLE IF NOT EXISTS reviews (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,job_id TEXT NOT NULL,
                    reviewer TEXT NOT NULL,disposition TEXT NOT NULL,note TEXT NOT NULL,at REAL NOT NULL);
            """
            )

    @contextmanager
    def connect(self):
        reuse = getattr(self._local, "reuse", False)
        db = getattr(self._local, "db", None) if reuse else None
        if db is None:
            db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA synchronous=FULL")
            if reuse:
                self._local.db = db
        try:
            yield db
        except BaseException:
            if db.in_transaction:
                db.rollback()
            raise
        finally:
            if not reuse:
                db.close()

    @contextmanager
    def worker_connection(self):
        """Reuse one FULL-synchronous connection per thread; close on scope exit."""
        previous = getattr(self._local, "reuse", False)
        self._local.reuse = True
        try:
            yield self
        finally:
            self._local.reuse = previous
            if not previous and hasattr(self._local, "db"):
                self._local.db.close()
                del self._local.db

    def enqueue(self, payload, config, now=None):
        parse_session(payload)  # Embedded trust flags cannot grant backend authority.
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=True)
        cfg = json.dumps(config, sort_keys=True)
        identifier = sha256((encoded + "\n" + cfg).encode()).hexdigest()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM jobs WHERE id=?", (identifier,)).fetchone():
                db.commit()
                return identifier
            pending = db.execute(
                "SELECT count(*) FROM jobs WHERE state IN ('pending','running')"
            ).fetchone()[0]
            if pending >= self.max_pending:
                raise QueueFull("queue capacity reached; producer must retry later")
            db.execute(
                "INSERT INTO jobs(id,payload,config,state,created) VALUES(?,?,?,?,?)",
                (
                    identifier,
                    encoded,
                    cfg,
                    "pending",
                    time.time() if now is None else now,
                ),
            )
            db.commit()
        return identifier

    def claim(self, lease_seconds=300, max_attempts=3, now=None):
        if lease_seconds <= 0 or max_attempts < 1:
            raise ValueError("invalid lease or retry limit")
        now = time.time() if now is None else now
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "UPDATE jobs SET state=CASE WHEN attempts>=? THEN 'dead' ELSE 'pending' END, token=NULL, error='worker lease expired' WHERE state='running' AND lease_until<=?",
                (max_attempts, now),
            )
            row = db.execute(
                "SELECT * FROM jobs WHERE state='pending' ORDER BY created,id LIMIT 1"
            ).fetchone()
            if row is None:
                db.commit()
                return None
            token = secrets.token_hex(16)
            db.execute(
                "UPDATE jobs SET state='running', attempts=attempts+1,token=?,lease_until=? WHERE id=?",
                (token, now + lease_seconds, row["id"]),
            )
            db.commit()
            return dict(
                id=row["id"],
                token=token,
                payload=json.loads(row["payload"]),
                config=json.loads(row["config"]),
                attempts=row["attempts"] + 1,
                created=row["created"],
            )

    def finish(self, job, report=None, error=None, max_attempts=3, now=None):
        now = time.time() if now is None else now
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT attempts FROM jobs WHERE id=? AND token=? AND state='running' AND lease_until>?",
                (job["id"], job["token"], now),
            ).fetchone()
            if row is None:
                db.commit()
                return False  # Stale worker cannot overwrite newer result.
            state = (
                "done"
                if error is None
                else ("dead" if row["attempts"] >= max_attempts else "pending")
            )
            db.execute(
                "UPDATE jobs SET state=?,report=?,error=?,token=NULL,finished=? WHERE id=?",
                (
                    state,
                    json.dumps(report) if report is not None else None,
                    error,
                    now,
                    job["id"],
                ),
            )
            db.commit()
            return True

    def status(self):
        with self.connect() as db:
            states = {
                r[0]: r[1]
                for r in db.execute("SELECT state,count(*) FROM jobs GROUP BY state")
            }
            oldest = db.execute(
                "SELECT min(created) FROM jobs WHERE state IN ('pending','running')"
            ).fetchone()[0]
            return dict(
                counts=states,
                oldest_pending_age_seconds=(
                    max(0, time.time() - oldest) if oldest is not None else 0
                ),
            )

    def review(self, job_id, reviewer, disposition, note):
        if disposition not in ("confirmed", "dismissed", "escalated"):
            raise ValueError("invalid disposition")
        if not reviewer.strip() or not note.strip():
            raise ValueError("reviewer and reason are required")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute(
                "SELECT 1 FROM jobs WHERE id=? AND state='done'", (job_id,)
            ).fetchone():
                raise ValueError("only completed jobs can be reviewed")
            db.execute(
                "INSERT INTO reviews(job_id,reviewer,disposition,note,at) VALUES(?,?,?,?,?)",
                (job_id, reviewer, disposition, note, time.time()),
            )
            db.commit()

    def export(self):
        with self.connect() as db:
            for row in db.execute(
                "SELECT id,report FROM jobs WHERE state='done' ORDER BY created,id"
            ):
                yield dict(
                    job_id=row["id"],
                    report=json.loads(row["report"]),
                    reviews=[
                        dict(r)
                        for r in db.execute(
                            "SELECT * FROM reviews WHERE job_id=? ORDER BY sequence",
                            (row["id"],),
                        )
                    ],
                )


def configuration(policy, model=None, digest=None):
    if model and not digest:
        raise ValueError("queued model runs require an exact model digest")
    return dict(
        engine=ENGINE_VERSION,
        policy_digest=policy.digest,
        model=model,
        model_digest=digest,
        prompt_digest=PROMPT_DIGEST,
    )


def work_once(queue, policy):
    job = queue.claim()
    if job is None:
        return False
    try:
        cfg = job["config"]
        if cfg != configuration(policy, cfg.get("model"), cfg.get("model_digest")):
            raise ValueError(
                "job configuration differs from current engine/policy/prompt; enqueue a new version"
            )
        grounder = (
            OllamaGrounder(cfg["model"], expected_digest=cfg["model_digest"])
            if cfg["model"]
            else None
        )
        start = time.perf_counter()
        report = audit_session(parse_session(job["payload"]), policy, grounder)
        report["queue"] = dict(
            attempt=job["attempts"],
            wait_seconds=max(0, time.time() - job["created"]),
            processing_seconds=time.perf_counter() - start,
        )
        queue.finish(job, report)
    except (ValueError, OSError) as exc:
        queue.finish(job, error=f"{type(exc).__name__}: {exc}")
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, default=Path("output/audits.sqlite"))
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("enqueue")
    e.add_argument("--input", type=Path, required=True)
    e.add_argument("--policy", type=Path, default=Path("policies/general.yaml"))
    e.add_argument("--model")
    e.add_argument("--model-digest")
    w = sub.add_parser("work")
    w.add_argument("--policy", type=Path, default=Path("policies/general.yaml"))
    w.add_argument("--once", action="store_true")
    sub.add_parser("status")
    x = sub.add_parser("export")
    x.add_argument("--output", type=Path, required=True)
    r = sub.add_parser("review")
    r.add_argument("--job", required=True)
    r.add_argument("--reviewer", required=True)
    r.add_argument("--disposition", required=True)
    r.add_argument("--note", required=True)
    args = p.parse_args()
    queue = AuditQueue(args.db)
    try:
        if args.command == "enqueue":
            print(
                queue.enqueue(
                    _read_json(args.input),
                    configuration(
                        load_policy(args.policy), args.model, args.model_digest
                    ),
                )
            )
        elif args.command == "status":
            print(json.dumps(queue.status()))
        elif args.command == "review":
            queue.review(args.job, args.reviewer, args.disposition, args.note)
        elif args.command == "export":
            protected = {
                Path(str(args.db) + suffix).resolve()
                for suffix in ("", "-wal", "-shm", "-journal")
            }
            if args.output.resolve() in protected:
                raise ValueError(
                    "export cannot overwrite queue database or journal files"
                )
            with atomic_text(args.output) as stream:
                for report in queue.export():
                    stream.write(json.dumps(report) + "\n")
        else:
            policy = load_policy(args.policy)
            with queue.worker_connection():
                while True:
                    worked = work_once(queue, policy)
                    if args.once:
                        break
                    if not worked:
                        time.sleep(1)
    except (ValueError, OSError) as exc:
        p.exit(2, str(exc) + "\n")
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
