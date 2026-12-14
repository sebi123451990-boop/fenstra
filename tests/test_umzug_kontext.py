"""Tests für den Umzugsassistenten und die Rechtsklick-Aktionen."""

import importlib.machinery
import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "system_files/usr/bin"


def lade(datei: str):
    name = datei.replace("-", "_")
    loader = importlib.machinery.SourceFileLoader(name, str(BIN / datei))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()


class TestUmzug(Basis):
    def setUp(self):
        super().setUp()
        self.mod = lade("fenstra-umzug")
        c = self.t / "C"
        self.max = c / "Users/Max"
        for ordner in ("Documents/Rechnungen", "Pictures", "Desktop"):
            (self.max / ordner).mkdir(parents=True)
        (self.max / "Documents/Rechnungen/2026.pdf").write_bytes(b"x" * 1500)
        (self.max / "Documents/desktop.ini").write_text("x")
        (self.max / "Documents/Eigene Musik").symlink_to(self.max / "Pictures")   # Junction
        (self.max / "Pictures/urlaub.jpg").write_bytes(b"y" * 500)
        (self.max / "NTUSER.DAT").write_text("")
        for name in ("Public", "Default", "All Users"):
            (c / "Users" / name / "Documents").mkdir(parents=True)
        # Chrome-Lesezeichen
        chrome = self.max / self.mod.BROWSER["Chrome"]
        chrome.parent.mkdir(parents=True)
        chrome.write_text(json.dumps({"roots": {
            "bookmark_bar": {"type": "folder", "name": "Lesezeichenleiste", "children": [
                {"type": "url", "name": "Heise & Co", "url": "https://www.heise.de/"},
                {"type": "folder", "name": "Arbeit", "children": [
                    {"type": "url", "name": "Siemens", "url": "https://www.siemens.com/"}]}]},
            "other": {"type": "folder", "name": "Weitere", "children": []}}}))
        # Firefox-Lesezeichen (places.sqlite)
        profil = self.max / self.mod.FIREFOX_PROFILE / "abc.default-release"
        profil.mkdir(parents=True)
        db = sqlite3.connect(profil / "places.sqlite")
        db.executescript("""
            CREATE TABLE moz_places (id INTEGER PRIMARY KEY, url TEXT);
            CREATE TABLE moz_bookmarks (id INTEGER PRIMARY KEY, type INT, fk INT, parent INT,
                                        position INT, title TEXT, guid TEXT);
            INSERT INTO moz_places VALUES (1, 'https://www.wikipedia.org/');
            INSERT INTO moz_bookmarks VALUES (1, 2, NULL, 0, 0, '', 'root________');
            INSERT INTO moz_bookmarks VALUES (2, 2, NULL, 1, 0, 'toolbar', 'toolbar_____');
            INSERT INTO moz_bookmarks VALUES (3, 1, 1, 2, 0, 'Wikipedia', 'abc');
        """)
        db.commit()
        db.close()
        self.c = c

    def test_benutzer_finden(self):
        self.assertEqual([p.name for p in self.mod.benutzer_ordner(self.c)], ["Max"])
        self.assertEqual(self.mod.benutzer_ordner(self.c / "Users"), self.mod.benutzer_ordner(self.c))
        self.assertEqual(self.mod.benutzer_ordner(self.max), [self.max])

    def test_kopieren_ohne_junctions_und_desktop_ini(self):
        ziel = self.t / "ziel"
        anzahl, fehler = self.mod.kopieren(self.max / "Documents", ziel)
        self.assertEqual(anzahl, 1)
        self.assertEqual(fehler, [])
        self.assertTrue((ziel / "Rechnungen/2026.pdf").is_file())
        self.assertFalse((ziel / "Eigene Musik").exists())
        self.assertFalse((ziel / "desktop.ini").exists())

    def test_groesse(self):
        self.assertEqual(self.mod.groesse(self.max / "Documents"), 1501)
        self.assertEqual(self.mod.lesbar(1536), "1,5 KB")

    def test_lesezeichen(self):
        sammlung = self.mod.lesezeichen_finden(self.max)
        self.assertEqual(set(sammlung), {"Chrome", "Firefox"})
        html = self.mod.html_export(sammlung)
        self.assertIn('<A HREF="https://www.heise.de/">Heise &amp; Co</A>', html)
        self.assertIn("<H3>Arbeit</H3>", html)
        self.assertIn('<A HREF="https://www.wikipedia.org/">Wikipedia</A>', html)
        self.assertIn("<H3>Lesezeichen-Symbolleiste</H3>", html)
        self.assertTrue(html.startswith("<!DOCTYPE NETSCAPE-Bookmark-file-1>"))


class TestKontext(Basis):
    def setUp(self):
        super().setUp()
        os.environ["FENSTRA_TEST"] = "1"
        self.mod = lade("fenstra-kontext")
        self.ordner = self.t / "Projekt"
        (self.ordner / "unter").mkdir(parents=True)
        (self.ordner / "a.txt").write_text("a")
        (self.ordner / "unter/b.txt").write_text("b")

    def tearDown(self):
        os.environ.pop("FENSTRA_TEST", None)
        super().tearDown()

    def test_zip_ordner_und_nummerierung(self):
        self.assertEqual(self.mod.main(["zip", str(self.ordner)]), 0)
        z = self.t / "Projekt.zip"
        with zipfile.ZipFile(z) as f:
            self.assertEqual(sorted(f.namelist()), ["Projekt/a.txt", "Projekt/unter/b.txt"])
        self.mod.main(["zip", str(self.ordner)])
        self.assertTrue((self.t / "Projekt (2).zip").exists())

    def test_zip_einzeldatei(self):
        self.mod.main(["zip", str(self.ordner / "a.txt")])
        self.assertTrue((self.ordner / "a.zip").exists())

    def test_verknuepfung(self):
        self.mod.main(["verknuepfung", str(self.ordner / "a.txt")])
        link = self.ordner / "a.txt - Verknüpfung"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (self.ordner / "a.txt").resolve())


if __name__ == "__main__":
    unittest.main()
