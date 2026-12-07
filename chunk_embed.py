import json
import re
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer


MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
CHUNK_SIZE = 450
OVERLAP_CHARS = 50

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")


def _split_oversized_sentence(sentence: str, size: int) -> list[str]:
    words = sentence.split()
    segments: list[str] = []
    current = ""
    for word in words:
        if len(word) > size:
            if current:
                segments.append(current)
                current = ""
            segments.extend(word[index : index + size] for index in range(0, len(word), size))
            continue

        candidate = f"{current} {word}".strip()
        if current and len(candidate) > size:
            segments.append(current)
            current = word
        else:
            current = candidate

    if current:
        segments.append(current)
    return segments


def _split_long_paragraph(paragraph: str, size: int) -> list[str]:
    units: list[str] = []
    for sentence in _SENTENCE_BOUNDARY.split(paragraph):
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(sentence) <= size:
            units.append(sentence)
        else:
            units.extend(_split_oversized_sentence(sentence, size))
    return units


def _overlap_tail(text: str, overlap: int) -> str:
    if overlap <= 0 or len(text) <= overlap:
        return text[-overlap:] if overlap > 0 else ""

    tail = text[-overlap:]
    first_word_end = tail.find(" ")
    if first_word_end >= 0:
        tail = tail[first_word_end + 1 :]
    return tail.strip()


def chunk_text(
    text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP_CHARS
) -> list[str]:
    if size <= 0 or overlap < 0:
        raise ValueError("size must be positive and overlap cannot be negative")

    paragraphs = [paragraph.strip() for paragraph in re.split(r"\n\s*\n+", text)]
    units: list[str] = []
    for paragraph in paragraphs:
        if not paragraph:
            continue
        if len(paragraph) <= size:
            units.append(paragraph)
        else:
            units.extend(_split_long_paragraph(paragraph, size))

    chunks: list[str] = []
    current = ""
    for unit in units:
        candidate = f"{current}\n\n{unit}" if current else unit
        if current and len(candidate) <= size:
            current = candidate
            continue

        if current:
            chunks.append(current)
            maximum_prefix = max(0, size + overlap - len(unit) - 1)
            prefix = _overlap_tail(current, min(overlap, maximum_prefix))
            current = f"{prefix} {unit}".strip() if prefix else unit
        else:
            current = unit

    if current:
        chunks.append(current)
    return chunks


def load_documents(clean_dir: Path) -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    for path in sorted(clean_dir.glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        required_fields = {"source_id", "source", "metadata", "texte"}
        missing_fields = required_fields.difference(document)
        if missing_fields:
            raise ValueError(
                f"Missing fields in {path}: {', '.join(sorted(missing_fields))}"
            )
        if not document["texte"].strip():
            raise ValueError(f"Empty text in {path}")
        documents.append(document)

    if not documents:
        raise ValueError(f"No parsed documents found in {clean_dir}")
    return documents


def create_chunks(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for document in documents:
        document_chunks = chunk_text(document["texte"])
        for index, text in enumerate(document_chunks, start=1):
            chunks.append(
                {
                    "chunk_id": f"{document['source_id']}:{index:04d}",
                    "source_id": document["source_id"],
                    "source": document["source"],
                    "titre": document["metadata"]["titre"],
                    "url": document["metadata"]["url"],
                    "licence": document["metadata"]["licence"],
                    "chunk_index": index,
                    "nb_caracteres": len(text),
                    "texte": text,
                }
            )
    return chunks


def main() -> None:
    root = Path(__file__).resolve().parent
    documents = load_documents(root / "data" / "clean")
    chunks = create_chunks(documents)
    texts = [chunk["texte"] for chunk in chunks]

    model = SentenceTransformer(MODEL_NAME, device="cpu")
    vectors = model.encode(
        texts,
        batch_size=32,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    vectors = np.asarray(vectors, dtype=np.float32)
    if vectors.ndim != 2 or vectors.shape[0] != len(chunks):
        raise ValueError(
            f"Unexpected vector shape {vectors.shape} for {len(chunks)} chunks"
        )

    data_dir = root / "data"
    np.save(data_dir / "vectors.npy", vectors)
    (data_dir / "chunks.json").write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    config = {
        "model": MODEL_NAME,
        "chunking_strategy": "paragraph-first",
        "chunk_size": CHUNK_SIZE,
        "overlap_chars": OVERLAP_CHARS,
        "dimensions": int(vectors.shape[1]),
        "normalized": True,
        "date_traitement": date.today().isoformat(),
        "document_count": len(documents),
        "chunk_count": len(chunks),
    }
    (data_dir / "embedding_config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Created {len(chunks)} chunks from {len(documents)} documents "
        f"with {vectors.shape[1]}-dimensional vectors."
    )


if __name__ == "__main__":
    main()
