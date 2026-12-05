"""Measure real offline audits and bounded JSONL processing at 1x and 10x."""

from dataclasses import asdict
from hashlib import sha256
import json
import os
import platform
from pathlib import Path
import statistics
import sys
import tempfile
from time import perf_counter
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.ingestion import parse_session
from src.pipeline.audit import audit_session
from src.pipeline.batch import audit_jsonl
from src.policies import load_policy


def make_session(index):
    turns = []
    for turn in range(40):
        turns.append(dict(turn_id=f't{turn}',speaker='customer' if turn%2==0 else 'agent',
            text=f'Please explain item {turn}.' if turn%2==0 else f'The explanation for item {turn} is available.',
            start_ms=turn*2500,end_ms=turn*2500+1000))
    return dict(session_id=f'load-{index}',turns=turns)


def main():
    policy = load_policy(ROOT / 'policies/general.yaml')
    latencies = []
    for index in range(250):
        raw = make_session(index)
        start = perf_counter()
        json.dumps(audit_session(parse_session(raw),policy))
        latencies.append((perf_counter()-start)*1000)
    rows = []
    with tempfile.TemporaryDirectory(prefix='voiceguard-benchmark-') as temporary:
        source = Path(temporary) / 'load.jsonl'
        for count in (250,2500):
            with source.open('w',encoding='utf-8') as stream:
                for index in range(count):
                    stream.write(json.dumps(make_session(index))+'\n')
            for workers in (1,4):
                start = perf_counter()
                seen = 0
                for report in audit_jsonl(source,policy,workers=workers):
                    json.dumps(report)
                    seen += 1
                elapsed = perf_counter()-start
                rows.append(dict(sessions=seen,workers=workers,elapsed_seconds=elapsed,
                                 sessions_per_second=seen/elapsed))
        tracemalloc.start()
        for report in audit_jsonl(source,policy,workers=4):
            json.dumps(report)
        _,peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    ordered = sorted(latencies)
    files = sorted(list((ROOT/'src').rglob('*.py'))+list((ROOT/'policies').glob('*.yaml')))
    source_hash = sha256(b''.join(str(p.relative_to(ROOT)).replace('\\','/').encode()+p.read_text(encoding='utf-8-sig').replace('\r\n','\n').encode() for p in files)).hexdigest()
    result = dict(scope='Offline lexical grounding + all nine general-policy checks + JSON serialization. No model or audio inference.',
        python=platform.python_version(),platform=platform.platform(),logical_cpus=os.cpu_count(),
        policy_digest=policy.digest,source_digest=source_hash,turns_per_session=40,
        assumptions='Synthetic repeated-shape English conversations; warm filesystem cache; no network or disk report persistence. Thread workers, not processes.',
        serial_latency_ms=dict(median=statistics.median(latencies),p95=ordered[237],p99=ordered[247]),
        workloads=rows,python_tracemalloc_peak_bytes=peak,
        target_average_calls_per_second=100000/86400,
        limitations='Average target excludes peak arrivals. Synthetic throughput does not establish production capacity. Tracemalloc excludes native memory and is measured in a separate run.')
    (ROOT/'benchmarks/results.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
