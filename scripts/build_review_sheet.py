"""Generate the blinded reviewer form without author labels or model predictions."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
p = ROOT / "data/evaluation/multiturn_v1"
cases = json.loads((p / "cases.json").read_text())
digest = json.loads((p / "manifest.json").read_text())["sha256"]
template = (ROOT / "dashboard/review_template.html").read_text(encoding="utf-8")
output = ROOT / "output/review/index.html"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(
    template.replace("CASE_DATA", json.dumps(cases).replace("<", "\\u003c")).replace(
        "CORPUS_DIGEST", digest
    ),
    encoding="utf-8",
)
print(output)
