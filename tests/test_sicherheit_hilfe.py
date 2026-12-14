"""Tests für Sicherheitscenter und Hilfe (Prüfungen mit simulierten Befehlsausgaben)."""

import importlib.machinery
import importlib.util
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["FENSTRA_SPRACHE"] = "de"
ROOT = Path(__file__).resolve().parent.parent
SYS = ROOT / "system_files"
sys.path.insert(0, str(SYS / "usr/share/fenstra/python"))

try:
    from PyQt6.QtWidgets import QApplication
    QT = True
except ImportError:
    QT = False

APP = None


def qt_app():
    """QApplication anlegen und festhalten (sonst räumt Python sie sofort weg)."""
    global APP
    APP = QApplication.instance() or QApplication([])
    return APP


def lade(datei):
    name = datei.replace("-", "_")
    loader = importlib.machinery.SourceFileLoader(name, str(SYS / "usr/bin" / datei))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


def fake(antworten):
    return lambda befehl, timeout=15: antworten.get(befehl[0], (127, ""))


class TestSicherheit(unittest.TestCase):
    def setUp(self):
        self.m = lade("fenstra-sicherheit")

    def test_firewall(self):
        self.assertEqual(self.m.pruefe_firewall(fake({"systemctl": (0, "active")}))[1], "gut")
        r = self.m.pruefe_firewall(fake({"systemctl": (3, "inactive")}))
        self.assertEqual(r[1], "problem")
        self.assertIn("firewalld", r[4])

    def test_updates(self):
        bereit = json.dumps({"deployments": [{"booted": False}, {"booted": True}]})
        self.assertEqual(self.m.pruefe_updates(fake({"rpm-ostree": (0, bereit)}))[1], "warnung")
        aktuell = json.dumps({"deployments": [{"booted": True}, {"booted": False}]})
        self.assertEqual(self.m.pruefe_updates(fake({"rpm-ostree": (0, aktuell)}))[1], "gut")
        self.assertEqual(self.m.pruefe_updates(fake({}))[1], "unbekannt")

    def test_secure_boot(self):
        self.assertEqual(self.m.pruefe_secure_boot(fake({"mokutil": (0, "SecureBoot enabled")}))[1], "gut")
        self.assertEqual(self.m.pruefe_secure_boot(fake({"mokutil": (0, "SecureBoot disabled")}))[1], "warnung")

    def test_sicherung(self):
        jetzt = datetime(2026, 12, 14, tzinfo=timezone.utc)
        self.assertEqual(self.m.pruefe_sicherung(fake({"flatpak": (0, "''")}), jetzt)[1], "warnung")
        frisch = self.m.pruefe_sicherung(fake({"flatpak": (0, "'2026-12-12T10:00:00Z'")}), jetzt)
        self.assertEqual(frisch[1], "gut")
        alt = self.m.pruefe_sicherung(fake({"flatpak": (0, "'2026-10-01T10:00:00Z'")}), jetzt)
        self.assertEqual(alt[1], "warnung")
        self.assertIn("73 Tage", alt[2])
        self.assertEqual(self.m.pruefe_sicherung(fake({}), jetzt)[1], "unbekannt")

    def test_verschluesselung_und_gesamt(self):
        self.assertEqual(self.m.pruefe_verschluesselung(fake({"lsblk": (0, "disk\npart\ncrypt\n")}))[1], "gut")
        self.assertEqual(self.m.gesamt([("a", "gut"), ("b", "warnung")]), "warnung")
        self.assertEqual(self.m.gesamt([("a", "problem"), ("b", "warnung")]), "problem")

    @unittest.skipUnless(QT, "PyQt6 fehlt")
    def test_fenster(self):
        qt_app()
        klasse = self.m.fenster([lambda: ("Firewall", "gut", "an", "", []),
                                 lambda: ("Updates", "warnung", "bereit", "Neu starten", ["true"])])
        f = klasse()
        self.assertEqual(f.titel.text(), "Einige Punkte verdienen Ihre Aufmerksamkeit.")


class TestHilfe(unittest.TestCase):
    def setUp(self):
        self.m = lade("fenstra-hilfe")

    def test_themen_und_suche(self):
        de = self.m.themen("de")
        self.assertGreaterEqual(len(de), 14)
        self.assertEqual(de[0][1], "Startmenü und Taskleiste")
        treffer = [x[1] for x in self.m.suchen(de, "drucker treiber")]
        self.assertIn("Drucker und Scanner", treffer)
        self.assertEqual(self.m.suchen(de, "gibtsnichtxyz"), [])

    def test_englisch(self):
        en = self.m.themen("en")
        self.assertTrue(all(not x[1].startswith("Startmenü") for x in en))

    @unittest.skipUnless(QT, "PyQt6 fehlt")
    def test_fenster(self):
        qt_app()
        f = self.m.fenster()()
        self.assertGreaterEqual(f.liste.count(), 14)
        f.suche.setText("onedrive")
        self.assertEqual(f.liste.count(), 2)   # OneDrive-Thema und Dateien (erwähnt OneDrive)


if __name__ == "__main__":
    unittest.main()
