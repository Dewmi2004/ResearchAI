"""Tiny dependency-free PDF writer for tests (Helvetica text, one string per page)."""
import textwrap


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _lines(text: str, width: int = 85) -> list[str]:
    out: list[str] = []
    for para in text.split("\n"):
        out.extend(textwrap.wrap(para, width) or [""])
    return out


def make_pdf(pages: list[str], title: str | None = None, author: str | None = None) -> bytes:
    n = len(pages)
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(n))
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode(),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, text in enumerate(pages):
        ops, y = [], 760
        for line in _lines(text)[:52]:
            ops.append(f"BT /F1 11 Tf 50 {y} Td ({_esc(line)}) Tj ET")
            y -= 14
        content = "\n".join(ops).encode("latin-1", "replace")
        objs.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                     f"/Contents {5 + 2 * i} 0 R /Resources << /Font << /F1 3 0 R >> >> >>").encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream")
    info_ref = ""
    if title or author:
        fields = (f"/Title ({_esc(title)}) " if title else "") + (f"/Author ({_esc(author)})" if author else "")
        objs.append(f"<< {fields} >>".encode())
        info_ref = f" /Info {len(objs)} 0 R"

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode() + b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R{info_ref} >>\n"
            f"startxref\n{xref}\n%%EOF\n").encode()
    return bytes(out)
