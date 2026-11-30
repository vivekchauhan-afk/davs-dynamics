"""Central configuration (pydantic-settings reads values from env / .env)."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]          # project root (…/final)
BACKEND = ROOT / "backend"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    groq_api_key: str = ""
    answer_model: str = "openai/gpt-oss-120b"      # grounded answer generation
    guard_model: str = "openai/gpt-oss-20b"        # fast scope classifier

    embed_model: str = "BAAI/bge-small-en-v1.5"
    rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    pdf_dir: Path = ROOT / "pdf"
    index_dir: Path = BACKEND / "data" / "index"
    metrics_file: Path = BACKEND / "data" / "metrics.json"
    sources_file: Path = BACKEND / "data" / "sources.json"

    chunk_chars: int = 1200
    chunk_overlap: int = 200
    top_k_each: int = 40          # candidates from BM25 and from FAISS
    rerank_pool: int = 30         # fused candidates sent to the cross-encoder
    context_k: int = 8            # passages handed to the LLM
    min_rerank_score: float = -4.0  # below this the evidence is treated as absent


settings = Settings()

COMPANIES = {
    "tcs": {"name": "TCS", "full": "Tata Consultancy Services Ltd.", "file": "tcs.pdf",
            "aliases": ["tcs", "tata consultancy", "tata consultancy services"]},
    "infosys": {"name": "Infosys", "full": "Infosys Ltd.", "file": "infosys.pdf",
                "aliases": ["infosys", "infy"]},
    "hcltech": {"name": "HCLTech", "full": "HCL Technologies Ltd.", "file": "hcltech.pdf",
                "aliases": ["hcltech", "hcl tech", "hcl technologies", "hcl"]},
}
REPORT_TITLE = "Annual Report FY2025-26"
