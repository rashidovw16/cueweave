"""Offline search over attributed text fragments."""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass

_UZ = dict(
    zip(
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюяўқғҳ",
        [
            "a",
            "b",
            "v",
            "g",
            "d",
            "e",
            "yo",
            "j",
            "z",
            "i",
            "y",
            "k",
            "l",
            "m",
            "n",
            "o",
            "p",
            "r",
            "s",
            "t",
            "u",
            "f",
            "x",
            "ts",
            "ch",
            "sh",
            "sh",
            "'",
            "i",
            "-",
            "e",
            "yu",
            "ya",
            "o'",
            "q",
            "g'",
            "h",
        ],
        strict=True,
    )
)
_JOIN = "'‘’ʻʼ`"
_LINE = 65536


def _words(text, uzbek):
    parts = []
    for c in unicodedata.normalize("NFKC", text).casefold():
        if c in _JOIN:
            continue
        if uzbek and c in _UZ:
            parts.append(_UZ[c].strip("'-"))
        elif c.isalnum():
            parts.append(c)
        elif unicodedata.category(c).startswith("M"):
            if not ("\u064b" <= c <= "\u065f"):
                parts.append(c)
        else:
            parts.append(" ")
    return tuple("".join(parts).split())


@dataclass(frozen=True, slots=True)
class Cue:
    source: str
    text: str
    origin: str
    second: int | None = None
    page: int | None = None

    def __post_init__(self):
        if not isinstance(self.source, str) or not re.fullmatch(
            "[A-Za-z0-9][A-Za-z0-9_-]{0,95}", self.source
        ):
            raise ValueError("invalid source ID")
        if (
            not isinstance(self.text, str)
            or not self.text.strip()
            or len(self.text) > 16384
        ):
            raise ValueError("invalid text")
        self.text.encode("utf-8")
        if any(
            unicodedata.category(c) == "Cc" and c not in "\n\r\t" for c in self.text
        ):
            raise ValueError("invalid control character")
        if (self.page is None) == (self.second is None):
            raise ValueError("expected one locator")
        if self.page is None:
            valid = (
                type(self.second) is int
                and 0 <= self.second <= 2147483647
                and self.origin in ("question", "asr", "transcript")
            )
        else:
            valid = (
                type(self.page) is int
                and 1 <= self.page <= 2147483647
                and self.origin in ("ocr", "extract")
            )
        if not valid:
            raise ValueError("invalid locator or origin")


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate fields")
    return data


def read_cues(stream):
    """Read a binary JSON Lines stream, reporting only the failing line."""
    number = 0
    while line := stream.readline(_LINE + 1):
        number += 1
        try:
            if len(line) > _LINE:
                raise ValueError
            yield Cue(**json.loads(line.decode("utf-8"), object_pairs_hook=_unique))
        except (ValueError, TypeError, RecursionError):
            raise ValueError(f"invalid cue on line {number}") from None


class Index:
    """In-memory postings. Ties preserve input order."""

    def __init__(self, cues, *, uzbek=False):
        self._uzbek = uzbek
        self._rows = []
        self._postings = defaultdict(set)
        for cue in cues:
            if not isinstance(cue, Cue):
                raise TypeError("expected Cue")
            words = _words(cue.text, uzbek)
            for word in set(words):
                self._postings[word].add(len(self._rows))
            self._rows.append((cue, words))

    def search(self, query, *, limit=10, phrase=False):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit must be 1..100")
        if not isinstance(query, str) or len(query) > 1024:
            raise ValueError("invalid query length")
        terms = _words(query, self._uzbek)
        if not 1 <= len(terms) <= 64:
            raise ValueError("expected 1..64 terms")
        required = Counter(terms)
        groups = sorted((self._postings.get(t, set()) for t in required), key=len)
        candidates = groups[0].intersection(*groups[1:])
        matches = []
        for i in candidates:
            _cue, words = self._rows[i]
            if not Counter(words) >= required:
                continue
            adjacent = any(
                words[j : j + len(terms)] == terms
                for j in range(len(words) - len(terms) + 1)
            )
            if phrase and not adjacent:
                continue
            matches.append((words != terms, not adjacent, len(words), i))
        return [self._rows[m[-1]][0] for m in sorted(matches)[:limit]]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("file", help="UTF-8 JSONL path")
    parser.add_argument("query")
    parser.add_argument(
        "--uzbek", action="store_true", help="fold Cyrillic to Latin for discovery"
    )
    parser.add_argument(
        "--phrase", action="store_true", help="require consecutive terms"
    )
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args(argv)
    try:
        with open(args.file, "rb") as stream:
            hits = Index(read_cues(stream), uzbek=args.uzbek).search(
                args.query, phrase=args.phrase, limit=args.limit
            )
    except OSError:
        parser.error("cannot read input file")
    except ValueError as error:
        parser.error(str(error))
    for hit in hits:
        print(json.dumps({k: v for k, v in asdict(hit).items() if v is not None}))
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main())
