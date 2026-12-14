"""Tests für fenstra-run (laufen ohne Wine, nur mit --dry-run und Planlogik)."""

import importlib.machinery
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "system_files/usr/bin/fenstra-run"
RECIPES = ROOT / "system_files/usr/share/fenstra/recipes"

loader = importlib.machinery.SourceFileLoader("fenstra_run", str(SCRIPT))
spec = importlib.util.spec_from_loader("fenstra_run", loader)
fr = importlib.util.module_from_spec(spec)
sys.modules["fenstra_run"] = fr
loader.exec_module(fr)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.prefixes = self.home / "prefixes"
        os.environ["FENSTRA_PREFIX_ROOT"] = str(self.prefixes)
        os.environ["FENSTRA_RECIPES_DIR"] = str(RECIPES)
        os.environ.pop("DISPLAY", None)
        os.environ.pop("WAYLAND_DISPLAY", None)
        self.recipes = fr.load_recipes()

    def tearDown(self):
        self.tmp.cleanup()

    def touch(self, name: str, parent: Path | None = None) -> Path:
        p = (parent or self.home / "Downloads") / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"MZ")
        return p


class TestRecipes(Base):
    def test_all_recipes_load(self):
        files = list(RECIPES.glob("*.toml"))
        self.assertEqual(len(self.recipes), len(files), "jede Rezeptdatei muss gültig sein")

    def test_matching(self):
        cases = {
            "npp.8.6.4.Installer.x64.exe": "notepad-plus-plus",
            "TIA_Portal_STEP7_Prof_V19.exe": "tia-portal",
            "SteamSetup.exe": "steam",
            "OfficeSetup.exe": "microsoft-365",
            "setup_witcher_3_4.04.exe": "gog-spiel",
            "CODESYS 3.5.20.0.exe": "codesys",
            "7z2408-x64.exe": "7zip",
            "irgendwas.exe": None,
        }
        for filename, expected in cases.items():
            with self.subTest(filename=filename):
                r = fr.find_recipe(filename, self.recipes)
                self.assertEqual(r.id if r else None, expected)

    def test_specific_pattern_wins(self):
        # passt auf GOG-Muster und TIA-Muster – TIA ist genauer
        r = fr.find_recipe("setup_tia_portal_v19.exe", self.recipes)
        self.assertEqual(r.id, "tia-portal")

    def test_invalid_runtime_rejected(self):
        bad = self.home / "bad.toml"
        bad.write_text('id="x"\nname="x"\nmatch=["x"]\nruntime="dos"\n')
        with self.assertRaises(ValueError):
            fr.load_recipe(bad)


class TestPrefixNames(Base):
    def test_names(self):
        cases = {
            "npp.8.6.4.Installer.x64.exe": "npp",
            "Firefox Setup 120.0.exe": "firefox",
            "7z2408-x64.exe": "7z",
            "setup_witcher_3_4.04.exe": "witcher",
            "Notepad++.exe": "notepadpp",
            "setup.exe": "programm",
        }
        for filename, expected in cases.items():
            with self.subTest(filename=filename):
                self.assertEqual(fr.prefix_name_from_file(Path(filename)), expected)


class TestPlans(Base):
    def test_unknown_program_gets_own_prefix(self):
        plan = fr.make_plan(self.touch("CoolTool_v2_Setup.exe"), [], self.recipes)
        self.assertEqual(plan.prefix_name, "cooltool")
        self.assertEqual(plan.run[0], "wine")
        self.assertEqual(plan.setup[0], ["wineboot", "-u"])
        self.assertIn(["winetricks", "-q", "win10"], plan.setup)

    def test_msi(self):
        plan = fr.make_plan(self.touch("tool.msi"), [], self.recipes)
        self.assertEqual(plan.run[:3], ["wine", "msiexec", "/i"])

    def test_gog_uses_proton_and_own_prefix(self):
        plan = fr.make_plan(self.touch("setup_witcher_3_4.04.exe"), [], self.recipes)
        self.assertEqual(plan.prefix_name, "witcher")
        self.assertEqual(plan.run[0], "umu-run")
        self.assertEqual(plan.env["GAMEID"], "umu-default")

    def test_program_inside_prefix_reuses_it(self):
        installer = self.touch("npp.8.6.4.Installer.x64.exe")
        plan = fr.make_plan(installer, [], self.recipes)
        self.assertEqual(plan.prefix_name, "notepad-plus-plus")
        fr.write_meta(plan.prefix, {"recipe": "notepad-plus-plus",
                                    "setup_hash": plan.recipe.setup_hash()})
        exe = self.touch("notepad++.exe",
                         plan.prefix / "drive_c/Program Files/Notepad++")
        plan2 = fr.make_plan(exe, [], self.recipes)
        self.assertEqual(plan2.prefix_name, "notepad-plus-plus")
        self.assertEqual(plan2.setup, [], "fertig eingerichteter Sandkasten wird nicht neu eingerichtet")

    def test_vm_recipe_does_not_start_wine(self):
        plan = fr.make_plan(self.touch("TIA_Portal_V19.exe"), [], self.recipes)
        self.assertEqual(plan.setup, [])
        with redirect_stdout(io.StringIO()) as out:
            code = fr.execute(plan, dry_run=True)
        self.assertEqual(code, 3)
        self.assertIn("Windows-VM", out.getvalue())

    def test_native_hint(self):
        plan = fr.make_plan(self.touch("SteamSetup.exe"), [], self.recipes)
        with redirect_stdout(io.StringIO()) as out:
            code = fr.execute(plan, dry_run=True)
        self.assertEqual(code, 0)
        self.assertIn("Proton", out.getvalue())


class TestCli(Base):
    def test_dry_run(self):
        exe = self.touch("npp.8.6.4.Installer.x64.exe")
        with redirect_stdout(io.StringIO()) as out:
            code = fr.main(["--dry-run", str(exe)])
        self.assertEqual(code, 0)
        self.assertIn("notepad-plus-plus", out.getvalue())
        self.assertFalse(self.prefixes.exists(), "dry-run darf nichts anlegen")

    def test_list_and_delete(self):
        (self.prefixes / "demo").mkdir(parents=True)
        with redirect_stdout(io.StringIO()) as out:
            fr.main(["--list"])
        self.assertIn("demo", out.getvalue())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(fr.main(["--delete", "demo", "--yes"]), 0)
        self.assertFalse((self.prefixes / "demo").exists())

    def test_delete_cannot_escape_root(self):
        outside = self.home / "wichtig"
        outside.mkdir()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(fr.main(["--delete", "../wichtig", "--yes"]), 1)
        self.assertTrue(outside.exists())

    def test_missing_file(self):
        self.assertEqual(fr.main(["--dry-run", str(self.home / "fehlt.exe")]), 1)


if __name__ == "__main__":
    unittest.main()
