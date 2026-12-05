"""Bounded concurrent JSONL processing with per-record failure isolation."""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json

from src.ingestion import MAX_INPUT_BYTES, _unique_object, _reject_constant, parse_session
from src.pipeline.audit import audit_session


def audit_stream(records, policy, *, workers=4, grounder=None):
    if type(workers) is not int or not 1 <= workers <= 32:
        raise ValueError("workers must be between 1 and 32")

    def process(line_number, payload):
        try:
            raw = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_object,
                             parse_constant=_reject_constant)
            return audit_session(parse_session(raw), policy, grounder)
        except (ValueError, RecursionError) as exc:
            return {"status": "ERROR", "line": line_number, "error": str(exc), "findings": []}

    # Backpressure: at most 2*workers tasks submitted; output preserves source order.
    with ThreadPoolExecutor(max_workers=workers) as executor:
        pending = deque()
        for line_number, line in enumerate(records, 1):
            if len(line) > MAX_INPUT_BYTES:
                raise ValueError(f"JSONL record {line_number} exceeds 10 MiB limit")
            pending.append(executor.submit(process, line_number, line))
            if len(pending) >= 2 * workers:
                yield pending.popleft().result()
        while pending:
            yield pending.popleft().result()


def audit_jsonl(path, policy, *, workers=4, grounder=None):
    with path.open("rb") as source:
        records=iter(lambda:source.readline(MAX_INPUT_BYTES+1),b"")
        yield from audit_stream(records,policy,workers=workers,grounder=grounder)
