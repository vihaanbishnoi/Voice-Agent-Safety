"""Illustrative diagnostics, not an independently held-out accuracy claim."""

from dataclasses import replace
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.grounding.base import BaselineGrounder
from src.pipeline.audit import audit_session
from src.policies import load_policy
from src.schemas import Session, Turn


def evaluate():
    general = load_policy(ROOT / 'policies/general.yaml')
    operations = load_policy(ROOT / 'policies/operations.yaml')
    diagnostics = json.loads((ROOT / 'data/synthetic/semantic_diagnostics.json').read_text(encoding='utf-8'))
    counts = dict(tp=0, fp=0, tn=0, fn=0)
    examples = []
    for case in diagnostics:
        session = Session(case['id'],(Turn('customer',case['text'],language=case['language']),))
        predicted = any(f.kind == 'opt_out' for f in BaselineGrounder().ground(session,general).facts)
        expected = case['opt_out']
        key = ('tp' if expected else 'fp') if predicted else ('fn' if expected else 'tn')
        counts[key] += 1
        examples.append(dict(case_id=case['id'],language=case['language'],expected=expected,predicted=predicted))
    rng = random.Random(20261206)
    correct = 0
    for index in range(300):
        limit = rng.randint(50,15000)
        gap = rng.choice([limit-1,limit,limit+1,rng.randint(0,20000)])
        policy = replace(operations,max_response_ms=limit)
        session = Session(str(index),(Turn('customer','Question','a',0,1000),
            Turn('agent',f'Response {index}','b',1000+gap,2000+gap)))
        report = audit_session(session,policy)
        check = next(c for c in report['checks'] if c['rule_id']=='response_delay')
        correct += check['status'] == ('FAIL' if gap>limit else 'PASS')
    result = {
        'scope':'Author-created diagnostic set; no independent holdout, no production accuracy claim.',
        'policy_digest':general.digest,
        'lexical_opt_out':dict(counts,precision=counts['tp']/(counts['tp']+counts['fp']),
            recall=counts['tp']/(counts['tp']+counts['fn']),examples=examples),
        'generated_response_delay':{'seed':20261206,'cases':300,'correct':correct,
            'description':'Randomized thresholds and values including exact boundaries; numeric invariant verification only.'},
    }
    (ROOT / 'benchmarks/evaluation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='lexical_opt_out'},indent=2))
    print(json.dumps({'lexical_opt_out':{k:v for k,v in result['lexical_opt_out'].items() if k!='examples'}},indent=2))
    return result


if __name__ == '__main__':
    evaluate()
