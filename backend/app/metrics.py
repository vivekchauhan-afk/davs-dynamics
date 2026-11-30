"""Chart data (R1): hand-verified metrics + automatic traceability check against the PDF pages."""
import json
import re
from functools import lru_cache

import fitz

from .config import COMPANIES, settings
from .ingest import clean_text

_BY_NAME = {m["name"]: k for k, m in COMPANIES.items()}


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


@lru_cache(maxsize=1)
def load_metrics() -> dict:
    data = json.loads(settings.metrics_file.read_text(encoding="utf-8"))
    docs = {k: fitz.open(settings.pdf_dir / m["file"]) for k, m in COMPANIES.items()}
    for metric in data["metrics"]:
        for v in metric["values"]:
            key = _BY_NAME[v["company"]]
            page_text = clean_text(docs[key][v["page"] - 1].get_text(), key)
            # traceability: the stated value must literally occur on the cited PDF page
            v["verified"] = _squash(v["verify"]) in _squash(page_text)
            v["pdf_url"] = f"/pdf/{COMPANIES[key]['file']}#page={v['page']}"
            if "parts" in v:
                total = sum(v["parts"].values())
                v["shares"] = {r: round(100 * x / total, 1) for r, x in v["parts"].items()}
    return data


if __name__ == "__main__":
    for m in load_metrics()["metrics"]:
        for v in m["values"]:
            print(f"{m['id']:<17} {v['company']:<8} p{v['page']:<4} verified={v['verified']}")
