"""One-command offline end-to-end demo with JSON and HTML audit artifacts."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from time import perf_counter

from data.synthetic.scenarios import scenarios
from src.pipeline.audit import audit_session
from src.grounding.ollama import OllamaGrounder
from src.policies import load_policy
from src.reporting.dashboard import write_dashboard
from src.reporting.files import atomic_text


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',help='Optional installed local semantic model')
    parser.add_argument('--expected-model-digest')
    args=parser.parse_args()
    grounder=OllamaGrounder(args.model,expected_digest=args.expected_model_digest) if args.model else None
    started = perf_counter()
    root = Path(__file__).resolve().parents[1]
    policies = {name: load_policy(root / f'policies/{name}.yaml') for name in ('general', 'operations')}
    reports = [audit_session(session, policies[name], grounder) for name, session in scenarios()]
    output = root / 'output' / ('semantic' if args.model else '')
    with atomic_text(output / 'demo_reports.json') as stream:
        json.dump(reports, stream, ensure_ascii=True, indent=2)
    write_dashboard(reports, output / 'dashboard.html')
    with atomic_text(output / 'demo_sessions.jsonl') as stream:
        for _, session in scenarios():
            stream.write(json.dumps(asdict(session), ensure_ascii=True) + '\n')
    print(json.dumps({'sessions': len(reports), 'counts': {status: sum(r['status'] == status for r in reports)
        for status in ('PASS','REVIEW','FAIL')}, 'elapsed_seconds': round(perf_counter()-started, 4),
        'dashboard': str(output / 'dashboard.html'), 'reports': str(output / 'demo_reports.json')}, indent=2))


if __name__ == '__main__':
    main()
