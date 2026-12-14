"""Tests: Leistungsoptionen (Einstufung, Anwenden nur bei Änderung) und Hintergrundprogramme bei Bedarf."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "system_files/usr/share/fenstra/python"))

import fenstra_leistung as L  # noqa: E402

BEI_BEDARF = ROOT / "system_files/usr/libexec/fenstra/bei-bedarf.py"


class Umgebung(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)
        (self.t / "dri").mkdir()
        self.alt = dict(os.environ)
        os.environ.update(XDG_CONFIG_HOME=str(self.t / "cfg"), FENSTRA_MEMINFO=str(self.t / "meminfo"),
                          FENSTRA_CPUS="8", FENSTRA_DRI=str(self.t / "dri"))
        self.ram(16)
        (self.t / "dri/renderD128").touch()
        self.aufrufe = []

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.alt)
        self.tmp.cleanup()

    def ram(self, gb):
        (self.t / "meminfo").write_text(f"MemTotal:       {gb * 1024 * 1024} kB\nMemFree: 1 kB\n")

    def merken(self, befehl, check=False):
        self.aufrufe.append(befehl)


class TestLeistung(Umgebung):
    def test_einstufung(self):
        self.assertEqual(L.stufe("auto"), "schoen")
        self.ram(4)
        self.assertEqual(L.stufe("auto"), "schnell")
        self.ram(16)
        os.environ["FENSTRA_CPUS"] = "2"
        self.assertEqual(L.stufe("auto"), "schnell")
        os.environ["FENSTRA_CPUS"] = "8"
        (self.t / "dri/renderD128").unlink()               # keine Grafikbeschleunigung
        self.assertEqual(L.stufe("auto"), "schnell")
        self.assertEqual(L.stufe("schoen"), "schoen")       # Benutzerwahl schlägt Hardware

    def test_erste_anmeldung_starker_rechner_aendert_nichts(self):
        self.assertIsNone(L.bei_anmeldung(self.merken))
        self.assertEqual(self.aufrufe, [])
        self.assertEqual(L.angewendet(), "schoen")

    def test_schwacher_rechner_und_aufruesten(self):
        self.ram(4)
        self.assertEqual(L.bei_anmeldung(self.merken), "schnell")
        geschrieben = [a for a in self.aufrufe if a[0] == "kwriteconfig6"]
        self.assertIn(["kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", "blurEnabled", "false"],
                      geschrieben)
        self.assertIn(["balooctl6", "disable"], self.aufrufe)
        self.aufrufe.clear()
        self.assertIsNone(L.bei_anmeldung(self.merken))       # nächste Anmeldung: nichts zu tun
        self.assertEqual(self.aufrufe, [])
        self.ram(16)                                          # RAM aufgerüstet
        self.assertEqual(L.bei_anmeldung(self.merken), "schoen")
        self.assertTrue(all(a[-1] == "--delete" for a in self.aufrufe if a[0] == "kwriteconfig6"))

    def test_setzen(self):
        self.assertEqual(L.setzen("schnell", self.merken), "schnell")
        self.assertEqual(L.modus(), "schnell")
        with self.assertRaises(ValueError):
            L.setzen("turbo", self.merken)


class TestBeiBedarf(Umgebung):
    def setUp(self):
        super().setUp()
        self.ordner = self.t / "bedarf"
        self.ordner.mkdir()
        for name, exe in {"org.kde.kdeconnect.daemon.desktop": "/usr/libexec/kdeconnectd",
                          "org.kde.discover.notifier.desktop": "/usr/libexec/DiscoverNotifier",
                          "steam.desktop": "steam -silent %U",
                          "anderes.desktop": "anderes --x"}.items():
            (self.ordner / name).write_text(f"[Desktop Entry]\nType=Application\nName=X\nExec={exe}\n")
        os.environ.update(FENSTRA_BEI_BEDARF=str(self.ordner), FENSTRA_AUSWAHL=str(self.t / "auswahl"))

    def plan(self):
        r = subprocess.run([sys.executable, str(BEI_BEDARF), "--plan"], capture_output=True, text=True,
                           env=os.environ.copy())
        self.assertEqual(r.returncode, 0, r.stderr)
        return [z.split()[0] for z in r.stdout.splitlines()]

    def test_standard(self):
        self.assertEqual(self.plan(), ["anderes.desktop"])

    def test_gekoppelt_und_gaming(self):
        kc = self.t / "cfg/kdeconnect"
        kc.mkdir(parents=True)
        (kc / "trusted_devices").write_text("[a1b2c3]\nname=Handy\n")
        (self.t / "auswahl").write_text("gaming\nkreativ\n")
        self.assertEqual(self.plan(), ["anderes.desktop", "org.kde.kdeconnect.daemon.desktop", "steam.desktop"])

    def test_benutzer_hat_abgeschaltet(self):
        a = self.t / "cfg/autostart"
        a.mkdir(parents=True)
        (a / "anderes.desktop").write_text("[Desktop Entry]\nHidden=true\n")
        self.assertEqual(self.plan(), [])

    def test_feldcodes(self):
        sys.path.insert(0, str(BEI_BEDARF.parent))
        import importlib.util
        spec = importlib.util.spec_from_file_location("bei_bedarf", BEI_BEDARF)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertEqual(m.exec_zeile("steam -silent %U"), ["steam", "-silent"])


if __name__ == "__main__":
    unittest.main()
