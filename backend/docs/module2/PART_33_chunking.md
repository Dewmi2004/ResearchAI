# Part 33: Chunking strategy

**Depends on:** parts 31-32. **Adds:** `chunking.py`, `models_chunk.py`, `step_chunk.py` (ORDER 20, required), `routes_chunks.py`.

## Install
```bash
unzip researchai_module2_part33_chunking.zip -d <folder that contains backend/>
```
No existing files are modified.

## Strategy
Sentence-aware chunks of about 200 words with 40 words of overlap (whole sentences only). Oversized
sentences are hard-split by words. Every chunk records `page_start`/`page_end` so search results can cite pages.
Reprocessing clears and regenerates chunks (derived data), so there are no duplicates.

Config (env): `LIBRARY_CHUNK_WORDS` (200), `LIBRARY_CHUNK_OVERLAP` (40).

## Endpoints
| Method | Path | Notes |
|---|---|---|
| GET | `/documents/{id}/chunks` | `limit`, `offset`; ordered by `idx` |

## Database
`migrations/003_library_chunks.sql` creates `chunks` (FK to `documents`, unique `(document_id, idx)`).

## Test
```bash
cd backend && pytest tests/library/test_part33_chunking.py -q
```
