"""Tests für Netzlaufwerke, „Dieser PC“ und die Orte-Leiste."""

import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYS = ROOT / "system_files"
NETZ = SYS / "usr/libexec/fenstra/netzlaufwerk"


def lade(pfad: Path, name: str):
    loader = importlib.machinery.SourceFileLoader(name, str(pfad))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)
        self.fstab = self.t / "fstab"
        self.fstab.write_text("UUID=abc / btrfs defaults 0 0\n")
        self.cred = self.t / "cred"
        self.netz = self.t / "netz"
        self.env = {**os.environ, "FENSTRA_TEST": "1", "FENSTRA_FSTAB": str(self.fstab),
                    "FENSTRA_NETZ_CRED": str(self.cred), "FENSTRA_NETZ_ROOT": str(self.netz)}

    def tearDown(self):
        self.tmp.cleanup()

    def netzlaufwerk(self, *args, eingabe=""):
        return subprocess.run(["bash", str(NETZ), *args], env=self.env, input=eingabe,
                              capture_output=True, text=True)


class TestNetzlaufwerk(Basis):
    def test_verbinden_mit_anmeldung(self):
        r = self.netzlaufwerk("hinzufuegen", "Z", "nas.local", "Eigene Fotos", "max", "FIRMA",
                              eingabe="geheim!$\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        fstab = self.fstab.read_text()
        self.assertIn("# fenstra-netzlaufwerk Z\n", fstab)
        self.assertIn("//nas.local/Eigene\\040Fotos " + str(self.netz / "Z") + " cifs credentials=", fstab)
        self.assertIn("x-systemd.automount", fstab)
        self.assertNotIn("geheim", fstab, "Kennwort darf nie in der fstab stehen")
        cred = (self.cred / "Z.cred")
        self.assertEqual(cred.read_text(), "username=max\npassword=geheim!$\ndomain=FIRMA\n")
        self.assertEqual(oct(cred.stat().st_mode & 0o777), "0o600")
        self.assertEqual((self.cred / "Z.info").read_text().strip(), "\\\\nas.local\\Eigene Fotos")

    def test_gast_und_liste_und_trennen(self):
        self.netzlaufwerk("hinzufuegen", "Y", "192.168.1.10", "Daten")
        self.netzlaufwerk("hinzufuegen", "Z", "nas", "Musik/Alben")
        liste = self.netzlaufwerk("liste").stdout
        self.assertIn("Y\t\\\\192.168.1.10\\Daten", liste)
        self.assertIn("Z\t\\\\nas\\Musik\\Alben", liste)
        self.assertIn("guest,", self.fstab.read_text())
        r = self.netzlaufwerk("entfernen", "Y")
        self.assertEqual(r.returncode, 0, r.stderr)
        fstab = self.fstab.read_text()
        self.assertNotIn("192.168.1.10", fstab)
        self.assertIn("//nas/Musik/Alben", fstab)
        self.assertTrue(fstab.startswith("UUID=abc / btrfs"))

    def test_ungueltige_eingaben(self):
        for args in [("hinzufuegen", "C", "nas", "x"),                 # C: ist Windows vorbehalten
                     ("hinzufuegen", "Z", "nas;rm -rf /", "x"),
                     ("hinzufuegen", "Z", "nas", "a\nb"),
                     ("hinzufuegen", "Z", "nas", "../etc"),
                     ("hinzufuegen", "Z", "nas", "x", "bö$e\nuser")]:
            with self.subTest(args=args):
                r = self.netzlaufwerk(*args)
                self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.fstab.read_text(), "UUID=abc / btrfs defaults 0 0\n")

    def test_doppelt(self):
        self.netzlaufwerk("hinzufuegen", "Z", "nas", "a")
        r = self.netzlaufwerk("hinzufuegen", "Z", "nas", "b")
        self.assertNotEqual(r.returncode, 0)


class TestDieserPC(Basis):
    def test_eintraege(self):
        win = self.t / "c"; (win / "Windows/System32").mkdir(parents=True)
        media = self.t / "media"; (media / "USB-STICK").mkdir(parents=True)
        self.netzlaufwerk("hinzufuegen", "Z", "nas", "Fotos")
        (self.netz / "Z").mkdir(parents=True, exist_ok=True)
        ziel = self.t / "Dieser PC"
        os.environ.update({"FENSTRA_DIESER_PC": str(ziel), "FENSTRA_WIN_MOUNT": str(win),
                           "FENSTRA_NETZ_ROOT": str(self.netz), "FENSTRA_NETZ_CRED": str(self.cred),
                           "FENSTRA_MEDIA": str(media)})
        try:
            mod = lade(SYS / "usr/bin/fenstra-dieser-pc", "dieser_pc")
            mod.aktualisieren()
            namen = sorted(p.name for p in ziel.iterdir() if p.is_symlink())
            self.assertEqual(namen, sorted(["Eigene Dateien", "Windows (C:)", "Fotos (nas) (Z:)",
                                            "USB-STICK (Wechseldatenträger)"]))
            self.assertEqual(os.readlink(ziel / "Windows (C:)"), str(win))
            # USB-Stick abziehen → Eintrag verschwindet beim nächsten Aktualisieren
            (media / "USB-STICK").rmdir()
            mod.aktualisieren()
            self.assertFalse((ziel / "USB-STICK (Wechseldatenträger)").exists())
        finally:
            for k in ("FENSTRA_DIESER_PC", "FENSTRA_WIN_MOUNT", "FENSTRA_NETZ_ROOT",
                      "FENSTRA_NETZ_CRED", "FENSTRA_MEDIA"):
                os.environ.pop(k, None)


class TestOrte(Basis):
    def lauf(self, places):
        env = {**self.env, "FENSTRA_PLACES": str(places), "FENSTRA_DIESER_PC": str(self.t / "Dieser PC"),
               "XDG_DATA_HOME": str(self.t)}
        return subprocess.run([sys.executable, str(SYS / "usr/libexec/fenstra/orte.py")], env=env,
                              capture_output=True, text=True)

    def test_neu_angelegt(self):
        places = self.t / "user-places.xbel"
        r = self.lauf(places)
        self.assertEqual(r.returncode, 0, r.stderr)
        titel = [b.findtext("title") for b in ET.parse(places).getroot().iter("bookmark")]
        self.assertEqual(titel[0], "Dieser PC")
        self.assertIn("Papierkorb", titel)

    def test_bestehende_datei_ergaenzt_und_idempotent(self):
        places = self.t / "user-places.xbel"
        places.write_text('<?xml version="1.0"?>\n<!DOCTYPE xbel>\n<xbel><bookmark href="file:///x">'
                          '<title>Mein Ordner</title></bookmark></xbel>\n')
        self.lauf(places)
        self.lauf(places)
        titel = [b.findtext("title") for b in ET.parse(places).getroot().iter("bookmark")]
        self.assertEqual(titel, ["Dieser PC", "Mein Ordner"])


if __name__ == "__main__":
    unittest.main()
