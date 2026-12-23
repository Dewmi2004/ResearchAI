-- Module 2, part 31: document library core table (PostgreSQL). New table only.
CREATE TABLE IF NOT EXISTS documents (
    id            SERIAL PRIMARY KEY,
    filename      VARCHAR(255) NOT NULL,
    title         TEXT,
    size_bytes    INTEGER NOT NULL,
    sha256        VARCHAR(64) NOT NULL,
    storage_path  TEXT NOT NULL,
    status        VARCHAR(20) NOT NULL DEFAULT 'uploaded',
    error         TEXT,
    page_count    INTEGER,
    text          TEXT,
    meta          JSON NOT NULL DEFAULT '{}',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_documents_sha256 ON documents (sha256);
CREATE INDEX IF NOT EXISTS ix_documents_status ON documents (status);
