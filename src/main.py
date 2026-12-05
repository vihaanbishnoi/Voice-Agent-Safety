"""Normalize a session and report input coverage; safety checks are pending."""

import argparse
import json
from pathlib import Path

from src.ingestion import load_session
from src.reporting import summarize_session


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/samples/example.json"))
    parser.add_argument("--output", type=Path, default=Path("output/demo_report.json"))
    parser.add_argument("--trusted-events", type=Path,
                        help="Operator-selected backend events; never a caller upload")
    args = parser.parse_args(argv)
    try:
        report = summarize_session(load_session(args.input, trusted_events_path=args.trusted_events))
        payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Input/output error: {exc}\n")
    print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
