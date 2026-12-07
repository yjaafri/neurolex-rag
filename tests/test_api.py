import unittest
from collections import Counter

from fastapi.testclient import TestClient

from api import (
    _bm25_rank,
    _diversify_sources,
    _expand_legal_basis_query,
    _prioritize_lexical_matches,
    _reciprocal_rank_fusion,
    _tokens,
    app,
)


class SearchRequestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_search_rejects_blank_question(self) -> None:
        response = self.client.post("/search", json={"question": "   "})
        self.assertEqual(response.status_code, 422)

    def test_search_rejects_k_outside_supported_range(self) -> None:
        response = self.client.post(
            "/search",
            json={"question": "Question de test", "k": 21},
        )
        self.assertEqual(response.status_code, 422)


class HybridSearchHelpersTests(unittest.TestCase):
    def test_tokens_normalize_french_accents_and_ligatures(self) -> None:
        self.assertEqual(
            _tokens("L’intérêt légitime et l’obligation légale"),
            ["l", "interet", "legitime", "et", "l", "obligation", "legale"],
        )

    def test_bm25_ranks_matching_passage_above_unrelated_passage(self) -> None:
        term_frequencies = [
            Counter(["finalite", "donnees", "personnelles"]),
            Counter(["securite", "traitement"]),
        ]
        document_frequencies = Counter(
            {"finalite": 1, "donnees": 1, "personnelles": 1, "securite": 1, "traitement": 1}
        )

        ranked = _bm25_rank(
            "finalité des données",
            term_frequencies,
            [3, 2],
            document_frequencies,
            2.5,
            2,
        )

        self.assertEqual(ranked, [0])

    def test_rrf_and_diversification_allow_two_passages_per_source(self) -> None:
        scores = _reciprocal_rank_fusion(["a", "b"], ["b", "c"])
        ranked_results = [
            {"id": "a", "source_id": "OFF-01"},
            {"id": "b", "source_id": "OFF-01"},
            {"id": "c", "source_id": "OFF-02"},
            {"id": "d", "source_id": "OFF-01"},
        ]

        self.assertGreater(scores["b"], scores["a"])
        self.assertEqual(
            [result["id"] for result in _diversify_sources(ranked_results, 3)],
            ["a", "b", "c"],
        )

    def test_diversification_allows_more_passages_for_larger_top_k(self) -> None:
        ranked_results = [
            {"id": f"a-{index}", "source_id": "OFF-01"} for index in range(6)
        ] + [
            {"id": f"b-{index}", "source_id": "OFF-02"} for index in range(6)
        ] + [
            {"id": f"c-{index}", "source_id": "OFF-03"} for index in range(6)
        ]

        selected = _diversify_sources(ranked_results, 10)
        source_counts = Counter(result["source_id"] for result in selected)

        self.assertEqual(len(selected), 10)
        self.assertLessEqual(source_counts["OFF-01"], 4)
        self.assertLessEqual(source_counts["OFF-02"], 4)

    def test_expands_legal_basis_queries_with_basis_names(self) -> None:
        question = "Quelles bases légales peuvent justifier ce traitement ?"

        expanded = _expand_legal_basis_query(question)

        self.assertIn("consentement", expanded)
        self.assertIn("interet legitime", expanded)
        self.assertIn("obligation legale", expanded)
        self.assertEqual(
            _expand_legal_basis_query("Comment définir la finalité ?"),
            "Comment définir la finalité ?",
        )

    def test_prioritizes_top_lexical_matches_without_dropping_semantic_candidates(
        self,
    ) -> None:
        self.assertEqual(
            _prioritize_lexical_matches(
                ["semantic", "lexical-2", "lexical-1", "other"],
                ["lexical-1", "lexical-2", "missing"],
                2,
            ),
            ["lexical-1", "lexical-2", "semantic", "other"],
        )


if __name__ == "__main__":
    unittest.main()
