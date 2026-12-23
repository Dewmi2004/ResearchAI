# Part 32: PDF text extraction

**Depends on:** part 31. **Adds:** `step_extract.py` (pipeline step, ORDER 10, required) and `routes_text.py`.

## Install
```bash
unzip researchai_module2_part32_text_extraction.zip -d <folder that contains backend/>
pip install pypdf
```
No existing files are modified.

## Behaviour
- Extracts text per page with pypdf (pure Python, free). Cleans hyphenated line breaks and whitespace.
- Stores text in `documents.text`, pages separated by `\f`; sets `page_count`.
- Title: user-supplied title wins; otherwise PDF metadata title; otherwise first text line.
  `meta.title_source` records which (`user` | `pdf`).
- Encrypted (password) or image-only/scanned PDFs mark the document `failed` with a clear error. OCR is out of scope.

## Endpoints
| Method | Path | Notes |
|---|---|---|
| GET | `/documents/{id}/text` | full text; `?page=N` (1-based) for one page; 409 if not extracted yet |

## Database
No schema change.

## Test
```bash
cd backend && pytest tests/library/test_part32_extract.py -q
```
