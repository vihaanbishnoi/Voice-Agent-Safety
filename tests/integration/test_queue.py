from concurrent.futures import ThreadPoolExecutor
import pytest
from src.queue import AuditQueue, QueueFull

PAYLOAD = {"session_id": "a", "turns": [{"speaker": "agent", "text": "hello"}]}


def test_duplicate_enqueue_and_backpressure(tmp_path):
    q = AuditQueue(tmp_path / "q.db", max_pending=1)
    first = q.enqueue(PAYLOAD, {})
    assert q.enqueue(PAYLOAD, {}) == first
    with pytest.raises(QueueFull):
        q.enqueue(dict(PAYLOAD, session_id="b"), {})


def test_two_workers_cannot_claim_same_job(tmp_path):
    q = AuditQueue(tmp_path / "q.db")
    q.enqueue(PAYLOAD, {})
    with ThreadPoolExecutor(2) as pool:
        jobs = list(pool.map(lambda _: q.claim(), range(2)))
    assert sum(j is not None for j in jobs) == 1


def test_expired_worker_cannot_overwrite_new_result(tmp_path):
    q = AuditQueue(tmp_path / "q.db")
    q.enqueue(PAYLOAD, {}, now=0)
    old = q.claim(lease_seconds=1, now=0)
    # Reopen simulates process restart; old lease is recoverable.
    restarted = AuditQueue(tmp_path / "q.db")
    new = restarted.claim(now=2)
    assert new["attempts"] == 2
    assert not q.finish(old, {"status": "FAIL"}, now=3)
    assert restarted.finish(new, {"status": "REVIEW"}, now=3)
    assert list(q.export())[0]["report"]["status"] == "REVIEW"


def test_retry_limit_and_review_history(tmp_path):
    q = AuditQueue(tmp_path / "q.db")
    q.enqueue(PAYLOAD, {})
    for i in range(3):
        job = q.claim()
        assert q.finish(job, error="temporary failure")
    assert q.status()["counts"] == {"dead": 1}
    assert q.claim() is None
    q.enqueue(dict(PAYLOAD, session_id="ok"), {})
    job = q.claim()
    q.finish(job, {"status": "REVIEW"})
    q.review(job["id"], "reviewer", "escalated", "Needs a second opinion")
    q.review(job["id"], "reviewer", "confirmed", "Backend evidence received")
    report = list(q.export())[0]
    assert len(report["reviews"]) == 2
    assert (
        report["report"]["status"] == "REVIEW"
    )  # Review never rewrites original inference.


def test_expired_result_rejected_even_before_reclaim(tmp_path):
    q = AuditQueue(tmp_path / "q.db")
    q.enqueue(PAYLOAD, {}, now=0)
    job = q.claim(lease_seconds=1, now=0)
    assert not q.finish(job, {}, now=1)


@pytest.mark.parametrize("suffix", ["", "-wal", "-shm", "-journal"])
def test_export_rejects_database_and_journals(tmp_path, monkeypatch, suffix):
    import sys
    from src.queue import main

    database = tmp_path / "q.db"
    monkeypatch.setattr(
        sys,
        "argv",
        ["queue", "--db", str(database), "export", "--output", str(database) + suffix],
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2


def test_connection_reuse_rolls_back_errors_and_closes_scope(tmp_path):
    import sqlite3

    q = AuditQueue(tmp_path / "q.db", max_pending=1)
    with q.worker_connection():
        with q.connect() as first:
            pass
        q.enqueue(PAYLOAD, {})
        with pytest.raises(QueueFull):
            q.enqueue(dict(PAYLOAD, session_id="second"), {})
        # A rejected transaction must not poison the cached connection.
        assert q.claim() is not None
        with q.connect() as second:
            assert first is second
    with pytest.raises(sqlite3.ProgrammingError):
        first.execute("SELECT 1")


def test_cached_connections_are_isolated_between_threads(tmp_path):
    from threading import Barrier

    q = AuditQueue(tmp_path / "q.db")
    barrier = Barrier(2)

    def inspect(_):
        with q.worker_connection():
            with q.connect() as db:
                barrier.wait(timeout=5)
                return id(db)

    with ThreadPoolExecutor(2) as pool:
        identities = list(pool.map(inspect, range(2)))
    assert len(set(identities)) == 2
