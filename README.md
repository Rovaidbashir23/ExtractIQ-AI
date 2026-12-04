# ExtractIQ AI
Local desktop document automation studio. Neural OCR via Tesseract, rule-based field extraction and classification, SQLite review queue, exact-file duplicate detection, arithmetic validation and approved-only CSV/JSON/XLSX exports.

## macOS setup
Install Python 3.11 or 3.12 and Homebrew, then run:
```bash
brew install tesseract
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```
If installation fails while compiling a PySide6 template, retry with `python -m pip install --no-compile -r requirements.txt`.
Import samples/invoice.txt, review fields, approve and export. For scans import PDF or image files. Run `python -m unittest` for parser tests.

## Limitations
English OCR by default; extraction uses labeled-field patterns, not a trained document understanding model. No calibrated confidence, custom templates or LLM extraction yet. Exact file hashes do not identify altered duplicates. Currency inference from dollar signs is ambiguous; verify manually. No encryption at rest; local database contains document text. Review every record before approval. GUI and OCR require local integration testing. Review dependency licenses (including PyMuPDF AGPL/commercial licensing) before distribution.
