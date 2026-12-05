"""Reproducible submission shape and word-count checks, without network calls."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
required=['README.md','SUBMISSION.md','Dockerfile','requirements.txt','src/main.py','tests','docs/ai_assistance_log.md']
for item in required:
    if not (ROOT/item).exists():raise SystemExit(f'Missing required artifact: {item}')
text=(ROOT/'SUBMISSION.md').read_text(encoding='utf-8-sig')
words=len(text.split())
if words>800:raise SystemExit(f'Submission exceeds 800 words: {words}')
for n in range(1,9):
    if f'## {n}.' not in text:raise SystemExit(f'Missing submission section {n}')
if 'TO BE PROVIDED' in text or 'TO BE FROZEN' in text:raise SystemExit('Incomplete submission metadata')
print(json.dumps({'required_files':'present','submission_words':words,'sections':8}))
