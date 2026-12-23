# Part 31: PDF upload endpoint (Module 2: Document Library and Ingestion)

**Depends on:** Module 1 (core config, database). **Adds:** the `library` package and pipeline skeleton.

## Install
```bash
unzip researchai_module2_part31_pdf_upload.zip -d <folder that contains backend/>
pip install -r backend/requirements.txt python-multipart
```
**Only existing file changed:** `app/main.py` (registers the library router under `/api/v1/library`).

## How the module is wired (used by parts 32-39)
Drop-in files inside `app/modules/library/`: `models*.py` (tables), `routes_*.py` (endpoints, each exposing
`router`), `step_*.py` (ingestion steps ordered by `ORDER`). `hooks.py` lets later parts clean up their data
when a document is deleted or reprocessed.

## Endpoints (`/api/v1/library`)
| Method | Path | Notes |
|---|---|---|
| POST | `/documents` | multipart `file` (+ optional `title`). 201 on new, 200 + `duplicate:true` once part 38 is installed. Validates `%PDF-` header, size limit |
| GET | `/documents` | `status`, `q`, `limit`, `offset` |
| GET | `/documents/{id}` | |
| GET | `/documents/{id}/file` | download original |
| POST | `/documents/{id}/reprocess` | re-run the pipeline (202) |
| DELETE | `/documents/{id}` | removes row, derived data and stored file |

## Config (env)
`LIBRARY_DIR` (default `./storage/library`), `LIBRARY_MAX_MB` (default 50).

## Database
`migrations/002_library_documents.sql` creates `documents` (dev mode auto-creates tables).

## Test
```bash
cd backend && pytest tests/library -q
```
