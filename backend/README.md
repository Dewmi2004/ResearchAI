# ResearchAI Backend: Module 1 (Intelligent Research Engine)

Free/open-source stack: Python 3.11+, FastAPI, SQLAlchemy 2, SQLite (default) or PostgreSQL, httpx.
Sources: arXiv API and OpenAlex (no API keys needed).

## Run
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload          # docs at http://localhost:8000/docs
```
Env vars: `DATABASE_URL` (default `sqlite:///./researchai.db`), `EMBEDDING_BACKEND` (`hashing` | `sbert`),
`CONTACT_EMAIL` (OpenAlex polite pool), `HTTP_TIMEOUT`, `CORS_ORIGINS`.

PostgreSQL: `pip install "psycopg[binary]"`, set `DATABASE_URL=postgresql+psycopg://user:pass@host/db`,
apply `migrations/001_research_engine.sql`.

Better embeddings (optional): `pip install sentence-transformers` and `EMBEDDING_BACKEND=sbert`.

## API (prefix `/api/v1/research`)
| Method | Path | Purpose |
|---|---|---|
| GET | `/sources` | Available providers |
| POST | `/queries` | Create and run a search (202, runs in background) |
| GET | `/queries` | List queries (`limit`, `offset`) |
| GET | `/queries/{id}` | Status, summary and ranked results |
| GET | `/queries/{id}/results` | Ranked papers only |
| GET | `/queries/{id}/summary` | Themes and key sentences |
| GET | `/queries/{id}/export?format=bibtex\|json` | Export results |
| DELETE | `/queries/{id}` | Delete a query |
| GET / PATCH | `/papers/{id}` | Read paper / set `bookmarked` |

## Manual test
```bash
curl -X POST localhost:8000/api/v1/research/queries -H 'content-type: application/json' \
  -d '{"query":"graph neural networks drug discovery","sources":["arxiv","openalex"],"max_results":10}'
curl localhost:8000/api/v1/research/queries/1          # poll until status = completed
curl "localhost:8000/api/v1/research/queries/1/export?format=bibtex"
```

## Automated tests (offline, providers mocked)
```bash
pytest -q
```

## Adding a source
Create a class with `name` and `search(query, limit) -> list[RawPaper]`, then register it in
`modules/research_engine/providers/__init__.py`.
