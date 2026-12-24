# Part 34: Chunk embeddings table

**Depends on:** parts 31-33 and Module 1's `research_engine/embeddings.py` (imported, not modified).
**Adds:** `models_embedding.py`, `step_embed.py` (ORDER 30, required), `routes_embeddings.py`.

## Install
```bash
unzip researchai_module2_part34_chunk_embeddings.zip -d <folder that contains backend/>
```
No existing files are modified.

## Behaviour
Every chunk gets one embedding row recording the model name and dimension. Default is the dependency-free
hashing embedder; set `EMBEDDING_BACKEND=sbert` (and `pip install sentence-transformers`) for real semantic
vectors, then call `POST /documents/{id}/reembed` to refresh existing documents.

## Endpoints
| Method | Path | Notes |
|---|---|---|
| GET | `/embeddings/stats` | active model, chunk/embedded counts, per-model breakdown |
| POST | `/documents/{id}/reembed` | rebuild embeddings with the active embedder |

## Database
`migrations/004_library_chunk_embeddings.sql` creates `chunk_embeddings` (PK `chunk_id`, FK to `chunks`).
Vectors are stored as JSON for portability; the file includes an optional pgvector upgrade path.

## Test
```bash
cd backend && pytest tests/library/test_part34_embeddings.py -q
```
