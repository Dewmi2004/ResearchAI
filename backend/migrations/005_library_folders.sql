-- Module 2, part 36: folders / collections (PostgreSQL). New tables only.
CREATE TABLE IF NOT EXISTS folders (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(120) NOT NULL,
    parent_id   INTEGER REFERENCES folders(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_folders_parent_id ON folders (parent_id);
-- Sibling names are unique case-insensitively (the API also checks this)
CREATE UNIQUE INDEX IF NOT EXISTS uq_folders_sibling_name
    ON folders (COALESCE(parent_id, 0), lower(name));

CREATE TABLE IF NOT EXISTS folder_documents (
    folder_id    INTEGER NOT NULL REFERENCES folders(id) ON DELETE CASCADE,
    document_id  INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    added_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (folder_id, document_id)
);
CREATE INDEX IF NOT EXISTS ix_folder_documents_document_id ON folder_documents (document_id);
