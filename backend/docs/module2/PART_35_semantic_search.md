# Part 35: Full-text semantic search over the library

**Depends on:** parts 31-34. **Adds:** `routes_search.py`. No schema change, no existing files modified.

## Install
```bash
unzip researchai_module2_part35_semantic_search.zip -d <folder that contains backend/>
```

## Behaviour
Hybrid ranking over chunks of `ready` documents: `0.7 * cosine(query, chunk) + 0.3 * keyword coverage`.
Results are capped per document (`max_per_document`, default 3) so one long paper cannot flood the list.
Each hit carries document title, filename, page range and the chunk text for citation.

## Endpoint
`POST /api/v1/library/search`
```json
{"query": "graph neural networks for molecules", "top_k": 10, "max_per_document": 3,
 "min_score": 0.0, "document_ids": null, "folder_id": null, "include_subfolders": true, "tag": null}
```
`folder_id` works once part 36 is installed and `tag` once part 37 is installed (before that they return 400).

## Scaling note
Scoring runs in Python over stored vectors: fine for thousands of chunks. For larger libraries switch to
pgvector (notes in migration 004).

## Test
```bash
cd backend && pytest tests/library/test_part35_search.py -q
```
