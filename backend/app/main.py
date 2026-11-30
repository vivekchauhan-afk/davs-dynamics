"""FastAPI app: /api/ask (R2), /api/metrics (R1), /api/sources, /pdf/* (citation deep links)."""
import json
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import ROOT, settings
from .guardrails import find_pii
from .index import get_index
from .metrics import load_metrics
from .qa import answer
from .retriever import reranker
from .schemas import AskRequest, AskResponse

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Annual Report Analyst", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["*"])


@app.on_event("startup")
def warm() -> None:
    get_index()
    reranker()
    load_metrics()
    log.info("Index, reranker and metrics loaded")


@app.get("/api/health")
def health():
    return {"status": "ok", "chunks": len(get_index().chunks)}


@app.post("/api/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    res = answer(req.question)
    # audit log never stores raw PII
    q = res.guard.redacted_question if res.guard else req.question
    if find_pii(q):
        q = "[REDACTED]"
    log.info("ask status=%s guard=%s q=%r", res.status, res.guard.category if res.guard else "-", q)
    return res


@app.get("/api/metrics")
def metrics():
    return load_metrics()


@app.get("/api/sources")
def sources():
    return json.loads(settings.sources_file.read_text(encoding="utf-8"))


@app.get("/api/eval")
def eval_results():
    p = settings.index_dir.parent / "eval_results.json"
    if not p.exists():
        raise HTTPException(404, "Run: python -m scripts.evaluate")
    return json.loads(p.read_text(encoding="utf-8"))


app.mount("/pdf", StaticFiles(directory=settings.pdf_dir), name="pdf")

# Serve the built React app (frontend/dist) from the same port when it exists
_dist = ROOT / "frontend" / "dist"
if _dist.exists():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        return FileResponse(_dist / "index.html")
