"""Repeated burst admission, concurrent audit and durable SQLite persistence benchmark."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
import random
import statistics
import sys
import tempfile
from threading import Event
from time import perf_counter, sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.stress import records
from src.queue import AuditQueue, QueueFull, configuration, work_once
from src.policies import load_policy
from src.pipeline.audit import ENGINE_VERSION


def interval(values):
    rng = random.Random(423)
    means = sorted(
        statistics.mean(rng.choices(values, k=len(values))) for _ in range(2000)
    )
    return [means[50], means[1949]]


def main():
    policy = load_policy(ROOT / "policies/general.yaml")
    runs = []
    # Alternating orders reduce a fixed warm-up/order confound.
    for repeat in range(5):
        for workers in (1, 4) if repeat % 2 == 0 else (4, 1):
            for count in (100, 1000):
                with tempfile.TemporaryDirectory(
                    prefix="voiceguard-queue-"
                ) as directory, AuditQueue(
                    Path(directory) / "audit.db", max_pending=32
                ).worker_connection() as queue:
                    done = Event()
                    blocked = 0
                    peak = 0

                    def worker():
                        with queue.worker_connection():
                            while True:
                                if not work_once(queue, policy):
                                    if done.is_set() and not work_once(queue, policy):
                                        return
                                    sleep(0.002)

                    start = perf_counter()
                    with ThreadPoolExecutor(max_workers=workers) as pool:
                        futures = [pool.submit(worker) for _ in range(workers)]
                        try:
                            for payload in records(count):
                                while True:
                                    try:
                                        queue.enqueue(
                                            json.loads(payload), configuration(policy)
                                        )
                                        break
                                    except QueueFull:
                                        if any(
                                            f.done() and f.exception() for f in futures
                                        ):
                                            raise RuntimeError(
                                                "queue worker failed while producer was backpressured"
                                            )
                                        blocked += 1
                                        sleep(0.002)
                                counts = queue.status()["counts"]
                                peak = max(
                                    peak,
                                    counts.get("pending", 0) + counts.get("running", 0),
                                )
                        finally:
                            done.set()
                        for future in futures:
                            future.result()
                    elapsed = perf_counter() - start
                    exported = list(queue.export())
                    assert len(exported) == count
                    assert queue.status()["counts"] == {"done": count}
                    waits = sorted(
                        x["report"]["queue"]["wait_seconds"] for x in exported
                    )
                    runs.append(
                        dict(
                            repeat=repeat,
                            calls=count,
                            workers=workers,
                            seconds=elapsed,
                            calls_per_second=count / elapsed,
                            producer_retries=blocked,
                            peak_pending=peak,
                            p95_queue_to_completion_seconds=waits[
                                int(0.95 * len(waits))
                            ],
                            review_fraction=sum(
                                x["report"]["status"] == "REVIEW" for x in exported
                            )
                            / count,
                            database_bytes=sum(
                                p.stat().st_size
                                for p in Path(directory).glob("audit.db*")
                            ),
                        )
                    )
                    print(json.dumps(runs[-1]), flush=True)
                    (ROOT / "output/queue_benchmark_checkpoint.json").write_text(
                        json.dumps(runs, indent=2)
                    )
    groups = []
    for count in (100, 1000):
        for workers in (1, 4):
            values = [
                r["calls_per_second"]
                for r in runs
                if r["calls"] == count and r["workers"] == workers
            ]
            groups.append(
                dict(
                    calls=count,
                    workers=workers,
                    mean_calls_per_second=statistics.mean(values),
                    bootstrap_mean_95_interval=interval(values),
                    repeats=len(values),
                )
            )
    result = dict(
        engine=ENGINE_VERSION,
        policy_digest=policy.digest,
        python=platform.python_version(),
        platform=platform.platform(),
        runs=runs,
        groups=groups,
        scope="Variable 8-48 turn synthetic calls, burst producer, capacity 32, one/four workers, parsing, offline grounding/audit, durable SQLite WAL FULL result commits. Five repetitions at 1x/10x volume. No model inference. Queue-to-completion includes producer-admitted waiting and processing before commit.",
        limitations="Single host; bootstrap over five repetitions is imprecise and does not cover deployment/domain shift. No semantic capacity claim.",
    )
    (ROOT / "benchmarks/queue_results.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
