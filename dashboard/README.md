# Dashboard

Run `python -m src.demo` and open `output/dashboard.html`. The renderer is `src/reporting/dashboard.py`; it generates a self-contained HTML application with session search, verdict filtering, evidence, transcript views, policy hashes, and coverage explanations.

No web server, external assets, telemetry, or package installation is required. Every transcript-derived value is inserted using `textContent`, and embedded JSON escapes script delimiters. Automated browser checks exercised desktop/mobile rendering and verdict filtering.
