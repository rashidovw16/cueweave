# Cueweave

Find a phrase across time-stamped audio notes and paginated documents. Search an Uzbek Latin query against Cyrillic captions, keep the original spelling, and send the listener to the right second or page. Designed for offline readers, podcast archives and study tools.

## Try it

Use Python 3.11 or later in the project directory. The search engine needs only the Python standard library.

```sh
python cueweave.py examples/demo.jsonl "ko'chat ekish" --uzbek --phrase
```

This finds **Боғда кўчат экиш** at second 42 in `garden` and **Bahorda ko‘chat ekish va sug‘orish** on page 7 of `guide`. The first match comes from machine speech recognition. The second comes from document text. All demo content is synthetic.

To install the command and library in an active virtual environment, run the following. Building from source may download the pinned Flit backend.

```sh
python -m pip install .
cueweave examples/demo.jsonl "кўчат" --uzbek --limit 3
```

Each output line is a JSON object with the original text (Unicode escaped), origin and locator. Exit codes are 0 for hits, 1 for no hits and 2 for usage or data errors. Diagnostics go to stderr.

## Index once, search repeatedly

```python
from cueweave import Index, read_cues

with open("examples/demo.jsonl", "rb") as stream:
    index = Index(read_cues(stream), uzbek=True)

for hit in index.search("kochat ekish", phrase=True):
    print(hit.source, hit.origin, hit.second, hit.page, hit.text)
```

You can also pass an iterable of `Cue` instances to `Index`. Each row stands alone. The caller maps opaque source IDs to authorized resources and handles playback or page navigation.

## Input contract

Use UTF-8 JSON Lines with one object per line. Every object needs a source ID (1–96 ASCII letters, digits, underscores or hyphens, starting with a letter or digit), nonblank text and one origin with its matching integer locator.

| Origin | Locator | Meaning |
| --- | --- | --- |
| question | second ≥ 0 | Question prompt only |
| asr | second ≥ 0 | Unreviewed machine transcript |
| transcript | second ≥ 0 | Supplied transcript |
| ocr | page ≥ 1 | Unreviewed optical recognition |
| extract | page ≥ 1 | Supplied document text |

Use physical page numbers. Maximum locator is 2147483647. Lines may contain up to 65536 bytes including the newline and text up to 16384 characters. Duplicate keys, extra fields and blank lines are errors. The index stores input and postings in memory. Split large collections into bounded batches or use a persistent engine.

## Matching rules

Unicode compatibility normalization, case folding, apostrophe removal and Arabic vowel mark removal apply only to search keys. Punctuation separates words. All query words must occur in one row, including repeated terms. Numbers match whole tokens. Exact token sequences rank first, then contiguous phrases, then other matches. Shorter rows win ties, then input order. Use `--phrase` to exclude scattered terms. Queries allow 1–64 tokens within 1024 characters and limits of 1–100.

Opt in to `--uzbek` for approximate Cyrillic folding. It can merge distinct words such as **ot** and **o‘t**, also affects Russian Cyrillic and misses context-dependent spellings. Leave it off for script-sensitive collections. Search is lexical. It does not translate, transcribe, parse PDFs, verify attribution or generate answers.

See [contributing](CONTRIBUTING.md) for checks and [security](SECURITY.md) for safe integration. Released under the [MIT license](LICENSE).
