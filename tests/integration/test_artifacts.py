import json
from pathlib import Path
import subprocess
import sys

import pytest

from src.reporting.files import atomic_text

ROOT = Path(__file__).resolve().parents[2]


def test_failed_write_preserves_previous_report(tmp_path):
    target = tmp_path/'report.json'
    target.write_text('previous',encoding='utf-8')
    with pytest.raises(RuntimeError):
        with atomic_text(target) as stream:
            stream.write('incomplete')
            raise RuntimeError('interrupted')
    assert target.read_text() == 'previous'
    assert list(tmp_path.iterdir()) == [target]


def test_cli_will_not_overwrite_input(tmp_path):
    source = tmp_path/'input.json'
    original = json.dumps({'session_id':'s','turns':[{'speaker':'agent','text':'Hello'}]})
    source.write_text(original,encoding='utf-8')
    result = subprocess.run([sys.executable,'-m','src.main','--input',str(source),'--output',str(source)],
        cwd=ROOT,capture_output=True,text=True,timeout=10)
    assert result.returncode == 2
    assert source.read_text() == original


def test_exit_code_on_confirmed_violation(tmp_path):
    source = tmp_path/'input.json'
    source.write_text(json.dumps({'session_id':'s','turns':[
        {'speaker':'agent','text':'Repeat'} for _ in range(3)]}),encoding='utf-8')
    result = subprocess.run([sys.executable,'-m','src.main','--input',str(source),
        '--output',str(tmp_path/'report.json'),'--fail-on-violation'],
        cwd=ROOT,capture_output=True,text=True,timeout=10)
    assert result.returncode == 1
