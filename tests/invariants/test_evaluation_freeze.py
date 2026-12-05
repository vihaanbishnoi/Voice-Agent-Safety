import json
from hashlib import sha256
from pathlib import Path


def test_evaluation_corpus_matches_cross_platform_frozen_manifest():
    root=Path(__file__).resolve().parents[2]/'data/evaluation'
    cases=json.loads((root/'semantic_holdout.json').read_text(encoding='utf-8'))
    manifest=json.loads((root/'manifest.json').read_text())
    digest=sha256(json.dumps(cases,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    assert digest==manifest['sha256']
    assert len(cases)==manifest['cases']==40
    assert len({case['case_id'] for case in cases})==40
