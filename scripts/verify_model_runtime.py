"""Check installed local model/runtime identity before optional semantic evaluation."""

import json
from pathlib import Path
import platform
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    runtime = json.loads((ROOT / "models/runtime.lock.json").read_text())
    model = json.loads((ROOT / "models/grounding.lock.json").read_text())
    with urlopen("http://127.0.0.1:11434/api/version", timeout=10) as r:
        version = json.load(r)["version"]
    with urlopen("http://127.0.0.1:11434/api/tags", timeout=10) as r:
        tags = json.load(r)["models"]
    actual = next((x["digest"] for x in tags if x["name"] == model["model"]), None)
    result = dict(
        ollama_version=version,
        model=model["model"],
        model_digest=actual,
        python=platform.python_version(),
        platform=platform.platform(),
        matches_lock=version == runtime["ollama_version"] and actual == model["digest"],
    )
    print(json.dumps(result, indent=2))
    return 0 if result["matches_lock"] else 1


if __name__ == "__main__":
    sys.exit(main())
