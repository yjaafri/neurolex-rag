import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd


_KEYWORD_VARIANTS = {
    "RGPD": (("rgpd",),),
    "IA": (("ia",),),
    "données personnelles": (("donnees", "personnelles"), ("donnee", "personnelle")),
    "traitement": (("traitement",), ("traitements",)),
    "personnes": (("personne",), ("personnes",)),
    "modèles": (("modele",), ("modeles",)),
    "intelligence artificielle": (("intelligence", "artificielle"),),
    "consentement": (("consentement",), ("consentements",)),
    "finalité": (("finalite",), ("finalites",)),
    "intérêt légitime": (("interet", "legitime"), ("interet", "legitimes")),
    "droits": (("droit",), ("droits",)),
    "collecte": (("collecte",), ("collectes",)),
    "sécurité": (("securite",), ("securites",)),
    "entraînement": (("entrainement",), ("entrainements",)),
    "anonymisation": (("anonymisation",),),
    "responsable": (("responsable",), ("responsables",)),
    "risques": (("risque",), ("risques",)),
    "moissonnage": (("moissonnage",),),
}
_TOKEN_PATTERN = re.compile(r"[a-z]+")


def _tokens(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", text.casefold())
    ascii_words = "".join(
        character
        for character in normalized.replace("œ", "oe").replace("æ", "ae")
        if not unicodedata.combining(character)
    )
    return _TOKEN_PATTERN.findall(ascii_words)


def _count_keyword(tokens: list[str], variants: tuple[tuple[str, ...], ...]) -> int:
    count = 0
    for variant in variants:
        width = len(variant)
        count += sum(
            tuple(tokens[index : index + width]) == variant
            for index in range(len(tokens) - width + 1)
        )
    return count


def _read_document(path: Path) -> dict[str, Any]:
    document = json.loads(path.read_text(encoding="utf-8"))
    required = {"source_id", "source", "format", "metadata", "texte"}
    missing = required.difference(document) if isinstance(document, dict) else required
    if missing:
        raise ValueError(f"Missing fields in {path}: {', '.join(sorted(missing))}")
    if not isinstance(document["metadata"], dict) or not document["metadata"].get("titre"):
        raise ValueError(f"Missing metadata.titre in {path}")
    if not isinstance(document["texte"], str) or not document["texte"].strip():
        raise ValueError(f"Empty or invalid text in {path}")
    if not all(isinstance(document[field], str) and document[field].strip() for field in ("source_id", "source", "format")):
        raise ValueError(f"Invalid source metadata in {path}")
    return document


def analyze_corpus(
    clean_dir: Path, chunks_path: Path
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    document_paths = sorted(clean_dir.glob("*.json"))
    if not document_paths:
        raise ValueError(f"No parsed documents found in {clean_dir}")

    documents: list[dict[str, Any]] = []
    keyword_totals: Counter[str] = Counter()
    seen_source_ids: set[str] = set()
    for path in document_paths:
        document = _read_document(path)
        source_id = document["source_id"]
        if source_id in seen_source_ids:
            raise ValueError(f"Duplicate source ID in {clean_dir}: {source_id}")
        seen_source_ids.add(source_id)

        text = document["texte"]
        tokens = _tokens(text)
        documents.append(
            {
                "source_id": source_id,
                "source": document["source"],
                "titre": document["metadata"]["titre"],
                "format": document["format"].lower().lstrip("."),
                "texte_caracteres": len(text),
                "mots": len(tokens),
            }
        )
        for keyword, variants in _KEYWORD_VARIANTS.items():
            keyword_totals[keyword] += _count_keyword(tokens, variants)

    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    if not isinstance(chunks, list) or not chunks:
        raise ValueError(f"No chunks found in {chunks_path}")

    chunk_rows: list[dict[str, Any]] = []
    for index, chunk in enumerate(chunks):
        required = {"chunk_id", "source_id", "chunk_index", "texte"}
        missing = required.difference(chunk) if isinstance(chunk, dict) else required
        if missing:
            raise ValueError(
                f"Missing fields in chunk {index} from {chunks_path}: "
                f"{', '.join(sorted(missing))}"
            )
        if chunk["source_id"] not in seen_source_ids:
            raise ValueError(
                f"Chunk {chunk['chunk_id']} refers to unknown source "
                f"{chunk['source_id']}"
            )
        if not isinstance(chunk["texte"], str) or not chunk["texte"].strip():
            raise ValueError(f"Chunk {chunk['chunk_id']} has empty or invalid text")
        if not isinstance(chunk["chunk_index"], int):
            raise ValueError(f"Chunk {chunk['chunk_id']} has invalid chunk_index")
        chunk_rows.append(
            {
                "chunk_id": chunk["chunk_id"],
                "source_id": chunk["source_id"],
                "chunk_index": chunk["chunk_index"],
                "texte_caracteres": len(chunk["texte"]),
            }
        )

    keyword_rows = [
        {"mot_cle": keyword, "occurrences": occurrences}
        for keyword, occurrences in keyword_totals.items()
    ]
    return (
        pd.DataFrame(documents),
        pd.DataFrame(chunk_rows),
        pd.DataFrame(keyword_rows).sort_values(
            ["occurrences", "mot_cle"], ascending=[False, True], ignore_index=True
        ),
    )
