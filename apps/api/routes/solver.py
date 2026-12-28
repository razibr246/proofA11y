from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from apps.api.ai.rag import search_wcag_corpus
from apps.api.core.oklch_solver import solve_oklch_contrast

router = APIRouter(prefix="/solve", tags=["solver"])


class OklchSolveRequest(BaseModel):
    fg_hex: str = Field(examples=["#ff7a45"])
    bg_hex: str = Field(examples=["#ffffff"])
    font_px: float = Field(default=16.0, ge=8.0, le=200.0)
    font_weight: int = Field(default=400, ge=100, le=900)


class RagSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500, examples=["sticky header obscures keyboard focus"])
    wcag_sc: str | None = Field(default=None, examples=["2.4.11"])
    limit: int = Field(default=3, ge=1, le=10)


@router.post("/oklch")
async def solve_oklch(payload: OklchSolveRequest):
    try:
        res = solve_oklch_contrast(
            fg_hex=payload.fg_hex,
            bg_hex=payload.bg_hex,
            font_px=payload.font_px,
            font_weight=payload.font_weight,
        )
        return res.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/rag")
async def rag_search(payload: RagSearchRequest):
    """Hybrid BM25 + Character-Ngram Cosine + Reciprocal Rank Fusion (RRF) WCAG 2.2 retrieval."""
    chunks = search_wcag_corpus(
        query=payload.query,
        wcag_sc=payload.wcag_sc,
        limit=payload.limit,
        include_scores=True,
    )
    return {
        "engine": "hybrid-bm25-cosine-rrf-k60",
        "query": payload.query,
        "results": chunks,
    }
