"""Englische Sprachfassung: jeder übersetzbare Text hat eine Übersetzung, Platzhalter stimmen überein."""

import ast
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "system_files"
KATALOG = json.loads((ROOT / "usr/share/fenstra/i18n/en.json").read_text(encoding="utf-8"))
TABELLEN = {"KATEGORIEN", "SEITEN", "STATUS_TEXT", "LAUFZEIT_TEXT"}


def python_dateien():
    for f in sorted((ROOT / "usr").rglob("*")):
        if f.is_file() and (f.suffix == ".py" or f.read_bytes()[:22] == b"#!/usr/bin/env python3"):
            yield f


def texte():
    for f in python_dateien():
        baum = ast.parse(f.read_text(encoding="utf-8"))
        for n in ast.walk(baum):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "t"
                    and n.args and isinstance(n.args[0], ast.Constant)):
                yield f.name, n.args[0].value
            if isinstance(n, ast.Assign) and any(isinstance(z, ast.Name) and z.id in TABELLEN for z in n.targets):
                for c in ast.walk(n.value):
                    if isinstance(c, ast.Tuple) and c.elts and isinstance(c.elts[0], ast.Constant) \
                            and isinstance(c.elts[0].value, str):
                        yield f.name, c.elts[0].value


class TestEnglisch(unittest.TestCase):
    def test_alles_uebersetzt(self):
        fehlend = sorted({f"{d}: {s[:60]}" for d, s in texte() if s not in KATALOG})
        self.assertEqual(fehlend, [])

    def test_platzhalter(self):
        for de, en in KATALOG.items():
            self.assertEqual(sorted(re.findall(r"\{\w+\}", de)), sorted(re.findall(r"\{\w+\}", en)), de)

    def test_desktop_dateien_englisch(self):
        fehlt = []
        for f in sorted((ROOT / "usr/share/applications").glob("fenstra-*.desktop")):
            inhalt = f.read_text(encoding="utf-8")
            if "NoDisplay=true" not in inhalt and "Name[en]=" not in inhalt:
                fehlt.append(f.name)
        self.assertEqual(fehlt, [])


if __name__ == "__main__":
    unittest.main()
