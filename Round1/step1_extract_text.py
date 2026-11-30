"""
STEP 1 - Extract text from every page of each annual report.

Output: extracted/<company>.json  ->  {"1": "page text...", "2": "...", ...}
Page numbers are PDF page numbers (the number shown in your PDF viewer's
page box), so every figure found later can be traced back to its page.
"""
import json
import re
from pathlib import Path

import fitz  # PyMuPDF

BASE = Path(__file__).parent
REPORTS = {
    "TCS": "annual-report-2025-2026.pdf",
    "HCLTech": "hcl-annualreport.pdf",
    "Infosys": "infosys-ar-26.pdf",
}
OUT_DIR = BASE / "extracted"


# Some TCS pages use a font whose digits come out as Greek/Coptic glyphs
# (U+03EC..U+03F5).  Map them back to 0-9.
GLYPH_DIGITS = {chr(0x03EC + d): str(d) for d in range(10)}
GLYPH_DIGITS.update({"͘": ".", "͕": ","})   # glyph '.' and ','


def clean(text: str) -> str:
    # 1. odd characters -> plain ones
    text = (text.replace("–", "-").replace("—", "-")
                .replace("’", "'").replace("\xa0", " ")
                .replace("�", "-"))
    text = "".join(GLYPH_DIGITS.get(c, c) for c in text)
    # 2. join numbers that the PDF split with spaces, e.g. "2 67, 0 2 1" -> "267,021",
    #    "13. 7 %" -> "13.7%".  Works line by line so table cells never merge.
    lines = []
    for line in text.split("\n"):
        prev = None
        while prev != line:
            prev = line
            line = re.sub(r"(?<=\d) (?=\d)", "", line)          # "2 67" -> "267"
            line = re.sub(r"(?<=\d)([.,]) (?=\d)", r"\1", line)  # "13. 7" -> "13.7"
            line = re.sub(r"(?<=\d) ([.,])(?=\d)", r"\1", line)  # "13 .7" -> "13.7"
            line = re.sub(r"(?<=\d) %", "%", line)               # "13.7 %" -> "13.7%"
        lines.append(line)
    return "\n".join(lines)


def extract(pdf_path: Path) -> dict:
    pages = {}
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc, start=1):
            pages[str(i)] = clean(page.get_text("text"))
    return pages


def main():
    OUT_DIR.mkdir(exist_ok=True)
    for company, fname in REPORTS.items():
        pages = extract(BASE / fname)
        (OUT_DIR / f"{company}.json").write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
        print(f"{company:8s} {len(pages):4d} pages -> extracted/{company}.json")


if __name__ == "__main__":
    main()
