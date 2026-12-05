import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]


def test_demo_runs(tmp_path):
    output = tmp_path / "report.json"
    result = subprocess.run([sys.executable, "-m", "src.main", "--output", str(output)],
                            cwd=ROOT, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["session_id"] == "fictional-demo-001"
    assert report["turn_count"] == 3
    assert report["status"] == "REVIEW"
    assert len(report["checks"]) == 9


def test_malformed_json_fails_without_report(tmp_path):
    source = tmp_path / "broken.json"
    source.write_text("{", encoding="utf-8")
    output = tmp_path / "report.json"
    result = subprocess.run([sys.executable, "-m", "src.main", "--input", str(source),
                             "--output", str(output)], cwd=ROOT,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 2
    assert not output.exists()


def test_cli_loads_operator_selected_events(tmp_path):
    output = tmp_path / "report.json"
    result = subprocess.run([sys.executable, "-m", "src.main",
        "--input", "data/samples/timed_session.json",
        "--trusted-events", "data/samples/trusted_events.json", "--output", str(output)],
        cwd=ROOT, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["trusted_event_count"] == 1
    assert report["timing_complete"] is True
    assert report["status"] == "REVIEW"
