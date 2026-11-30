# REPORT — Annual Report Analyst (TCS · Infosys · HCLTech, FY2025-26)

**1. Approach.** PyMuPDF extracts text and tables into chunks that never cross a page. Retrieval is per company: BM25 plus FAISS, merged with Reciprocal Rank Fusion, then a cross-encoder rerank. gpt-oss-120b answers in strict JSON. Four gates follow: guardrails, a retrieval threshold, a check that each quote appears verbatim in its cited passage, and a check that every number appears in a cited passage. Any failure returns "Not found in the reports". Chart values are hand-curated and auto-verified on their cited page.

**2. Tools.** FastAPI, Pydantic, PyMuPDF, rank-bm25, FAISS, bge-small-en-v1.5, ms-marco-MiniLM-L-6, Groq gpt-oss-120b/20b, React, Vite, Recharts.

**3. Constraints.** 4.5-hour build; Groq free tier (8k tokens/min per model); CPU only; 360–485-page multi-column PDFs.

**4. Assumptions.** All reports cover FY2025-26 (April–March) under Ind AS, using consolidated figures. Citations use PDF page numbers. Metric definitions differ, and the chart states each one.

**5. Design decisions.**
- Chunks are bounded by the page.
- Chart values are curated and machine-verified, not extracted automatically.
- Comparison questions get an equal context share per company, and the verified source page is pinned for chart metrics.
- Reranker and hybrid ranks are fused, because the cross-encoder under-ranks tables.
- Layered guardrails: rules for PII, injection, architecture probes and investment advice, then an LLM scope classifier.

**6. AI-assistant support.** Claude Code helped with architecture, code, tests and extraction debugging. We verified its work by checking chart values against the PDFs, with 23 unit tests and a 26-question evaluation set (26/26 pass).

**7. Prior work.** Reciprocal Rank Fusion (Cormack et al., 2009); BGE embeddings (BAAI); Sentence-Transformers cross-encoders.

**8. Failed attempts.**
- Sorted extraction interleaved columns.
- TCS's font encoding garbled digits.
- The reranker alone missed the Infosys turnover table.
- Whole-question queries failed on comparisons.
- The scope classifier refused answerable-domain questions.
- The fallback model misread a KPI panel (31.6% ROE given as margin).
- TensorFlow broke the transformers import.

Details are in the README.
