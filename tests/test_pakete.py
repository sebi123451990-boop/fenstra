"""Tests für das Paket-Skript (pakete) mit einem simulierten flatpak-Befehl."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "system_files/usr/libexec/fenstra/pakete"
LISTS = ROOT / "system_files/usr/share/fenstra/pakete"

FAKE_FLATPAK = """#!/usr/bin/env bash
# Simuliertes flatpak: merkt sich installierte Apps in $FAKE_DB
echo "$*" >> "$FAKE_LOG"
touch "$FAKE_DB"
case "$1" in
  remote-add) ;;
  list) cat "$FAKE_DB" ;;
  install) app="${@: -1}"; grep -qx "$app" "$FAKE_DB" || echo "$app" >> "$FAKE_DB" ;;
  uninstall)
    [[ "$*" == *--unused* ]] && exit 0
    app="${@: -1}"; grep -vx "$app" "$FAKE_DB" > "$FAKE_DB.tmp" || true; mv "$FAKE_DB.tmp" "$FAKE_DB" ;;
esac
"""


def apps(name):
    return {l.strip() for l in (LISTS / f"{name}.list").read_text().splitlines()
            if l.strip() and not l.startswith("#")}


class TestPakete(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        (t / "bin").mkdir()
        fake = t / "bin/flatpak"
        fake.write_text(FAKE_FLATPAK)
        fake.chmod(0o755)
        self.db = t / "db"
        self.log = t / "log"
        self.state = t / "state"
        self.apps = t / "apps"
        self.apps.mkdir()
        for name in ("steam.desktop", "fenstra-nsis.desktop", "fenstra-innosetup.desktop"):
            (self.apps / name).write_text("[Desktop Entry]\nName=x\n")
        self.overrides = t / "local"
        self.override = self.overrides / "steam.desktop"
        self.env = {
            **os.environ,
            "PATH": f"{t / 'bin'}:{os.environ['PATH']}",
            "FAKE_DB": str(self.db), "FAKE_LOG": str(self.log),
            "FENSTRA_TEST": "1",
            "FENSTRA_PAKETE_DIR": str(LISTS),
            "FENSTRA_STATE_DIR": str(self.state),
            "FENSTRA_LOCK": str(t / "lock"),
            "FENSTRA_APPS_DIR": str(self.apps),
            "FENSTRA_OVERRIDE_DIR": str(self.overrides),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *args):
        return subprocess.run(["bash", str(SCRIPT), *args], env=self.env,
                              capture_output=True, text=True)

    def installed(self):
        return set(self.db.read_text().split()) if self.db.exists() else set()

    def test_first_boot_installs_only_basis_and_hides_steam(self):
        r = self.run_script("anwenden")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.installed(), apps("basis"))
        self.assertIn("Hidden=true", self.override.read_text())

    def test_choose_gaming_then_switch_to_engineering(self):
        self.run_script("anwenden")
        r = self.run_script("auswahl", "gaming")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.installed(), apps("basis") | apps("gaming"))
        self.assertFalse(self.override.exists(), "Steam muss mit Gaming-Paket sichtbar sein")

        r = self.run_script("auswahl", "engineering")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.installed(), apps("basis") | apps("engineering"))
        self.assertTrue(self.override.exists())

    def test_both_and_none(self):
        self.run_script("auswahl", "gaming", "engineering")
        self.assertEqual(self.installed(), apps("basis") | apps("gaming") | apps("engineering"))
        self.run_script("auswahl")
        self.assertEqual(self.installed(), apps("basis"))
        self.assertEqual((self.state / "auswahl").read_text().strip(), "")

    def test_user_installed_apps_are_never_removed(self):
        self.db.write_text("org.example.EigeneApp\n")
        self.run_script("auswahl", "gaming")
        self.run_script("auswahl")
        self.assertIn("org.example.EigeneApp", self.installed())

    def test_unknown_group_rejected(self):
        r = self.run_script("auswahl", "office")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.state / "auswahl").exists())

    def test_no_duplicate_apps_across_lists(self):
        names = ("basis", "gaming", "engineering", "entwickler", "kreativ")
        groups = {n: apps(n) for n in names}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertFalse(groups[a] & groups[b], f"{a} und {b} überschneiden sich")

    def test_developer_tools(self):
        self.run_script("anwenden")
        nsis = self.overrides / "fenstra-nsis.desktop"
        self.assertIn("Hidden=true", nsis.read_text(), "NSIS ohne Paket ausgeblendet")
        r = self.run_script("auswahl", "entwickler")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.installed(), apps("basis") | apps("entwickler"))
        self.assertIn("com.visualstudio.code", self.installed())
        self.assertFalse(nsis.exists(), "NSIS mit Paket sichtbar")
        self.assertTrue((self.overrides / "fenstra-innosetup.desktop").exists() is False)
        self.assertTrue(self.override.exists(), "Steam bleibt ohne Gaming ausgeblendet")

    def test_kreativ_fuer_bestehende_installation(self):
        # Alte Installation: GIMP war Grundausstattung, Auswahl „gaming“ getroffen
        self.state.mkdir(parents=True, exist_ok=True)
        (self.state / "auswahl").write_text("gaming\n")
        (self.state / "verwaltet.list").write_text("org.gimp.GIMP\norg.mozilla.firefox\n")
        r = self.run_script("anwenden")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.state / "auswahl").read_text().split(), ["gaming", "kreativ"])
        self.assertIn("org.gimp.GIMP", self.installed())
        # Abwählen bleibt möglich (Marke verhindert erneutes Hinzufügen)
        self.run_script("auswahl", "gaming")
        self.assertNotIn("org.gimp.GIMP", self.installed())

    def test_neue_installation_schlank(self):
        self.run_script("anwenden")
        self.assertNotIn("org.kde.kdenlive", self.installed())
        self.assertFalse((self.state / "auswahl").exists())

    def test_status(self):
        self.run_script("auswahl", "engineering")
        r = self.run_script("status")
        self.assertIn("Gewählt: engineering", r.stdout)
        self.assertIn("Gaming-Paket", r.stdout)


if __name__ == "__main__":
    unittest.main()
