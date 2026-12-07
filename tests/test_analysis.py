import json
import tempfile
import unittest
from pathlib import Path

from analysis import analyze_corpus


class CorpusAnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.clean_dir = self.root / "clean"
        self.clean_dir.mkdir()
        self.chunks_path = self.root / "chunks.json"
        self._write_document(
            "OFF-01",
            "guide.html",
            "html",
            "Guide RGPD",
            "Les données personnelles et le traitement des données sont encadrés.",
        )
        self._write_document(
            "OFF-02",
            "avis.pdf",
            "pdf",
            "Avis sur les droits",
            "Le consentement et les droits des personnes sont importants.",
        )
        self.chunks_path.write_text(
            json.dumps(
                [
                    {
                        "chunk_id": "OFF-01:0001",
                        "source_id": "OFF-01",
                        "chunk_index": 1,
                        "texte": "Les données personnelles.",
                    },
                    {
                        "chunk_id": "OFF-01:0002",
                        "source_id": "OFF-01",
                        "chunk_index": 2,
                        "texte": "Traitement des données.",
                    },
                    {
                        "chunk_id": "OFF-02:0001",
                        "source_id": "OFF-02",
                        "chunk_index": 1,
                        "texte": "Consentement et droits.",
                    },
                ]
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def _write_document(
        self, source_id: str, source: str, format_: str, title: str, text: str
    ) -> None:
        record = {
            "source_id": source_id,
            "source": source,
            "format": format_,
            "metadata": {"titre": title},
            "texte": text,
        }
        (self.clean_dir / f"{source_id}.json").write_text(
            json.dumps(record, ensure_ascii=False),
            encoding="utf-8",
        )

    def test_builds_format_chunk_and_keyword_indicators(self) -> None:
        documents, chunks, keywords = analyze_corpus(self.clean_dir, self.chunks_path)

        self.assertEqual(len(documents), 2)
        self.assertEqual(documents["format"].value_counts().to_dict(), {"html": 1, "pdf": 1})
        self.assertEqual(chunks["texte_caracteres"].tolist(), [25, 23, 23])
        keyword_counts = keywords.set_index("mot_cle")["occurrences"]
        self.assertEqual(keyword_counts["données personnelles"], 1)
        self.assertEqual(keyword_counts["traitement"], 1)
        self.assertEqual(keyword_counts["consentement"], 1)

    def test_rejects_empty_document_directory(self) -> None:
        empty_directory = self.root / "empty"
        empty_directory.mkdir()

        with self.assertRaisesRegex(ValueError, "No parsed documents"):
            analyze_corpus(empty_directory, self.chunks_path)

    def test_rejects_chunk_with_unknown_source(self) -> None:
        chunk_data = json.loads(self.chunks_path.read_text(encoding="utf-8"))
        chunk_data[0]["source_id"] = "UNKNOWN"
        self.chunks_path.write_text(
            json.dumps(chunk_data),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "unknown source UNKNOWN"):
            analyze_corpus(self.clean_dir, self.chunks_path)


if __name__ == "__main__":
    unittest.main()
