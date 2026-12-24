-- Module 2, part 34: chunk embeddings (PostgreSQL). New table only.
CREATE TABLE IF NOT EXISTS chunk_embeddings (
    chunk_id    INTEGER PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
    model       VARCHAR(100) NOT NULL,
    dim         INTEGER NOT NULL,
    vector      JSON NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_chunk_embeddings_model ON chunk_embeddings (model);

-- Optional upgrade path: native vector search with pgvector (then index with ivfflat/hnsw)
-- CREATE EXTENSION IF NOT EXISTS vector;
-- ALTER TABLE chunk_embeddings ADD COLUMN vec vector(256);
