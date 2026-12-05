"""Audit a JSON session or a bounded stream of JSONL sessions."""

import argparse
import json
import os
from pathlib import Path

from src.grounding.ollama import OllamaGrounder
from src.ingestion import load_session
from src.pipeline.audit import audit_session
from src.pipeline.batch import audit_jsonl
from src.policies import load_policy
from src.reporting.dashboard import write_dashboard
from src.reporting.files import atomic_text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('data/samples/example.json'))
    parser.add_argument('--output', type=Path, default=Path('output/demo_report.json'))
    parser.add_argument('--policy', type=Path, default=Path('policies/general.yaml'))
    parser.add_argument('--trusted-events', type=Path, help='Operator-selected backend events; never a caller upload')
    parser.add_argument('--events-signature', type=Path, help='HMAC signature for backend event bytes')
    parser.add_argument('--key-env', help='Environment variable containing the backend signing secret')
    parser.add_argument('--html', type=Path, help='Write a local dashboard for a single session')
    parser.add_argument('--jsonl', action='store_true', help='Stream JSONL input and output; events remain untrusted')
    parser.add_argument('--workers', type=int, help='Default: 4 offline, 1 with a local model')
    parser.add_argument('--model', help='Optional installed local Ollama model; no automatic downloads')
    parser.add_argument('--model-timeout', type=float, default=90)
    parser.add_argument('--expected-model-digest', help='Require this installed Ollama model digest')
    parser.add_argument('--fail-on-violation', action='store_true', help='Exit 1 on FAIL, 2 on invalid input')
    args = parser.parse_args(argv)
    try:
        inputs = [args.input, args.policy] + ([args.trusted_events] if args.trusted_events else []) + ([args.events_signature] if args.events_signature else [])
        outputs = [args.output] + ([args.html] if args.html else [])
        if len({p.resolve() for p in outputs}) != len(outputs) or any(o.resolve() == i.resolve() for o in outputs for i in inputs):
            raise ValueError('output paths must be distinct from each other and all inputs')
        if args.jsonl and (args.trusted_events or args.html or args.events_signature or args.key_env):
            raise ValueError('JSONL mode does not accept trusted sidecars or HTML; audit trusted sessions individually')
        policy = load_policy(args.policy)
        grounder = OllamaGrounder(args.model, timeout=args.model_timeout, expected_digest=args.expected_model_digest) if args.model else None
        if args.jsonl:
            counts = dict(PASS=0, REVIEW=0, FAIL=0, ERROR=0)
            with atomic_text(args.output) as stream:
                for report in audit_jsonl(args.input, policy, workers=args.workers if args.workers is not None else (1 if grounder else 4), grounder=grounder):
                    stream.write(json.dumps(report, ensure_ascii=True) + '\n')
                    counts[report['status']] += 1
            print(json.dumps({'output': str(args.output), 'counts': counts}))
            return 2 if counts['ERROR'] else (1 if args.fail_on_violation and counts['FAIL'] else 0)
        key = None
        if args.key_env:
            value = os.environ.get(args.key_env)
            if not value:
                raise ValueError("backend signing key environment variable is absent")
            key = value.encode()
        session = load_session(args.input, trusted_events_path=args.trusted_events,
                               signature_path=args.events_signature, signing_key=key)
        report = audit_session(session, policy, grounder)
        report["backend_integrity"] = "hmac-sha256-verified" if key else ("operator-selected" if args.trusted_events else "no-backend-sidecar")
        payload = json.dumps(report, ensure_ascii=True, indent=2) + '\n'
        with atomic_text(args.output) as stream:
            stream.write(payload)
        if args.html:
            write_dashboard([report], args.html)
        print(payload, end='')
        return 1 if args.fail_on_violation and report['status'] == 'FAIL' else 0
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Input/output error: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
