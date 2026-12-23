import hashlib
import math
import re
from functools import lru_cache

from app.core.config import settings

DIM = 256
_TOKEN = re.compile(r"[a-z0-9]{2,}")
STOP = {"the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "were",
        "have", "has", "using", "use", "can", "our", "their", "which", "also", "such", "into"}


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOP]


class HashingEmbedder:
    """Dependency-free bag-of-words hashing embedder (unigrams + bigrams)."""

    def embed(self, text: str) -> list[float]:
        toks = tokenize(text)
        vec = [0.0] * DIM
        for tok in toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]:
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            vec[h % DIM] += 1.0 if (h >> 64) & 1 else -1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


class SbertEmbedder:
    def __init__(self):
        from sentence_transformers import SentenceTransformer  # optional dependency
        self.model = SentenceTransformer(settings.sbert_model)

    def embed(self, text: str) -> list[float]:
        return self.model.encode(text, normalize_embeddings=True).tolist()


@lru_cache(maxsize=1)
def get_embedder():
    if settings.embedding_backend == "sbert":
        try:
            return SbertEmbedder()
        except Exception:  # fall back silently to the zero-dependency embedder
            pass
    return HashingEmbedder()


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))  # vectors are L2-normalised
