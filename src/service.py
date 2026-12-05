"""Continuously audit completed JSON files published into a local inbox."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import time

from src.ingestion import MAX_INPUT_BYTES, load_session
from src.pipeline.audit import ENGINE_VERSION, audit_session
from src.policies import load_policy
from src.reporting.files import atomic_text


def file_digest(path):
    with path.open('rb') as source:
        data = source.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError('input exceeds 10 MiB limit')
    return sha256(data).hexdigest()


def poll_once(inbox, output, policy, trusted_directory=None):
    inbox, output = Path(inbox).resolve(), Path(output).resolve()
    if inbox == output or inbox in output.parents or output in inbox.parents:
        raise ValueError('inbox and output must be separate, non-nested directories')
    if not inbox.is_dir():
        raise ValueError('inbox must be an existing directory')
    if trusted_directory is not None:
        trusted_directory = Path(trusted_directory).resolve()
        if (not trusted_directory.is_dir() or any(trusted_directory == other or
                other in trusted_directory.parents or trusted_directory in other.parents
                for other in (inbox, output))):
            raise ValueError('trusted directory must be a separate existing backend-owned directory')
    results = []
    for path in sorted(inbox.glob('*.json')):
        if path.is_symlink() or not path.is_file():
            continue
        target = output / (path.stem + '.audit.json')
        sidecar = trusted_directory / path.name if trusted_directory else None
        try:
            if sidecar is not None and (not sidecar.is_file() or sidecar.is_symlink()):
                raise ValueError('expected backend sidecar is missing or a symbolic link')
            before = file_digest(path)
            side_digest = file_digest(sidecar) if sidecar else None
            fingerprint = {'input': before, 'backend': side_digest, 'policy': policy.digest, 'engine': ENGINE_VERSION}
            if target.exists():
                try:
                    previous = json.loads(target.read_text(encoding='utf-8'))
                except (ValueError,OSError):
                    previous = {}
                if isinstance(previous,dict) and previous.get('source_fingerprint') == fingerprint:
                    continue
            report = audit_session(load_session(path,trusted_events_path=sidecar),policy)
            if file_digest(path) != before or (sidecar and file_digest(sidecar) != side_digest):
                raise ValueError('input changed while being processed; publish completed files with atomic rename')
            report['source_fingerprint'] = fingerprint
        except (ValueError,OSError) as exc:
            report = {'status':'ERROR','source':path.name,'error':str(exc),'findings':[]}
        with atomic_text(target) as stream:
            json.dump(report,stream,ensure_ascii=True,indent=2)
        results.append({'source':path.name,'status':report['status']})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inbox',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--policy',type=Path,default=Path('policies/general.yaml'))
    parser.add_argument('--trusted-directory',type=Path)
    parser.add_argument('--interval',type=float,default=2)
    parser.add_argument('--once',action='store_true')
    args = parser.parse_args()
    if not 0.1 <= args.interval <= 3600:
        parser.error('interval must be between 0.1 and 3600 seconds')
    try:
        while True:
            # Reload policy each scan; a changed digest invalidates previous processing.
            results = poll_once(args.inbox,args.output,load_policy(args.policy),args.trusted_directory)
            for result in results:
                print(json.dumps(result),flush=True)
            if args.once:
                return 2 if any(r['status']=='ERROR' for r in results) else 0
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0
    except (ValueError,OSError) as exc:
        parser.exit(2,f'Service error: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
