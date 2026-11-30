"""Pydantic models shared by the API, the LLM contract and the guardrails."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Chunk(BaseModel):
    chunk_id: str
    company: str              # key: tcs | infosys | hcltech
    page: int                 # 1-based PDF page (what the viewer opens)
    section: str = ""
    kind: Literal["text", "table"] = "text"
    text: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)

    @field_validator("question")
    @classmethod
    def strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 3:
            raise ValueError("question too short")
        return v


class Citation(BaseModel):
    company: str
    report: str
    page: int
    section: str = ""
    quote: str
    chunk_id: str
    pdf_url: str


class GuardResult(BaseModel):
    allowed: bool
    category: Literal["ok", "pii", "architecture_probe", "prompt_injection",
                      "off_topic", "other_company", "investment_advice"] = "ok"
    message: str = ""
    redacted_question: str = ""


class AskResponse(BaseModel):
    status: Literal["answered", "not_found", "blocked", "error"]
    answer: str
    citations: list[Citation] = []
    guard: GuardResult | None = None
    retrieval: list[dict] = []      # debug: top passages + scores (shown in UI "evidence")
    latency_ms: int = 0


# ---- strict contract for the LLM's JSON output ----
class LLMCitation(BaseModel):
    chunk_id: str
    quote: str = Field(..., description="verbatim span copied from that passage")


class LLMAnswer(BaseModel):
    found: bool
    answer: str = ""
    citations: list[LLMCitation] = []


class GuardLLM(BaseModel):
    category: Literal["in_scope", "off_topic", "architecture_probe", "prompt_injection",
                      "investment_advice", "other_company"]
    reason: str = ""
