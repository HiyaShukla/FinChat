"""Loads and validates the FAQ file, the bot's only source of truth."""

import json
from dataclasses import dataclass
from pathlib import Path

TEXT_FIELDS = ("id", "category", "question", "answer")


class FAQValidationError(ValueError):
    """The FAQ file is missing or invalid."""


@dataclass(frozen=True)
class FAQ:
    id: str
    category: str
    question: str
    answer: str
    keywords: tuple[str, ...]


def load_faqs(path: Path) -> list[FAQ]:
    """Read the FAQ file. Raises FAQValidationError if anything is wrong."""
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise FAQValidationError(f"FAQ file not found: {path}") from None
    except json.JSONDecodeError as error:
        raise FAQValidationError(f"FAQ file is not valid JSON: {error}") from error

    if not isinstance(entries, list) or not entries:
        raise FAQValidationError("FAQ file must be a non-empty list")

    faqs = [_parse_entry(entry, position) for position, entry in enumerate(entries, 1)]
    _check_unique_ids(faqs)
    return faqs


def _parse_entry(entry: object, position: int) -> FAQ:
    if not isinstance(entry, dict):
        raise FAQValidationError(f"Entry {position}: must be an object")

    label = f"Entry {position} (id={entry.get('id', 'missing')})"

    for field in TEXT_FIELDS:
        if field not in entry:
            raise FAQValidationError(f"{label}: missing field '{field}'")
        if not _is_text(entry[field]):
            raise FAQValidationError(f"{label}: '{field}' must be non-empty text")

    if "keywords" not in entry:
        raise FAQValidationError(f"{label}: missing field 'keywords'")
    keywords = entry["keywords"]
    if not isinstance(keywords, list) or not keywords or not all(map(_is_text, keywords)):
        raise FAQValidationError(f"{label}: 'keywords' must be a non-empty list of text")

    return FAQ(**{field: entry[field] for field in TEXT_FIELDS}, keywords=tuple(keywords))


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_unique_ids(faqs: list[FAQ]) -> None:
    seen: set[str] = set()
    for faq in faqs:
        if faq.id in seen:
            raise FAQValidationError(f"Duplicate id: {faq.id}")
        seen.add(faq.id)
