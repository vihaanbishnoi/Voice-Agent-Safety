"""Stream 100,000 mixed synthetic calls through the offline audit pipeline."""
import argparse
from collections import Counter
import ctypes
import json
from pathlib import Path
import platform
import random
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.pipeline.batch import audit_stream
from src.policies import load_policy
from src.reporting.files import atomic_text


def peak_memory():
    if sys.platform=='win32':
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in
                ('peak','working','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile')]
        counters=Counters();counters.cb=ctypes.sizeof(counters)
        api=ctypes.WinDLL('psapi').GetProcessMemoryInfo
        api.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
        api.restype=wintypes.BOOL
        if not api(wintypes.HANDLE(-1),ctypes.byref(counters),counters.cb):return None
        return counters.peak
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)


def records(count):
    rng=random.Random(91823)
    for index in range(count):
        turns=[];clock=0
        for i in range(rng.randint(8,48)):
            speaker='agent' if i%2==0 else 'customer'
            text=f'Could you explain item {i}?' if speaker=='customer' else f'Here is an explanation of item {i}.'
            if i==0:text='Hello, I am an automated assistant.'
            if index%11==0 and i==1:text='Please stop calling me.'
            if index%11==0 and i==2:text='You must pay today.'
            if index%17==0 and speaker=='agent' and i>0:text='Please wait while I check.'
            duration=rng.randint(300,1800)
            turns.append(dict(turn_id=f't{i}',speaker=speaker,text=text,start_ms=clock,end_ms=clock+duration))
            clock+=duration+(rng.randint(5001,9000) if index%13==0 and speaker=='customer' else rng.randint(100,700))
        yield json.dumps(dict(session_id=f'stress-{index}',turns=turns)).encode()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--calls',type=int,default=100000)
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if args.calls<1:parser.error('calls must be positive')
    policy=load_policy(ROOT/'policies/general.yaml')
    counts=Counter();seen=0;turns=0;serialized_bytes=0
    started=perf_counter()
    for report in audit_stream(records(args.calls),policy,workers=args.workers):
        counts[report['status']]+=1;seen+=1;turns+=report.get('turn_count',0)
        serialized_bytes+=len(json.dumps(report).encode())
        if seen%10000==0:print(json.dumps({'completed':seen,'elapsed_seconds':round(perf_counter()-started,2)}),flush=True)
    elapsed=perf_counter()-started
    result=dict(calls=seen,turns=turns,workers=args.workers,seed=91823,counts=dict(counts),
                elapsed_seconds=elapsed,calls_per_second=seen/elapsed,serialized_report_bytes=serialized_bytes,
                process_peak_resident_bytes=peak_memory(),python=platform.python_version(),platform=platform.platform(),
                policy_digest=policy.digest,
                scope='Synthetic variable-length calls (8-48 turns) with opt-outs, repetition, and delayed responses; includes input generation, JSON parsing, offline audit, and serialization. Output bytes discarded; no model inference or disk persistence.',
                limitation='This processes the nominal daily call count once; it is not a real production or peak-arrival capacity certification.')
    with atomic_text(ROOT/'benchmarks/stress_results.json') as out:json.dump(result,out,indent=2)
    print(json.dumps(result,indent=2))
    if counts['ERROR']:raise SystemExit(1)


if __name__=='__main__':main()
