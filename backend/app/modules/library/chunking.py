"""Chunking strategy: sentence-aware, word-budgeted, with overlap and page tracking.

Paragraphs -> sentences -> (hard word-split for oversized sentences) are accumulated into chunks of about
`target_words`; the tail of each chunk (up to `overlap_words`, whole sentences only) seeds the next chunk
so context is not lost at boundaries. A chunk can reach roughly 1.5x target when overlap + one long segment combine.
"""
import re

_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")


def _segments(pages: list[str], max_words: int):
    for page_no, page in enumerate(pages, start=1):
        for para in re.split(r"\n\s*\n", page):
            para = " ".join(para.split())
            if not para:
                continue
            for sentence in _SENT.split(para):
                words = sentence.split()
                for i in range(0, len(words), max_words):
                    part = words[i:i + max_words]
                    yield " ".join(part), page_no, len(part)


def chunk_text(pages: list[str], target_words: int = 200, overlap_words: int = 40) -> list[dict]:
    if target_words < 20:
        raise ValueError("target_words must be at least 20")
    overlap_words = max(0, min(overlap_words, target_words // 2))
    chunks: list[dict] = []
    cur: list[tuple[str, int, int]] = []
    cur_words, fresh = 0, False  # fresh: cur holds sentences not yet emitted

    def emit():
        chunks.append({"idx": len(chunks), "text": " ".join(s for s, _, _ in cur),
                       "page_start": cur[0][1], "page_end": cur[-1][1], "word_count": cur_words})

    for seg, page, w in _segments(pages, target_words):
        if cur and fresh and cur_words + w > target_words:
            emit()
            tail, tail_words = [], 0
            for item in reversed(cur):
                if tail_words + item[2] > overlap_words:
                    break
                tail.insert(0, item)
                tail_words += item[2]
            cur, cur_words, fresh = tail, tail_words, False
        cur.append((seg, page, w))
        cur_words += w
        fresh = True
    if cur and fresh:
        emit()
    return chunks
