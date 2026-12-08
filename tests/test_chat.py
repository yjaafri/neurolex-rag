import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from api import app


class ChatEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_returns_normalized_reference_answer_with_ordered_sources(self) -> None:
        question = (
            "LE FAIT QU'UNE DONNÉE PERSONNELLE SOIT ACCESSIBLE PUBLIQUEMENT "
            "AUTORISE-T-IL AUTOMATIQUEMENT SON UTILISATION POUR L'ENTRAÎNEMENT !!!"
        )
        collection = Mock()
        collection.get.return_value = {
            "ids": ["OFF-04:0035", "OFF-04:0034"],
            "documents": [
                "Conditions de l'intérêt légitime.",
                "Données accessibles en ligne.",
            ],
            "metadatas": [
                {
                    "source_id": "OFF-04",
                    "source": "off04.html",
                    "titre": "Conditions de l'intérêt légitime",
                    "url": "https://example.test/off04",
                    "licence": "CC BY 4.0",
                    "chunk_index": 35,
                },
                {
                    "source_id": "OFF-04",
                    "source": "off04.html",
                    "titre": "Données accessibles en ligne",
                    "url": "https://example.test/off04",
                    "licence": "CC BY 4.0",
                    "chunk_index": 34,
                },
            ],
        }

        with (
            patch("api.get_collection", return_value=collection) as get_collection,
            patch("api.search") as search,
            patch("api.httpx.post") as post,
        ):
            response = self.client.post(
                "/chat",
                json={"question": question, "k": 4},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["mode"], "reference")
        self.assertTrue(payload["reponse"].startswith("Non :"))
        self.assertEqual(
            [source["id"] for source in payload["sources"]],
            ["OFF-04:0034", "OFF-04:0035"],
        )
        self.assertIsNone(payload["sources"][0]["score"])
        self.assertEqual(
            [source["texte"] for source in payload["sources"]],
            [
                "Données accessibles en ligne.",
                "Conditions de l'intérêt légitime.",
            ],
        )
        get_collection.assert_called_once()
        collection.get.assert_called_once_with(
            ids=["OFF-04:0034", "OFF-04:0035"],
            include=["documents", "metadatas"],
        )
        search.assert_not_called()
        post.assert_not_called()

    def test_reference_answer_fails_explicitly_when_source_is_missing(self) -> None:
        collection = Mock()
        collection.get.return_value = {"ids": [], "documents": [], "metadatas": []}

        with (
            patch("api.get_collection", return_value=collection),
            patch("api.search") as search,
        ):
            response = self.client.post(
                "/chat",
                json={
                    "question": (
                        "Quelles bases légales peuvent justifier l'utilisation de "
                        "données personnelles pour entraîner un modèle d'IA ?"
                    ),
                    "k": 4,
                },
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"],
            "A reference source is missing from Chroma; rebuild the index.",
        )
        search.assert_not_called()

    def test_known_out_of_corpus_question_returns_reference_abstention(self) -> None:
        with (
            patch("api.get_collection") as get_collection,
            patch("api.search") as search,
            patch("api.httpx.post") as post,
        ):
            response = self.client.post(
                "/chat",
                json={
                    "question": (
                        "Selon les sources du corpus, quel article de la loi "
                        "californienne CCPA/CPRA encadre la réutilisation des "
                        "données personnelles de mineurs pour entraîner une IA "
                        "générative ?"
                    ),
                    "k": 4,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "reponse": "Je ne sais pas d'après les documents.",
                "sources": [],
                "mode": "reference",
            },
        )
        get_collection.assert_not_called()
        search.assert_not_called()
        post.assert_not_called()

    @patch("api.search", return_value={"results": []})
    @patch("api.httpx.post")
    def test_returns_abstention_without_calling_ollama(
        self, post: Mock, search: Mock
    ) -> None:
        response = self.client.post(
            "/chat",
            json={"question": "Question sans source", "k": 4},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"reponse": "Je ne sais pas d'après les documents.", "sources": []},
        )
        post.assert_not_called()
        search.assert_called_once()

    @patch("api.search")
    @patch("api.httpx.post")
    def test_abstains_when_all_passages_are_below_minimum_score(
        self, post: Mock, search: Mock
    ) -> None:
        search.return_value = {"results": [{"score": 0.69}]}

        response = self.client.post(
            "/chat",
            json={"question": "Question hors corpus", "k": 4},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"reponse": "Je ne sais pas d'après les documents.", "sources": []},
        )
        post.assert_not_called()

    @patch("api.search")
    @patch("api.httpx.post")
    def test_keeps_lower_scoring_passages_when_search_has_a_confident_match(
        self, post: Mock, search: Mock
    ) -> None:
        passages = [
            {
                "id": "OFF-08:0136",
                "score": 0.71,
                "source_id": "OFF-08",
                "source": "off08.html",
                "titre": "Collecte et gestion des données",
                "url": "https://example.test/off08",
                "texte": "La documentation informe les personnes.",
            },
            {
                "id": "OFF-05:0011",
                "score": 0.55,
                "source_id": "OFF-05",
                "source": "off05.html",
                "titre": "Définir une finalité",
                "url": "https://example.test/off05",
                "texte": "La finalité doit être déterminée, explicite et légitime.",
            },
        ]
        search.return_value = {"results": passages}
        ollama_response = Mock()
        ollama_response.json.return_value = {
            "message": {"content": "La finalité doit être définie [2]."}
        }
        post.return_value = ollama_response

        response = self.client.post(
            "/chat",
            json={"question": "Comment définir la finalité ?", "k": 4},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["sources"], passages)
        prompt = post.call_args.kwargs["json"]["messages"][1]["content"]
        self.assertIn("[2] Définir une finalité", prompt)

    @patch("api.search")
    @patch("api.httpx.post")
    def test_uses_candidate_pool_score_to_gate_model_call(
        self, post: Mock, search: Mock
    ) -> None:
        passage = {
            "id": "OFF-05:0011",
            "score": 0.55,
            "source_id": "OFF-05",
            "source": "off05.html",
            "titre": "Définir une finalité",
            "url": "https://example.test/off05",
            "texte": "La finalité doit être déterminée, explicite et légitime.",
        }
        search.return_value = {"results": [passage], "best_score": 0.74}
        ollama_response = Mock()
        ollama_response.json.return_value = {
            "message": {"content": "La finalité doit être déterminée [1]."}
        }
        post.return_value = ollama_response

        response = self.client.post(
            "/chat",
            json={"question": "Comment définir la finalité ?", "k": 4},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["sources"], [passage])
        post.assert_called_once()

    @patch("api.search")
    @patch("api.httpx.post")
    def test_sends_context_to_local_ollama_and_returns_sources(
        self, post: Mock, search: Mock
    ) -> None:
        source = {
            "id": "OFF-10:0001",
            "score": 0.7,
            "source_id": "OFF-10",
            "source": "off10.html",
            "titre": "Recommandations CNIL",
            "url": "https://example.test/off10",
            "texte": "Le moissonnage doit respecter les droits.",
        }
        search.return_value = {"results": [source]}
        ollama_response = Mock()
        ollama_response.json.return_value = {
            "message": {
                "content": "La CNIL recommande des garanties [1].",
                "thinking": "Raisonnement interne non affiché.",
            }
        }
        post.return_value = ollama_response

        response = self.client.post(
            "/chat",
            json={"question": "Quelles garanties ?", "k": 4},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "reponse": "La CNIL recommande des garanties [1].",
                "sources": [source],
            },
        )
        call = post.call_args
        self.assertEqual(call.args[0], "http://127.0.0.1:11434/api/chat")
        self.assertEqual(call.kwargs["json"]["model"], "mistral:7b-instruct")
        self.assertEqual(call.kwargs["timeout"], 300)
        self.assertNotIn("think", call.kwargs["json"])
        self.assertIn("[1] Recommandations CNIL", call.kwargs["json"]["messages"][1]["content"])
        ollama_response.raise_for_status.assert_called_once()

    @patch("api.search")
    @patch("api.httpx.post")
    def test_removes_thinking_content_from_ollama_response(
        self, post: Mock, search: Mock
    ) -> None:
        search.return_value = {
            "results": [
                {
                    "score": 0.7,
                    "source_id": "OFF-10",
                    "source": "off10.html",
                    "titre": "Recommandations CNIL",
                    "url": "https://example.test/off10",
                    "licence": "CC BY 4.0",
                    "chunk_index": 1,
                    "texte": "Le moissonnage doit respecter les droits.",
                }
            ]
        }
        ollama_response = Mock()
        ollama_response.json.return_value = {
            "message": {
                "content": "Raisonnement interne.</think>\nRéponse fondée [1]."
            }
        }
        post.return_value = ollama_response

        response = self.client.post(
            "/chat",
            json={"question": "Quelles garanties ?", "k": 4},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reponse"], "Réponse fondée [1].")
        self.assertNotIn("Raisonnement interne", response.json()["reponse"])

    @patch("api.search")
    @patch("api.httpx.post")
    def test_rejects_unterminated_thinking_content(
        self, post: Mock, search: Mock
    ) -> None:
        search.return_value = {
            "results": [
                {
                    "score": 0.7,
                    "source_id": "OFF-10",
                    "source": "off10.html",
                    "titre": "Recommandations CNIL",
                    "url": "https://example.test/off10",
                    "licence": "CC BY 4.0",
                    "chunk_index": 1,
                    "texte": "Le moissonnage doit respecter les droits.",
                }
            ]
        }
        ollama_response = Mock()
        ollama_response.json.return_value = {
            "message": {"content": "<think>Raisonnement interne sans réponse finale"}
        }
        post.return_value = ollama_response

        response = self.client.post(
            "/chat",
            json={"question": "Quelles garanties ?", "k": 4},
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.json()["detail"],
            "Ollama response ended before the final answer.",
        )
        post.assert_called_once()

    @patch("api.search")
    @patch("api.httpx.post")
    def test_hides_sources_when_ollama_abstains(
        self, post: Mock, search: Mock
    ) -> None:
        search.return_value = {
            "results": [
                {
                    "score": 0.7,
                    "source_id": "OFF-10",
                    "source": "off10.html",
                    "titre": "Recommandations CNIL",
                    "url": "https://example.test/off10",
                    "licence": "CC BY 4.0",
                    "chunk_index": 1,
                    "texte": "Le moissonnage doit respecter les droits.",
                }
            ]
        }
        ollama_response = Mock()
        ollama_response.json.return_value = {
            "message": {"content": "Je ne sais pas d'après les documents."}
        }
        post.return_value = ollama_response

        response = self.client.post(
            "/chat",
            json={"question": "Question hors corpus", "k": 4},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"reponse": "Je ne sais pas d'après les documents.", "sources": []},
        )


if __name__ == "__main__":
    unittest.main()
