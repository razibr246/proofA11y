from apps.api.ai.rag import search_wcag_corpus


def test_hybrid_rrf_rag_ranks_relevant_wcag_sc_first() -> None:
    results = search_wcag_corpus(
        "sticky header obscures keyboard focus",
        wcag_sc="2.4.11",
        limit=3,
        include_scores=True,
    )
    assert len(results) == 3
    assert results[0]["wcag_sc"] == "2.4.11"
    scores = results[0]["retrieval_scores"]
    assert "bm25" in scores
    assert "cosine_ngram" in scores
    assert "rrf_fused" in scores
    assert scores["rrf_fused"] > 0


def test_hybrid_rrf_rag_handles_typo_without_sc_hint() -> None:
    results = search_wcag_corpus("keybord trap escap modal", limit=2, include_scores=True)
    assert len(results) == 2
    assert results[0]["wcag_sc"] == "2.1.2"
