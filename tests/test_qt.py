"""Tests für die Qt-Fenster (laufen ohne Bildschirm, QT_QPA_PLATFORM=offscreen)."""

import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
SYS = ROOT / "system_files"
sys.path.insert(0, str(SYS / "usr/share/fenstra/python"))

try:
    from PyQt6.QtWidgets import QApplication
    QT = True
except ImportError:   # z. B. im GitHub-Testlauf ohne PyQt6
    QT = False


def lade(datei: str):
    name = datei.replace("-", "_")
    loader = importlib.machinery.SourceFileLoader(name, str(SYS / "usr/bin" / datei))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


STATUS = {
    "deployments": [
        {"booted": False, "staged": True, "version": "44.20261215", "timestamp": 1765800000},
        {"booted": True, "version": "44.20261210", "timestamp": 1765360000},
        {"booted": False, "version": "44.20261201", "timestamp": 1764590000},
    ]
}


class TestUpdateLogik(unittest.TestCase):
    """Ohne Qt: Auswertung von rpm-ostree status."""

    def setUp(self):
        self.mod = lade("fenstra-update")

    def test_update_bereit(self):
        z = self.mod.zustand(json.dumps(STATUS))
        self.assertTrue(z["update_bereit"])
        self.assertEqual(z["version"], "44.20261210")
        self.assertEqual(z["update_version"], "44.20261215")
        self.assertEqual(z["vorherige_version"], "44.20261201")

    def test_aktuell(self):
        s = {"deployments": STATUS["deployments"][1:]}
        z = self.mod.zustand(json.dumps(s))
        self.assertFalse(z["update_bereit"])
        self.assertEqual(z["vorherige_version"], "44.20261201")

    def test_kaputte_ausgabe(self):
        z = self.mod.zustand("kein json")
        self.assertFalse(z["update_bereit"])
        self.assertEqual(z["version"], "?")


@unittest.skipUnless(QT, "PyQt6 nicht installiert")
class TestFenster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_systemsteuerung(self):
        mod = lade("fenstra-systemsteuerung")
        f = mod.Systemsteuerung()
        self.assertEqual(len(f.kategorien), 8)
        for titel, _icon, aufgaben in mod.KATEGORIEN:
            for text, aktion, _ in aufgaben:
                self.assertTrue(callable(aktion), text)
        f.filtern("drucker")
        sichtbar = [k.titel for k in f.kategorien if not k.isHidden()]
        self.assertEqual(sichtbar, ["Hardware und Sound"])
        self.assertTrue(f.leer.isHidden())
        f.filtern("gibtsnicht")
        self.assertFalse(f.leer.isHidden())
        f.filtern("")
        self.assertTrue(all(not k.isHidden() for k in f.kategorien))

    def test_windows_programme(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            prefixe = t / "prefixes"
            menu = prefixe / "notepad-plus-plus/drive_c/ProgramData/Microsoft/Windows/Start Menu/Programs/Notepad++"
            menu.mkdir(parents=True)
            (menu / "Notepad++.lnk").write_text("x")
            (menu / "Uninstall Notepad++.lnk").write_text("x")
            (prefixe / "notepad-plus-plus/fenstra.json").write_text(
                json.dumps({"recipe": "notepad-plus-plus", "runtime": "wine"}))
            (prefixe / "leer").mkdir()
            os.environ["FENSTRA_PREFIX_ROOT"] = str(prefixe)
            os.environ["FENSTRA_RECIPES_DIR"] = str(SYS / "usr/share/fenstra/recipes")
            try:
                mod = lade("fenstra-programme")
                f = mod.Programme(run_befehl=[sys.executable, str(SYS / "usr/bin/fenstra-run")])
                self.assertEqual(f.baum.topLevelItemCount(), 2)
                namen = [f.baum.topLevelItem(i).text(0) for i in range(2)]
                self.assertIn("Notepad++", namen)
                npp = f.baum.topLevelItem(namen.index("Notepad++"))
                self.assertEqual(npp.childCount(), 1, "Deinstallations-Verknüpfung wird ausgeblendet")
                self.assertEqual(npp.child(0).text(0), "Notepad++")
                self.assertEqual(npp.text(1), "läuft gut")
                self.assertTrue(f.leer.isHidden())
                f.baum.setCurrentItem(npp.child(0))
                self.assertTrue(f.knoepfe["starten"].isEnabled())
                f.baum.setCurrentItem(npp)
                self.assertFalse(f.knoepfe["starten"].isEnabled())
                self.assertTrue(f.knoepfe["entfernen"].isEnabled())
            finally:
                os.environ.pop("FENSTRA_PREFIX_ROOT", None)
                os.environ.pop("FENSTRA_RECIPES_DIR", None)

    def test_erste_schritte(self):
        mod = lade("fenstra-erste-schritte")
        f = mod.ErsteSchritte()
        self.assertEqual(f.stapel.count(), 6)
        self.assertFalse(f.zurueck.isEnabled())
        for _ in range(5):
            f.gehe(+1)
        self.assertEqual(f.weiter.text(), "Fertig")
        self.assertEqual(f.position.text(), "Schritt 6 von 6")


if __name__ == "__main__":
    unittest.main()
