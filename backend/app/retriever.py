"""Company-aware hybrid retrieval: BM25 + FAISS -> Reciprocal Rank Fusion -> cross-encoder rerank."""
import math
import re
from functools import lru_cache

import numpy as np

from .config import COMPANIES, settings
from .index import embed, get_index, tokenize
from .schemas import Chunk

RRF_K = 60

# Annual reports use different words for the same metric; expand the lexical (BM25) query only.
SYNONYMS = {
    "attrition": "attrition turnover rate voluntary",
    "turnover": "turnover attrition",
    "headcount": "headcount employees workforce",
    "employees": "employees headcount workforce",
    "workforce": "workforce employees headcount",
    "margin": "margin operating EBIT",
    "ebit": "EBIT operating margin",
    "revenue": "revenue from operations",
    "profit": "profit net income",
    "geography": "geography geographic North America Americas Europe",
    "risk": "risk risks mitigation",
    "ai": "AI artificial intelligence GenAI agentic",
}


_COMPARE_WORDS = re.compile(
    r"\b(compare[ds]?|comparison|versus|vs\.?|between|across|among|all three|the three|three|"
    r"each of|companies|company|respectively|and|which (one|company)|who has (the )?(highest|lowest))\b", re.I)


def focus_query(q: str, company: str) -> str:
    """'Compare attrition of TCS, Infosys and HCLTech' -> 'Infosys attrition of'."""
    s = q
    for m in COMPANIES.values():
        for a in sorted(m["aliases"], key=len, reverse=True):
            s = re.sub(rf"\b{re.escape(a)}('s)?\b", " ", s, flags=re.I)
    s = _COMPARE_WORDS.sub(" ", s)
    s = re.sub(r"[,?]+", " ", s)
    return f"{COMPANIES[company]['name']} " + " ".join(s.split())


# Metric-aware retrieval: for the five chart metrics we already know (and machine-verified) which page
# of each report states the value, so that page's passage is pinned into the context. The LLM must
# still quote it verbatim and pass the number check - pinning only fixes recall, not grounding.
METRIC_TRIGGERS = {
    "revenue": re.compile(r"\brevenue|\bsales\b|top.?line", re.I),
    "operating_margin": re.compile(r"margin|\bebit\b|profitab", re.I),
    "headcount": re.compile(r"head.?count|employees|workforce|\bstaff|how many people", re.I),
    "attrition": re.compile(r"attrition|turnover rate|churn|retention", re.I),
    "geography": re.compile(r"geograph|region|north america|americas|europe|market mix", re.I),
}


def _squash(s: str) -> str:
    return re.sub(r"[\s,]", "", s)


def pinned_chunks(q: str, company: str) -> list[Chunk]:
    from .metrics import load_metrics          # local import: metrics opens the PDFs once
    idx = get_index()
    name = COMPANIES[company]["name"]
    out: list[Chunk] = []
    for metric in load_metrics()["metrics"]:
        if not METRIC_TRIGGERS[metric["id"]].search(q):
            continue
        v = next((x for x in metric["values"] if x["company"] == name and x.get("verified")), None)
        if not v:
            continue
        on_page = [c for c in idx.chunks if c.company == company and c.page == v["page"]
                   and _squash(v["verify"]) in _squash(c.text)]
        on_page.sort(key=lambda c: c.kind != "text")      # prefer narrative text over the table chunk
        out.extend(on_page[:1])
    return out


def expand(q: str) -> str:
    extra = [v for k, v in SYNONYMS.items() if re.search(rf"\b{k}", q.lower())]
    return q + " " + " ".join(extra)


def detect_companies(q: str) -> list[str]:
    ql = q.lower()
    found = [k for k, m in COMPANIES.items()
             if any(re.search(rf"\b{re.escape(a)}\b", ql) for a in m["aliases"])]
    return found or list(COMPANIES)       # no company named -> search all three


@lru_cache(maxsize=1)
def reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(settings.rerank_model, device="cpu")


def _rank_company(q: str, qvec: np.ndarray, company: str) -> list[tuple[str, float]]:
    idx = get_index()
    mask = idx.company_arr == company
    ids = np.where(mask)[0]

    bm = np.asarray(idx.bm25.get_scores(tokenize(expand(q))))[ids]
    bm_order = ids[np.argsort(-bm)[: settings.top_k_each]]

    D, I = idx.faiss.search(qvec, 2000)            # flat index; filter to company afterwards
    dense_order = [i for i in I[0] if i >= 0 and mask[i]][: settings.top_k_each]

    fused: dict[int, float] = {}
    for rank, i in enumerate(bm_order):
        fused[int(i)] = fused.get(int(i), 0) + 1 / (RRF_K + rank + 1)
    for rank, i in enumerate(dense_order):
        fused[int(i)] = fused.get(int(i), 0) + 1 / (RRF_K + rank + 1)
    top = sorted(fused.items(), key=lambda x: -x[1])[: settings.rerank_pool]
    return [(idx.chunks[i].chunk_id, s) for i, s in top]


def retrieve(q: str) -> tuple[list[tuple[Chunk, float]], list[str]]:
    """Returns [(chunk, rerank_score)] balanced across the companies the question targets."""
    idx = get_index()
    companies = detect_companies(q)
    ce = reranker()
    multi = len(companies) > 1

    per_company: dict[str, list[tuple[Chunk, float]]] = {}
    for c in companies:
        # comparison questions: focus each company's search on that company ("Infosys attrition ...")
        cq = focus_query(q, c) if multi else q
        qvec = embed([cq], query=True)
        cands = [idx.by_id[cid] for cid, _ in _rank_company(cq, qvec, c)]
        if not cands:
            per_company[c] = []
            continue
        ce_scores = [float(s) for s in ce.predict([(cq, ch.text) for ch in cands], batch_size=32)]
        # The MS-MARCO cross-encoder under-scores number-heavy tables, so it does not get the final
        # word: fuse the hybrid rank and the reranker rank (RRF again). Raw CE score is kept for the gate.
        ce_rank = {i: r for r, i in enumerate(sorted(range(len(cands)), key=lambda i: -ce_scores[i]))}
        fused = sorted(range(len(cands)), key=lambda i: -(1 / (RRF_K + i + 1) + 1 / (RRF_K + ce_rank[i] + 1)))
        per_company[c] = [(cands[i], ce_scores[i]) for i in fused]

    # balanced selection: each targeted company gets an equal share of the context window
    k = settings.context_k if not multi else settings.context_k + 4
    share = max(2, math.ceil(k / len(companies)))
    picked: list[tuple[Chunk, float]] = []
    for c in companies:
        cq = focus_query(q, c) if multi else q
        pins = [p for p in pinned_chunks(q, c)]
        pin_ids = {p.chunk_id for p in pins}
        if pins:
            pin_scores = ce.predict([(cq, p.text) for p in pins])
            picked.extend((p, float(s)) for p, s in zip(pins, pin_scores))
        rest = [x for x in per_company[c] if x[0].chunk_id not in pin_ids]
        picked.extend(rest[: max(2, share - len(pins))])
    return picked, companies
