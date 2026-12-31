import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from cueweave import Cue, Index, main, read_cues

demo = Path(__file__).resolve().parents[1] / "examples" / "demo.jsonl"


def audio(text):
    return Cue("a", text, "transcript", second=0)


class SearchTests(unittest.TestCase):
    def setUp(self):
        with demo.open("rb") as f:
            self.items = list(read_cues(f))
        self.index = Index(self.items, uzbek=True)

    def test_cross_script(self):
        for word in ("ko‘chat", "ko'chat", "кўчат", "KOʼCHAT", "kochat"):
            self.assertEqual(self.index.search(word + " ekish"), self.items[:2])
        self.assertEqual(self.items[0].text, "Боғда кўчат экиш")

    def test_default_script(self):
        self.assertEqual(Index(self.items).search("кўчат"), self.items[:1])

    def test_arabic(self):
        self.assertEqual(Index([audio("كِتَاب")]).search("كتاب"), [audio("كِتَاب")])

    def test_numbers(self):
        self.assertEqual(Index([audio("Урок 120")]).search("урок 12"), [])

    def test_ranking(self):
        cues = [
            audio(t) for t in ("one and two", "start one two", "one two", "two one")
        ]
        index = Index(cues)
        self.assertEqual(index.search("one two"), [cues[i] for i in (2, 1, 3, 0)])
        self.assertEqual(index.search("one two", phrase=True), [cues[2], cues[1]])
        self.assertEqual(index.search("one one"), [])
        self.assertEqual(index.search("one", limit=1), [cues[2]])

    def test_origin(self):
        self.assertEqual(self.index.search("qachon")[0].origin, "question")
        page = Cue("book", "note", "ocr", page=1)
        self.assertEqual(Index([page]).search("note"), [page])

    def test_limits(self):
        for query in ("", "!!", "a " * 65, "b" * 1025):
            with self.assertRaises(ValueError):
                self.index.search(query)
        for limit in (-1, 0, 101, True):
            with self.assertRaises(ValueError):
                self.index.search("a", limit=limit)

    def test_invalid_refs(self):
        for params in (
            {},
            {"page": 1},
            {"second": -1},
            {"second": True},
            {"second": 0, "page": 1},
        ):
            with self.assertRaises(ValueError):
                Cue("audio", "a", "asr", **params)
        for name in ("../a", "https://example.org", "x\n", ""):
            with self.assertRaises(ValueError):
                Cue(name, "a", "ocr", page=1)

    def test_bad_lines(self):
        for bad in (
            b"[]",
            b"\xff",
            b'{"source":"a","source":"b","text":"abc","second":0,"origin":"asr"}',
            b"x" * 65537,
            b"[" * 3000,
            b'{"secret":42}',
        ):
            with self.assertRaisesRegex(ValueError, "^invalid cue on line 2$"):
                list(
                    read_cues(
                        io.BytesIO(demo.read_bytes().splitlines(keepends=True)[0] + bad)
                    )
                )

    def test_cli(self):
        with redirect_stdout(io.StringIO()) as stream:
            self.assertEqual(main([str(demo), "bogda", "--uzbek"]), 0)
            self.assertEqual(main([str(demo), "absent"]), 1)
        self.assertEqual(json.loads(stream.getvalue())["second"], 42)
