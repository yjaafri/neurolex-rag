import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document

from parse import _clean_pdf_pages, clean_text, extract_text


class CleanTextTests(unittest.TestCase):
    def test_joins_hyphenated_words_and_wrapped_lines(self) -> None:
        text = "Les don-\nnées personnelles  \n sont utilisées."
        self.assertEqual(clean_text(text), "Les données personnelles sont utilisées.")

    def test_preserves_paragraphs_and_list_items(self) -> None:
        text = "Introduction\nSuite.\n\n- Première règle\n- Deuxième règle"
        self.assertEqual(
            clean_text(text),
            "Introduction Suite.\n\n- Première règle\n- Deuxième règle",
        )

    def test_removes_repeated_pdf_headers_and_page_numbers(self) -> None:
        text = _clean_pdf_pages(
            [
                "Rapport CNIL\nTexte de la première page.\n1",
                "Rapport CNIL\nTexte de la deuxième page.\n2",
            ]
        )
        self.assertNotIn("Rapport CNIL", text)
        self.assertNotIn("\n1\n", text)
        self.assertIn("Texte de la première page.", text)
        self.assertIn("Texte de la deuxième page.", text)


class FormatReaderTests(unittest.TestCase):
    def test_reads_html_main_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "article.html"
            path.write_text(
                "<html><body><article><h1>Article de test</h1>"
                "<p>Le texte principal est conservé.</p></article></body></html>",
                encoding="utf-8",
            )
            text = extract_text(path)
        self.assertIn("Le texte principal est conservé.", text)

    def test_reads_html_collapsed_sections(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "article.html"
            path.write_text(
                "<html><head><meta charset='utf-8'></head><body>"
                "<article><p>Texte principal.</p></article>"
                "<div class='ctn-gen-ascenseur'>"
                "<span class='ctn-gen-ascenseur-titre'>Consentement</span>"
                "<div class='ctn-gen-ascenseur-texte'>"
                "<p>Le consentement doit être libre et éclairé.</p>"
                "<ul><li>Première condition.</li><li>Deuxième condition.</li></ul>"
                "</div></div></body></html>",
                encoding="utf-8",
            )
            text = extract_text(path)

        self.assertIn("Consentement", text)
        self.assertIn("Le consentement doit être libre et éclairé.", text)
        self.assertIn("Première condition.", text)
        self.assertIn("Deuxième condition.", text)

    def test_keeps_collapsed_section_title_when_content_is_already_extracted(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "article.html"
            path.write_text(
                "<html><body><div class='ctn-gen-ascenseur'>"
                "<span class='ctn-gen-ascenseur-titre'>Section repliée</span>"
                "<div class='ctn-gen-ascenseur-texte'>"
                "<p>Déjà extrait.</p></div></div></body></html>",
                encoding="utf-8",
            )
            with patch(
                "parse.trafilatura.extract",
                return_value="Texte principal.\n\nDéjà extrait.",
            ):
                text = extract_text(path)

        self.assertIn("Section repliée", text)
        self.assertEqual(text.count("Déjà extrait."), 1)

    def test_reads_docx_paragraphs_and_tables(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "article.docx"
            document = Document()
            document.add_paragraph("Texte du document.")
            table = document.add_table(rows=1, cols=1)
            table.cell(0, 0).text = "Texte du tableau."
            document.save(path)
            text = extract_text(path)
        self.assertIn("Texte du document.", text)
        self.assertIn("Texte du tableau.", text)

    def test_reads_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "article.txt"
            path.write_text("Texte français.", encoding="utf-8")
            text = extract_text(path)
        self.assertEqual(text, "Texte français.")

    def test_rejects_non_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "article.txt"
            path.write_bytes(b"\xff")
            with self.assertRaisesRegex(ValueError, "not valid UTF-8"):
                extract_text(path)


if __name__ == "__main__":
    unittest.main()
