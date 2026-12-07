import unittest

from chunk_embed import chunk_text


class ChunkTextTests(unittest.TestCase):
    def test_keeps_short_paragraphs_together(self) -> None:
        text = "Premier paragraphe.\n\nDeuxième paragraphe."
        self.assertEqual(chunk_text(text, size=100, overlap=10), [text])

    def test_splits_long_paragraphs_and_overlaps_chunks(self) -> None:
        sentences = [
            " ".join(["Données"] * 30) + ".",
            " ".join(["Modèles"] * 30) + ".",
            " ".join(["Respect"] * 30) + ".",
        ]
        chunks = chunk_text(" ".join(sentences), size=120, overlap=20)
        self.assertGreater(len(chunks), 1)
        self.assertLessEqual(max(map(len, chunks)), 140)
        self.assertTrue(any(
            chunks[index - 1][-10:] in chunks[index]
            for index in range(1, len(chunks))
        ))

    def test_splits_sentences_that_exceed_the_target(self) -> None:
        text = " ".join(["mot"] * 90)
        chunks = chunk_text(text, size=100, overlap=10)
        self.assertGreater(len(chunks), 1)
        self.assertLessEqual(max(map(len, chunks)), 110)

    def test_rejects_invalid_chunk_parameters(self) -> None:
        with self.assertRaises(ValueError):
            chunk_text("Texte.", size=0)
        with self.assertRaises(ValueError):
            chunk_text("Texte.", overlap=-1)


if __name__ == "__main__":
    unittest.main()
