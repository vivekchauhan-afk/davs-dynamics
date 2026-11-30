"""Offline step: PDFs -> chunks -> BM25 + FAISS index on disk.  Run: python -m scripts.build_index"""
import time

from app.index import build
from app.ingest import ingest_all

if __name__ == "__main__":
    t = time.time()
    print("Extracting text + tables ...")
    chunks = ingest_all()
    print(f"Total chunks: {len(chunks)} ({sum(c.kind == 'table' for c in chunks)} tables). Embedding ...")
    build(chunks)
    print(f"Index built in {time.time() - t:.0f}s")
