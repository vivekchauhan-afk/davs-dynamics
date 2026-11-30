"""Build / load the hybrid index: BM25 (lexical) + FAISS (dense, bge-small)."""
import json
import pickle
import re
from functools import lru_cache

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from .config import settings
from .schemas import Chunk

_TOKEN = re.compile(r"[a-z0-9₹%]+(?:[.,][0-9]+)*")
_STOP = set("""a an the of and or to in on for by with from at as is are was were be been this that
these those it its what which who how does do did has have had their our your about into than""".split())


def tokenize(text: str) -> list[str]:
    toks = []
    for t in _TOKEN.findall(text.lower()):
        if t in _STOP:
            continue
        toks.append(t)
        if "," in t:                         # index 1,78,650 also as 178650
            toks.append(t.replace(",", ""))
    return toks


@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(settings.embed_model, device="cpu")


def embed(texts: list[str], query: bool = False) -> np.ndarray:
    if query:  # bge retrieval instruction for queries
        texts = ["Represent this sentence for searching relevant passages: " + t for t in texts]
    v = embedder().encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=not query)
    return np.asarray(v, dtype="float32")


def build(chunks: list[Chunk]) -> None:
    d = settings.index_dir
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "chunks.jsonl", "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(c.model_dump_json() + "\n")
    bm25 = BM25Okapi([tokenize(f"{c.section} {c.text}") for c in chunks])
    with open(d / "bm25.pkl", "wb") as f:
        pickle.dump(bm25, f)
    vecs = embed([c.text for c in chunks])
    index = faiss.IndexFlatIP(vecs.shape[1])     # exact cosine search; ~5k vectors is tiny
    index.add(vecs)
    faiss.write_index(index, str(d / "faiss.index"))
    json.dump({"n_chunks": len(chunks), "embed_model": settings.embed_model},
              open(d / "meta.json", "w"))


class Index:
    def __init__(self):
        d = settings.index_dir
        if not (d / "faiss.index").exists():
            raise RuntimeError("Index not built. Run: python -m scripts.build_index")
        with open(d / "chunks.jsonl", encoding="utf-8") as f:
            self.chunks = [Chunk.model_validate_json(line) for line in f]
        self.by_id = {c.chunk_id: c for c in self.chunks}
        with open(d / "bm25.pkl", "rb") as f:
            self.bm25: BM25Okapi = pickle.load(f)
        self.faiss = faiss.read_index(str(d / "faiss.index"))
        self.company_arr = np.array([c.company for c in self.chunks])


@lru_cache(maxsize=1)
def get_index() -> Index:
    return Index()
