-- Module 2, part 33: text chunks (PostgreSQL). New table only.
CREATE TABLE IF NOT EXISTS chunks (
    id           SERIAL PRIMARY KEY,
    document_id  INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    idx          INTEGER NOT NULL,
    text         TEXT NOT NULL,
    page_start   INTEGER NOT NULL,
    page_end     INTEGER NOT NULL,
    word_count   INTEGER NOT NULL,
    CONSTRAINT uq_chunk_doc_idx UNIQUE (document_id, idx)
);
CREATE INDEX IF NOT EXISTS ix_chunks_document_id ON chunks (document_id);
