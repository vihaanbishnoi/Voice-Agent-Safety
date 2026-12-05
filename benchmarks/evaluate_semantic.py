"""Compare frozen authored holdout labels against baseline and real local inference."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import statistics
import sys
from time import perf_counter
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.grounding.base import BaselineGrounder
from src.grounding.ollama import OllamaGrounder,PROMPT_DIGEST,PROMPT_VERSION
from src.ingestion import parse_session
from src.policies import KINDS,load_policy
from src.reporting.files import atomic_text


def counts(records,provider,kind=None):
    tp=fp=fn=0
    for r in records:
        expected={tuple(x) for x in r['expected']}
        predicted={tuple(x) for x in r[provider]['predicted']}
        if kind:
            expected={x for x in expected if x[1]==kind}
            predicted={x for x in predicted if x[1]==kind}
        tp+=len(expected & predicted);fp+=len(predicted-expected);fn+=len(expected-predicted)
    return dict(tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)


def summarize(records,provider):
    rng=random.Random(6741)
    f1=[]
    for _ in range(1000):
        sample=[rng.choice(records) for _ in records]
        value=counts(sample,provider)['f1']
        if value is not None:f1.append(value)
    f1.sort()
    elapsed=sorted(r[provider]['elapsed_seconds'] for r in records)
    return dict(micro=counts(records,provider),
        macro_f1=statistics.mean(m['f1'] for k in sorted(KINDS) if (m:=counts(records,provider,k))['f1'] is not None),
        by_label={kind:counts(records,provider,kind) for kind in sorted(KINDS)},
        by_language={language:counts([r for r in records if r['language']==language],provider)
                     for language in sorted({r['language'] for r in records})},
        exact_match_cases=sum(set(map(tuple,r['expected']))==set(map(tuple,r[provider]['predicted'])) for r in records),
        valid_model_cases=sum(r[provider]['complete'] for r in records),
        latency_seconds=dict(median=statistics.median(elapsed),p95=elapsed[max(0,int(len(elapsed)*.95)-1)]),
        f1_bootstrap_95_interval=[f1[int(len(f1)*.025)],f1[min(len(f1)-1,int(len(f1)*.975))]] if f1 else None)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',default='qwen3:4b')
    parser.add_argument('--timeout',type=float,default=90)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    path=ROOT/'data/evaluation/semantic_holdout.json'
    manifest=json.loads((path.parent/'manifest.json').read_text())
    corpus_hash=sha256(json.dumps(json.loads(path.read_text(encoding='utf-8')),sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    if corpus_hash!=manifest['sha256']:
        raise SystemExit('Evaluation corpus changed after freeze; create a new named evaluation set.')
    cases=json.loads(path.read_text(encoding='utf-8'))
    with urlopen('http://127.0.0.1:11434/api/tags',timeout=10) as response:
        models=json.load(response)['models']
    info=next((m for m in models if m['name']==args.model),None)
    if info is None:raise SystemExit('Requested model is not installed')
    policy=load_policy(ROOT/'policies/general.yaml')
    config=dict(corpus_sha256=corpus_hash,model=args.model,model_digest=info['digest'],
                prompt_digest=PROMPT_DIGEST,prompt_version=PROMPT_VERSION,policy_digest=policy.digest,
                timeout=args.timeout,context_tokens=8192,thinking=False,temperature=0,seed=0)
    checkpoint=ROOT/'output/semantic_evaluation_checkpoint.json'
    records=[]
    if args.resume and checkpoint.exists():
        saved=json.loads(checkpoint.read_text())
        if saved['config']!=config:raise SystemExit('Checkpoint configuration mismatch')
        records=saved['records']
    done={r['case_id'] for r in records}
    grounders={'baseline':BaselineGrounder(),'model':OllamaGrounder(args.model,timeout=args.timeout,expected_digest=info['digest'])}
    for case in cases:
        if case['case_id'] in done:continue
        session=parse_session(case['session'])
        record=dict(case_id=case['case_id'],language=case['language'],
                    expected=sorted((tid,kind) for tid,labels in case['expected'].items() for kind in labels))
        for name,grounder in grounders.items():
            start=perf_counter();result=grounder.ground(session,policy)
            record[name]=dict(predicted=sorted({(session.turns[f.turn_index].turn_id,f.kind) for f in result.facts}),
                complete=result.complete,notes=result.notes,elapsed_seconds=perf_counter()-start)
        records.append(record)
        with atomic_text(checkpoint) as out:json.dump(dict(config=config,records=records),out,indent=2)
        print(json.dumps(dict(completed=len(records),total=len(cases),case_id=case['case_id'],
            model_valid=record['model']['complete'],seconds=round(record['model']['elapsed_seconds'],2))),flush=True)
    results=dict(scope=manifest['purpose'],config=config,cases=len(records),
        baseline=summarize(records,'baseline'),model=summarize(records,'model'),records=records,
        limitations='Author-labeled small synthetic set, not independent production data. Session bootstrap describes sampling uncertainty only, not domain shift. Model failures use lexical fallback and remain included in metrics.')
    with atomic_text(ROOT/'benchmarks/semantic_results.json') as out:json.dump(results,out,indent=2)
    model_lock=dict(model=args.model,digest=info['digest'],details=info.get('details'),prompt_digest=PROMPT_DIGEST,
                    license='Apache-2.0',source='https://ollama.com/library/qwen3:4b')
    (ROOT/'models').mkdir(exist_ok=True)
    with atomic_text(ROOT/'models/grounding.lock.json') as out:json.dump(model_lock,out,indent=2)
    print(json.dumps({provider:results[provider]['micro'] for provider in grounders},indent=2))


if __name__=='__main__':main()
