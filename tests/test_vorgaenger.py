"""Tests für „Vorgängerversionen wiederherstellen“ (simulierte snapper-Schnappschüsse)."""

import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestVorgaenger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.home_root = t / "var-home"
        self.snaps = self.home_root / ".snapshots"
        self.datei = self.home_root / "max/Dokumente/brief.txt"
        self.datei.parent.mkdir(parents=True)
        self.datei.write_text("Version 4 (aktuell)")
        # Schnappschüsse: 1 und 2 identisch, 3 anders, 4 = wie aktuell
        inhalte = {1: "Version 1", 2: "Version 1", 3: "Version 3", 4: "Version 4 (aktuell)"}
        for n, inhalt in inhalte.items():
            ziel = self.snaps / str(n) / "snapshot/max/Dokumente/brief.txt"
            ziel.parent.mkdir(parents=True)
            ziel.write_text(inhalt)
            mtime = {1: 1_700_000_000, 2: 1_700_000_000, 3: 1_700_090_000}.get(n, self.datei.stat().st_mtime)
            os.utime(ziel, (mtime, mtime))
            (self.snaps / str(n) / "info.xml").write_text(
                f"<?xml version=\"1.0\"?>\n<snapshot><type>single</type><num>{n}</num>"
                f"<date>2026-12-1{n} 0{n}:00:00</date></snapshot>\n")
        (self.snaps / "5/snapshot/max").mkdir(parents=True)     # Datei gab es damals noch nicht
        (self.snaps / "5/info.xml").write_text("<snapshot><date>2026-12-01 00:00:00</date></snapshot>")
        os.environ["FENSTRA_HOME_ROOT"] = str(self.home_root)
        os.environ["FENSTRA_SNAP_ROOT"] = str(self.snaps)
        loader = importlib.machinery.SourceFileLoader("vorgaenger", str(ROOT / "system_files/usr/bin/fenstra-vorgaenger"))
        spec = importlib.util.spec_from_loader("vorgaenger", loader)
        self.mod = importlib.util.module_from_spec(spec)
        sys.modules["vorgaenger"] = self.mod
        loader.exec_module(self.mod)

    def tearDown(self):
        os.environ.pop("FENSTRA_HOME_ROOT", None)
        os.environ.pop("FENSTRA_SNAP_ROOT", None)
        self.tmp.cleanup()

    def test_nur_unterschiedliche_staende(self):
        v = self.mod.versionen(self.datei)
        # 4 entspricht der aktuellen Datei; 2 und 1 sind gleich → nur einer davon
        self.assertEqual([x["nummer"] for x in v], [3, 2])
        self.assertEqual(v[0]["pfad"].read_text(), "Version 3")

    def test_als_kopie(self):
        v = self.mod.versionen(self.datei)[0]
        ziel = self.mod.wiederherstellen(v, self.datei, ersetzen=False)
        self.assertTrue(ziel.name.startswith("brief (Version vom "))
        self.assertEqual(ziel.read_text(), "Version 3")
        self.assertEqual(self.datei.read_text(), "Version 4 (aktuell)")

    def test_ersetzen_sichert_aktuelle_version(self):
        self.mod.shutil.which = lambda _: None          # kein Papierkorb-Werkzeug → Umbenennen
        v = self.mod.versionen(self.datei)[0]
        self.mod.wiederherstellen(v, self.datei, ersetzen=True)
        self.assertEqual(self.datei.read_text(), "Version 3")
        self.assertEqual((self.datei.parent / "brief.txt.alt").read_text(), "Version 4 (aktuell)")

    def test_fremder_pfad(self):
        self.assertEqual(self.mod.versionen(Path("/etc/hosts")), [])


if __name__ == "__main__":
    unittest.main()
