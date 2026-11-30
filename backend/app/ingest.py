"""PDF -> page-bounded chunks (narrative text + tables) with page/section metadata.

Design rule: a chunk never crosses a page boundary, so every citation maps to exactly
one PDF page.
"""
import re

import fitz  # PyMuPDF

from .config import COMPANIES, settings
from .schemas import Chunk

# TCS's PDF uses a custom font encoding on a few pages (e.g. "₹Ϯ͕ϲϳ͕ϬϮ1 Đrore" = "₹2,67,021 crore").
# Mapping verified by hand against the clean table on the previous page.
_GLYPH_MAP = str.maketrans({
    "Ϭ": "0", "ϭ": "1", "Ϯ": "2", "ϯ": "3", "ϰ": "4", "ϱ": "5", "ϲ": "6", "ϳ": "7", "ϴ": "8",
    "ϵ": "9", "͕": ",", "й": "%", "Đ": "c", "ǁ": "w", "ŵ": "m", "Ő": "g", "ď": "b", "ǀ": "v",
    "ů": "l", "ǆ": "x", "͛": "'", "Ϳ": ")", "ŝ": "i", "Ŷ": "n", "Ğ": "e", "ƌ": "r", "Ś": "h",
    "Ă": "a", "Ɖ": "p", "Ɛ": "s", "ƚ": "t", "Ž": "o", "Ƶ": "u", "Ǉ": "y", "Ŭ": "k", "Ć": "f",
    "Ě": "d", "Ǌ": "z", "�": " ",
})


def clean_text(t: str, company: str) -> str:
    t = t.translate(_GLYPH_MAP)
    t = t.replace("&z", "FY").replace("`", "₹")       # Infosys renders ₹ as a backtick
    if company == "tcs":
        t = re.sub(r"\bH\s?(?=\d)", "₹", t)              # TCS renders ₹ as "H"
        t = t.replace("(H crore)", "(₹ crore)")
        # TCS's fonts split a word's capital letter off: "H eadcount", "U nited", "N otes" -> rejoin.
        # 'A' and 'I' are excluded because they are real one-letter words.
        t = re.sub(r"\b([B-HJ-Z]) ([a-z]{2,})\b", r"\1\2", t)
    t = re.sub(r"(\d)\.\s+(\d)", r"\1.\2", t)            # "13. 7" -> "13.7"
    t = re.sub(r"(\d)\s+%", r"\1%", t)                    # "13.7 %" -> "13.7%"
    t = re.sub(r"(\d),\s+(\d{2,3})\b", r"\1,\2", t)       # "2, 67, 021" -> "2,67,021"
    t = re.sub(r"[ \t ]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()


def _section_lookup(doc: fitz.Document) -> list[tuple[int, str]]:
    """Bookmarks -> sorted (start_page, title). Empty when the PDF has no outline (TCS)."""
    toc = [(p, re.sub(r"\.pdf$", "", title).strip()) for _, title, p in doc.get_toc() if p > 0]
    return sorted(toc)


def _section_for(page: int, toc: list[tuple[int, str]]) -> str:
    current = ""
    for start, title in toc:
        if start <= page:
            current = title
        else:
            break
    return current


def _windows(text: str, size: int, overlap: int) -> list[str]:
    if len(text) <= size:
        return [text]
    out, start = [], 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):                       # try to end on a sentence / line break
            cut = max(text.rfind(". ", start, end), text.rfind("\n", start, end))
            if cut > start + size // 2:
                end = cut + 1
        out.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - overlap
    return [w for w in out if len(w) > 40]


def ingest_company(key: str) -> list[Chunk]:
    meta = COMPANIES[key]
    doc = fitz.open(settings.pdf_dir / meta["file"])
    toc = _section_lookup(doc)
    chunks: list[Chunk] = []
    for i, page in enumerate(doc):
        pno = i + 1
        section = _section_for(pno, toc)
        # NB: sort=True interleaves two-column layouts line-by-line; stream order keeps columns intact
        text = clean_text(page.get_text("text"), key)
        for j, w in enumerate(_windows(text, settings.chunk_chars, settings.chunk_overlap)):
            chunks.append(Chunk(chunk_id=f"{key}-p{pno}-t{j}", company=key, page=pno,
                                section=section, kind="text", text=w))
        try:
            tables = page.find_tables().tables
        except Exception:                          # malformed page: text chunks still cover it
            tables = []
        for j, tab in enumerate(tables):
            md = clean_text(tab.to_markdown() or "", key)
            if md.count("|") < 6 or len(md) < 80:
                continue
            for k, w in enumerate(_windows(md, settings.chunk_chars * 2, 0)):
                chunks.append(Chunk(chunk_id=f"{key}-p{pno}-tab{j}{'' if k == 0 else f'.{k}'}",
                                    company=key, page=pno, section=section, kind="table", text=w))
    return chunks


def ingest_all() -> list[Chunk]:
    out: list[Chunk] = []
    for key in COMPANIES:
        c = ingest_company(key)
        print(f"  {key}: {len(c)} chunks")
        out.extend(c)
    return out
