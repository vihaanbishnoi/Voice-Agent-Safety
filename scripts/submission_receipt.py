"""Package an exact clean Git commit without embedding a self-referential SHA."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def git(*arguments):
    return subprocess.check_output(['git',*arguments],cwd=ROOT,text=True).strip()


def main():
    if git('status','--porcelain'):
        raise SystemExit('Commit all tracked changes and untracked source files before packaging.')
    commit = git('rev-parse','HEAD')
    output = ROOT/'output'
    output.mkdir(exist_ok=True)
    archive = output/'voiceguard-submission.zip'
    subprocess.run(['git','archive','--format=zip',f'--output={archive}',commit],cwd=ROOT,check=True)
    # Git export-subst expands the commit token INSIDE the archived root file.
    # This avoids both a self-referential commit hash and a ZIP with an unresolved header.
    with zipfile.ZipFile(archive) as packaged:
        submission = packaged.read('SUBMISSION.md').decode('utf-8-sig')
    if f'Target Commit Hash: {commit}' not in submission:
        raise SystemExit('Archive header was not expanded to the exact commit SHA')
    (output/'SUBMISSION.md').write_text(submission,encoding='utf-8')
    receipt = dict(candidate_name='Vihaan Bishnoi',institution='VIT Vellore, Vellore',roll_number='23BCE0468',
        problem='4 - AI Voice Agent Safety & Invariant Verification',
        repository='https://github.com/vihaanbishnoi/Voice-Agent-Safety',commit_sha=commit,
        deadline='2026-12-06T14:00:00+05:30',archive=str(archive),
        archive_sha256=sha256(archive.read_bytes()).hexdigest(),
        note='Local package only. Verify the repository exposes this exact commit to reviewers before submission.')
    (output/'submission_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))


if __name__=='__main__':
    main()
