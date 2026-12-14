"""Tests für das Startmenü-Hilfsprogramm (fenstra-starte) und das Umschalten der Darstellung."""

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "system_files/usr/bin"


def lade(datei):
    name = datei.replace("-", "_")
    loader = importlib.machinery.SourceFileLoader(name, str(BIN / datei))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


class TestStarte(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.sys_apps = t / "share/applications"
        self.user_apps = t / "home/applications"
        self.sys_apps.mkdir(parents=True)
        self.user_apps.mkdir(parents=True)
        (self.sys_apps / "org.kde.dolphin.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=Dolphin\nName[de]=Explorer\nIcon=system-file-manager\n"
            "Exec=dolphin %u\nKeywords[de]=Arbeitsplatz;\n")
        (self.sys_apps / "versteckt.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=X\nExec=x\nNoDisplay=true\n")
        (self.sys_apps / "nur-gnome.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=G\nExec=g\nOnlyShowIn=GNOME;\n")
        (self.sys_apps / "fehlt.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=F\nExec=f\nTryExec=/gibt/es/nicht\n")
        (self.sys_apps / "steam.desktop").write_text("[Desktop Entry]\nType=Application\nName=Steam\nExec=steam\n")
        # Benutzer blendet Steam aus (wie das Paket-System) → Benutzereintrag gewinnt
        (self.user_apps / "steam.desktop").write_text("[Desktop Entry]\nType=Application\nName=Steam\nHidden=true\n")
        self.env_alt = {k: os.environ.get(k) for k in ("XDG_DATA_HOME", "XDG_DATA_DIRS", "LANG", "LANGUAGE")}
        os.environ.update({"XDG_DATA_HOME": str(t / "home"), "XDG_DATA_DIRS": str(t / "share"),
                           "LANG": "de_DE.UTF-8"})
        os.environ.pop("LANGUAGE", None)
        self.m = lade("fenstra-starte")

    def tearDown(self):
        for k, v in self.env_alt.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def test_liste(self):
        liste = self.m.liste()
        self.assertEqual([p["kennung"] for p in liste], ["org.kde.dolphin.desktop"])
        self.assertEqual(liste[0]["name"], "Explorer")
        self.assertIn("arbeitsplatz", liste[0]["suchwoerter"])

    def test_json_ausgabe(self):
        r = subprocess.run([sys.executable, str(BIN / "fenstra-starte"), "--liste"],
                           capture_output=True, text=True, env=os.environ.copy())
        self.assertEqual(json.loads(r.stdout)[0]["symbol"], "system-file-manager")

    def test_exec_zeile(self):
        self.assertEqual(self.m.exec_zeile('dolphin %u'), ["dolphin"])
        self.assertEqual(self.m.exec_zeile('sh -c "echo 100%%" %F'), ["sh", "-c", "echo 100%"])
        self.assertEqual(self.m.exec_zeile('"/opt/mein prog/app" --x %f'), ["/opt/mein prog/app", "--x"])


class TestDarstellung(unittest.TestCase):
    def setUp(self):
        self.m = lade("fenstra-darstellung")

    def test_tauschen_und_zurueck(self):
        text = ("[Containments][2][Applets][3]\nimmutability=1\nplugin=org.kde.plasma.kickoff\n\n"
                "[Containments][2][Applets][4]\nplugin=org.kde.plasma.icontasks\n")
        neu, n = self.m.startmenue_tauschen(text, "win7")
        self.assertEqual(n, 1)
        self.assertIn("plugin=org.fenstra.startmenue", neu)
        self.assertIn("plugin=org.kde.plasma.icontasks", neu)
        self.assertEqual(self.m.aktuelles_menue(neu), "win7")
        zurueck, n = self.m.startmenue_tauschen(neu, "kickoff")
        self.assertEqual((zurueck, n), (text, 1))

    def test_taskleiste_erkennen(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = Path(tmp) / "plasmarc"
            rc.write_text("[Theme]\nname=default\n")
            self.assertEqual(self.m.aktuelle_taskleiste(rc), "hell")
            rc.write_text("[Theme]\nname=breeze-dark\n")
            self.assertEqual(self.m.aktuelle_taskleiste(rc), "dunkel")


if __name__ == "__main__":
    unittest.main()
