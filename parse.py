import csv
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from lxml import html as lxml_html
import pdfplumber
import trafilatura
from docx import Document


_REQUIRED_COLUMNS = {
    "id",
    "fichier",
    "type",
    "titre",
    "url",
    "langue",
    "licence",
    "statut",
}
_LIST_ITEM = re.compile(r"^(?:[-*•▪◦]|\d{1,3}[.)]|[A-Za-z][.)])\s+")
_WORD_HYPHENATION = re.compile(
    r"(?<=[A-Za-zÀ-ÖØ-öø-ÿ])-[ \t]*\n[ \t]*(?=[a-zà-öø-ÿ])"
)


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u00ad", "").replace("\u200b", "")
    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _WORD_HYPHENATION.sub("", text)
    text = re.sub(r"[ \t\f\v]+", " ", text)

    paragraphs: list[str] = []
    for paragraph in re.split(r"\n\s*\n+", text):
        lines = [line.strip() for line in paragraph.splitlines() if line.strip()]
        if not lines:
            continue

        merged: list[str] = []
        current = lines[0]
        for line in lines[1:]:
            if _LIST_ITEM.match(line):
                merged.append(current)
                current = line
            else:
                current = f"{current} {line}"
        merged.append(current)
        paragraphs.append("\n".join(merged))

    return "\n\n".join(paragraphs).strip()


def _clean_pdf_pages(pages: list[str]) -> str:
    page_lines = [
        {
            re.sub(r"\s+", " ", line).strip().casefold()
            for line in page.splitlines()
            if line.strip() and not re.fullmatch(r"\d{1,4}", line.strip())
        }
        for page in pages
    ]
    threshold = max(2, math.ceil(len(pages) / 2))
    repeated_lines = {
        line
        for line, count in Counter(
            line for lines in page_lines for line in lines
        ).items()
        if count >= threshold
    }

    cleaned_pages: list[str] = []
    for page in pages:
        kept_lines: list[str] = []
        for line in page.splitlines():
            normalized = re.sub(r"\s+", " ", line).strip()
            if (
                not normalized
                or normalized.casefold() in repeated_lines
                or re.fullmatch(r"\d{1,4}", normalized)
            ):
                continue
            kept_lines.append(line)
        cleaned_pages.append("\n".join(kept_lines))

    return clean_text("\n\n".join(cleaned_pages))


def _read_pdf(path: Path) -> str:
    with pdfplumber.open(path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return _clean_pdf_pages(pages)


def _read_html(path: Path) -> str:
    raw_html = path.read_bytes()
    text = trafilatura.extract(
        raw_html,
        include_comments=False,
        include_tables=True,
        favor_precision=True,
    )
    if not text:
        raise ValueError(f"No article text could be extracted from {path}")

    text = clean_text(text)
    document = lxml_html.fromstring(
        raw_html,
        parser=lxml_html.HTMLParser(encoding="utf-8"),
    )
    existing_text = " ".join(text.casefold().split())
    existing_paragraphs = {
        " ".join(paragraph.casefold().split())
        for paragraph in text.split("\n\n")
    }
    additional_sections: list[str] = []
    for accordion in document.xpath(
        "//div[contains(concat(' ', normalize-space(@class), ' '), "
        "' ctn-gen-ascenseur ')]"
    ):
        bodies = accordion.xpath(
            ".//div[contains(concat(' ', normalize-space(@class), ' '), "
            "' ctn-gen-ascenseur-texte ')]"
        )
        if not bodies:
            continue

        missing_blocks: list[str] = []
        blocks = bodies[0].xpath(
            ".//p | .//li | .//div[contains(concat(' ', normalize-space(@class), "
            "' '), ' apparte ') and not(.//p)]"
        )
        for block in blocks:
            block_text = clean_text(" ".join(block.itertext()))
            normalized = " ".join(block_text.casefold().split())
            if normalized and normalized not in existing_text:
                missing_blocks.append(block_text)
                existing_text = f"{existing_text} {normalized}"

        titles = accordion.xpath(
            ".//span[contains(concat(' ', normalize-space(@class), ' '), "
            "' ctn-gen-ascenseur-titre ')]"
        )
        title = clean_text(" ".join(titles[0].itertext())) if titles else ""
        if title:
            normalized_title = " ".join(title.casefold().split())
            if normalized_title not in existing_paragraphs:
                missing_blocks.insert(0, title)
                existing_paragraphs.add(normalized_title)
        if missing_blocks:
            additional_sections.append("\n\n".join(missing_blocks))

    if additional_sections:
        text = clean_text(f"{text}\n\n" + "\n\n".join(additional_sections))
    return text


def _read_docx(path: Path) -> str:
    document = Document(path)
    parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return clean_text("\n\n".join(parts))


def _read_txt(path: Path) -> str:
    try:
        return clean_text(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as exc:
        raise ValueError(f"Text file is not valid UTF-8: {path}") from exc


def extract_text(path: Path) -> str:
    readers = {
        ".pdf": _read_pdf,
        ".html": _read_html,
        ".htm": _read_html,
        ".docx": _read_docx,
        ".txt": _read_txt,
    }
    reader = readers.get(path.suffix.lower())
    if reader is None:
        raise ValueError(f"Unsupported source format: {path.suffix or '(none)'}")
    text = reader(path)
    if not text:
        raise ValueError(f"No text could be extracted from {path}")
    return text


def load_sources(root: Path) -> list[tuple[dict[str, str], Path]]:
    csv_path = root / "sources.csv"
    raw_dir = (root / "data" / "raw").resolve()
    with csv_path.open(encoding="utf-8-sig", newline="") as source_file:
        reader = csv.DictReader(source_file, delimiter=";")
        if reader.fieldnames is None:
            raise ValueError(f"Missing CSV header in {csv_path}")
        missing_columns = _REQUIRED_COLUMNS.difference(reader.fieldnames)
        if missing_columns:
            raise ValueError(
                f"Missing columns in {csv_path}: {', '.join(sorted(missing_columns))}"
            )

        sources: list[tuple[dict[str, str], Path]] = []
        seen_ids: set[str] = set()
        for row in reader:
            if None in row:
                raise ValueError(f"Unexpected extra CSV fields in {csv_path}")
            if not all(row.get(column, "").strip() for column in _REQUIRED_COLUMNS):
                raise ValueError(f"Incomplete source row in {csv_path}: {row}")
            source_id = row["id"]
            if source_id in seen_ids:
                raise ValueError(f"Duplicate source ID in {csv_path}: {source_id}")
            seen_ids.add(source_id)

            relative_path = Path(row["fichier"])
            source_path = (root / relative_path).resolve()
            if source_path == raw_dir or raw_dir not in source_path.parents:
                raise ValueError(
                    f"Source path must stay inside data/raw: {row['fichier']}"
                )
            if not source_path.is_file():
                raise FileNotFoundError(
                    f"Source file for {source_id} does not exist: {source_path}"
                )
            sources.append((row, source_path))

    return sources


def parse_sources(root: Path) -> list[tuple[Path, dict[str, Any]]]:
    parsed: list[tuple[Path, dict[str, Any]]] = []
    for row, source_path in load_sources(root):
        text = extract_text(source_path)
        record: dict[str, Any] = {
            "source": source_path.name,
            "source_id": row["id"],
            "format": source_path.suffix.lower().lstrip("."),
            "date_traitement": date.today().isoformat(),
            "nb_caracteres": len(text),
            "metadata": {
                "type": row["type"],
                "titre": row["titre"],
                "url": row["url"],
                "langue": row["langue"],
                "licence": row["licence"],
            },
            "texte": text,
        }
        parsed.append((root / "data" / "clean" / f"{row['id']}.json", record))
    return parsed


def main() -> None:
    root = Path(__file__).resolve().parent
    parsed = parse_sources(root)
    output_dir = root / "data" / "clean"
    output_dir.mkdir(parents=True, exist_ok=True)

    for output_path, record in parsed:
        output_path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(f"Parsed {len(parsed)} documents into {output_dir}")


if __name__ == "__main__":
    main()
