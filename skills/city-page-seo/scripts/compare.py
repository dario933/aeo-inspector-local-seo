"""Compare supplied city copy. Python 3.10+ with no third-party dependencies."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

MAX_BYTES = 1_000_000
MIN_WORDS = 24
WORD = re.compile(r"\w+(?:['’]\w+)*|[$%€£]")
PLACE = "{place}"


def tokens(text: str) -> tuple[str, ...]:
    clean = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    return tuple(WORD.findall(clean))


@dataclass(frozen=True)
class Page:
    label: str
    length: int
    masked: int
    grams: frozenset[tuple[str, ...]]


def parse_page(raw: object, position: int) -> Page:
    if not isinstance(raw, dict):
        raise ValueError(f"Page {position} must be an object.")
    label, body, aliases = (raw.get(field) for field in ("label", "text", "places"))
    if not isinstance(label, str) or not label.strip() or len(label) > 120:
        raise ValueError(f"Page {position} needs a short label.")
    if not isinstance(body, str) or not body.strip() or len(body) > 50_000:
        raise ValueError(f"Page {position} needs 1 to 50,000 characters of body text.")
    if re.search(r"</?[a-z][a-z0-9-]*(?:\s|/?>)", body, re.I):
        raise ValueError(f"Page {position} needs plain text, not raw HTML.")
    if not isinstance(aliases, list) or not 1 <= len(aliases) <= 20:
        raise ValueError(f"Page {position} needs 1 to 20 explicit location spellings.")
    names = set()
    for alias in aliases:
        if not isinstance(alias, str) or len(alias) > 120 or not any(c.isalpha() for c in alias):
            raise ValueError(f"Page {position} contains an invalid place name.")
        name = tokens(alias)
        if not name:
            raise ValueError(f"Page {position} contains an empty place name.")
        names.add(name)
    ordered = sorted(names, key=len, reverse=True)
    words = tokens(body)
    masked: list[str] = []
    i = 0
    while i < len(words):
        for place in ordered:
            if words[i:i + len(place)] == place:
                masked.append(PLACE)
                i += len(place)
                break
        else:
            masked.append(words[i])
            i += 1
    count = masked.count(PLACE)
    grams = frozenset(tuple(masked[j:j + 4]) for j in range(len(masked) - 3))
    return Page(label.strip(), len(masked) - count, count, grams)


def compare(a: Page, b: Page) -> dict:
    result = {"pages": [a.label, b.label], "overlap_pct": None}
    if not a.masked or not b.masked:
        return {**result, "finding": "check place names"}
    if min(a.length, b.length) < MIN_WORDS or min(len(a.grams), len(b.grams)) < 10:
        return {**result, "finding": "insufficient distinct copy"}
    common = len(a.grams & b.grams)
    union = len(a.grams) + len(b.grams) - common
    overlap = common / union
    if a.grams == b.grams:
        finding = "same phrase set"
    elif overlap >= 0.80:
        finding = "high overlap"
    elif common / min(len(a.grams), len(b.grams)) >= 0.90:
        finding = "shorter phrase set largely repeated"
    else:
        finding = "inspect differences"
    return {**result, "overlap_pct": round(overlap * 100, 1), "finding": finding}


def review(rows: object) -> dict:
    if not isinstance(rows, list) or not 2 <= len(rows) <= 25:
        raise ValueError("Supply a JSON array of 2 to 25 comparable pages.")
    pages = [parse_page(raw, index) for index, raw in enumerate(rows, 1)]
    if len({p.label.casefold() for p in pages}) != len(pages):
        raise ValueError("Use a distinct label for every page, including the state.")
    return {
        "pages": [{"label": p.label, "places_masked": p.masked} for p in pages],
        "pairs": [compare(a, b) for a, b in combinations(pages, 2)],
        "note": "Review the original wording, dates, fees and locally verified exceptions.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", type=Path, help="UTF-8 JSON with label, places and text per page")
    args = parser.parse_args()
    try:
        if not args.pages.is_file():
            raise ValueError("Choose a regular JSON file.")
        with args.pages.open("rb") as source:
            data = source.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("The file exceeds 1,000,000 bytes.")
        report = review(json.loads(data.decode("utf-8-sig")))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
