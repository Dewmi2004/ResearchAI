from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    title: str | None
    size_bytes: int
    sha256: str
    status: str
    error: str | None
    page_count: int | None
    meta: dict
    created_at: datetime


class UploadOut(BaseModel):
    document: DocumentOut
    duplicate: bool = False
