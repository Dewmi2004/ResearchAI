import hashlib
import os
import uuid
from pathlib import Path


def storage_dir() -> Path:
    p = Path(os.getenv("LIBRARY_DIR", "./storage/library"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def max_bytes() -> int:
    return int(float(os.getenv("LIBRARY_MAX_MB", "50")) * 1024 * 1024)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save_bytes(data: bytes) -> str:
    path = storage_dir() / f"{uuid.uuid4().hex}.pdf"
    path.write_bytes(data)
    return str(path)


def delete_file(path: str) -> None:
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass
