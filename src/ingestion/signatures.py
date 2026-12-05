"""Optional backend-export integrity, using HMAC-SHA256 over exact file bytes."""

import argparse
import hashlib
import hmac
import json
import os
import re
from pathlib import Path

from src.ingestion import _read_bytes
from src.reporting.files import atomic_text


def sign_payload(payload,key):
    if not isinstance(key,bytes) or len(key)<32:
        raise ValueError('signing key must contain at least 32 bytes')
    return {'algorithm':'hmac-sha256','digest':hmac.new(key,payload,hashlib.sha256).hexdigest()}


def verify_signature(payload,signature,key):
    if not isinstance(signature,dict) or set(signature)!= {'algorithm','digest'}:
        raise ValueError('invalid backend signature document')
    if signature['algorithm']!='hmac-sha256' or not isinstance(signature['digest'],str):
        raise ValueError('unsupported backend signature')
    if not re.fullmatch('[0-9a-f]{64}',signature['digest']):
        raise ValueError('invalid backend signature digest')
    expected=sign_payload(payload,key)['digest']
    if not hmac.compare_digest(expected,signature['digest']):
        raise ValueError('backend event signature verification failed')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--key-env',required=True)
    args=parser.parse_args()
    try:
        if args.input.resolve()==args.output.resolve():
            raise ValueError('signature output cannot overwrite the event file')
        value=os.environ.get(args.key_env)
        if not value:raise ValueError('signing key environment variable is absent')
        signature=sign_payload(_read_bytes(args.input),value.encode())
        with atomic_text(args.output) as out:json.dump(signature,out,indent=2)
        print(json.dumps({'signature':str(args.output),'algorithm':'hmac-sha256'}))
    except (OSError,ValueError) as exc:
        parser.exit(2,f'Signing error: {exc}\n')


if __name__=='__main__':main()
