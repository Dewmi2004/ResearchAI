-- Module 1: Intelligent Research Engine (PostgreSQL; SQLite also accepts this with JSON as TEXT)
-- Only adds new tables; no existing tables are touched.

CREATE TABLE IF NOT EXISTS research_queries (
    id            SERIAL PRIMARY KEY,
    query         TEXT NOT NULL,
    sources       JSON NOT NULL DEFAULT '[]',
    max_results   INTEGER NOT NULL DEFAULT 20,
    status        VARCHAR(20) NOT NULL DEFAULT 'pending',
    error         TEXT,
    summary       JSON,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at  TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_research_queries_status ON research_queries (status);

CREATE TABLE IF NOT EXISTS papers (
    id              SERIAL PRIMARY KEY,
    source          VARCHAR(30) NOT NULL,
    external_id     VARCHAR(255) NOT NULL,
    title           TEXT NOT NULL,
    abstract        TEXT NOT NULL DEFAULT '',
    authors         JSON NOT NULL DEFAULT '[]',
    year            INTEGER,
    url             TEXT,
    pdf_url         TEXT,
    doi             VARCHAR(255),
    citation_count  INTEGER NOT NULL DEFAULT 0,
    embedding       JSON,
    bookmarked      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_paper_source_ext UNIQUE (source, external_id)
);
CREATE INDEX IF NOT EXISTS ix_papers_doi ON papers (doi);

CREATE TABLE IF NOT EXISTS query_results (
    id        SERIAL PRIMARY KEY,
    query_id  INTEGER NOT NULL REFERENCES research_queries(id) ON DELETE CASCADE,
    paper_id  INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    score     DOUBLE PRECISION NOT NULL,
    rank      INTEGER NOT NULL,
    CONSTRAINT uq_result_query_paper UNIQUE (query_id, paper_id)
);
CREATE INDEX IF NOT EXISTS ix_query_results_query_id ON query_results (query_id);
CREATE INDEX IF NOT EXISTS ix_query_results_paper_id ON query_results (paper_id);

-- Optional upgrade path: native vector search with pgvector
-- CREATE EXTENSION IF NOT EXISTS vector;
-- ALTER TABLE papers ADD COLUMN embedding_vec vector(256);
