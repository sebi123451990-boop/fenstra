"""Tests für das Dual-Boot-Skript mit simulierten Partitionen, EFI-Einträgen und GRUB-Datei."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIBEXEC = ROOT / "system_files/usr/libexec/fenstra"

WIN_ESP_UUID = "AAAA-1111"
WIN_PARTUUID = "11111111-aaaa-bbbb-cccc-000000000001"
OLD_PARTUUID = "99999999-dead-beef-0000-000000000009"   # Partition gibt es nicht mehr

FAKE_LSBLK = f"""#!/usr/bin/env bash
cat <<'X'
/dev/nvme0n1p1 c12a7328-f81f-11d2-ba4b-00a0c93ec93b {WIN_ESP_UUID} {WIN_PARTUUID}
/dev/nvme0n1p2 e3c9e316-0b5c-4db8-817d-f92df00215ae  22222222-0000-0000-0000-000000000002
/dev/nvme0n1p3 ebd0a0a2-b9e5-4433-87c0-68b6b72699c7 0123ABCD 33333333-0000-0000-0000-000000000003
X
"""

FAKE_EFIBOOTMGR = f"""#!/usr/bin/env bash
echo "$*" >> "$EFI_LOG"
[[ "$*" == *-o* || "$*" == *-n* || "$*" == *-c* ]] && exit 0
cat <<'X'
BootCurrent: 0001
BootOrder: $(cat "$EFI_ORDER")
X
cat <<'X'
Boot0000* Windows Boot Manager	HD(1,GPT,{OLD_PARTUUID},0x800,0x32000)/File(\\EFI\\Microsoft\\Boot\\bootmgfw.efi)
Boot0001* Fedora	HD(1,GPT,{WIN_PARTUUID},0x800,0x32000)/File(\\EFI\\fedora\\shimx64.efi)
Boot0002* Windows Boot Manager	HD(1,GPT,{WIN_PARTUUID},0x800,0x32000)/File(\\EFI\\Microsoft\\Boot\\bootmgfw.efi)
Boot0003  UEFI: USB-Stick	PciRoot(0x0)/USB(0x1,0x0)
X
"""


class TestDualboot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        (t / "bin").mkdir()
        for name, body in (("lsblk", FAKE_LSBLK), ("efibootmgr", FAKE_EFIBOOTMGR)):
            p = t / "bin" / name
            p.write_text(body.replace("$(cat \"$EFI_ORDER\")", "ORDER_PLACEHOLDER"))
            p.chmod(0o755)
        # BootOrder dynamisch aus Datei lesen
        efi = t / "bin/efibootmgr"
        efi.write_text(efi.read_text().replace("BootOrder: ORDER_PLACEHOLDER\nX",
                                               "X\necho \"BootOrder: $(cat \"$EFI_ORDER\")\""))
        self.order = t / "order"
        self.order.write_text("0002,0001,0003")   # Windows-Update hat sich vorgedrängelt
        self.log = t / "efi.log"
        self.esp = t / "esp"
        self.boot = t / "boot/grub2"
        self.boot.mkdir(parents=True)
        self.user_cfg = self.boot / "user.cfg"
        self.state = t / "state"
        self.override = t / "local/fenstra-windows-starten.desktop"
        self.env = {
            **os.environ,
            "PATH": f"{t / 'bin'}:{os.environ['PATH']}",
            "EFI_LOG": str(self.log), "EFI_ORDER": str(self.order),
            "FENSTRA_TEST": "1",
            "FENSTRA_LIB": str(LIBEXEC / "dualboot-lib.sh"),
            "FENSTRA_ESP_ROOT": str(self.esp),
            "FENSTRA_USER_CFG": str(self.user_cfg),
            "FENSTRA_STATE_DIR": str(self.state),
            "FENSTRA_WIN_OVERRIDE": str(self.override),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def windows_installieren(self):
        f = self.esp / WIN_ESP_UUID / "EFI/Microsoft/Boot/bootmgfw.efi"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x")

    def run_script(self, name, *args):
        return subprocess.run(["bash", str(LIBEXEC / name), *args], env=self.env,
                              capture_output=True, text=True)

    def efi_calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_windows_entry_added_and_linux_stays_default(self):
        self.windows_installieren()
        r = self.run_script("dualboot", "pruefen")
        self.assertEqual(r.returncode, 0, r.stderr)
        cfg = self.user_cfg.read_text()
        self.assertIn("menuentry 'Windows'", cfg)
        self.assertIn(f"--set=root {WIN_ESP_UUID}", cfg)
        self.assertIn("set default=1", cfg)
        self.assertIn("timeout_style=menu", cfg)
        self.assertTrue((self.state / "windows-vorhanden").exists())
        self.assertFalse(self.override.exists())

    def test_boot_order_restored(self):
        self.windows_installieren()
        self.run_script("dualboot", "pruefen")
        self.assertIn("-q -o 0001,0002,0003", self.efi_calls())

    def test_boot_order_untouched_when_already_first(self):
        self.order.write_text("0001,0002")
        self.run_script("dualboot", "pruefen")
        self.assertFalse(any("-o" in c for c in self.efi_calls()))

    def test_existing_user_cfg_kept_and_idempotent(self):
        self.windows_installieren()
        self.user_cfg.write_text("GRUB2_PASSWORD=grub.pbkdf2.sha512.geheim\n")
        self.run_script("dualboot", "pruefen")
        first = self.user_cfg.read_text()
        self.run_script("dualboot", "pruefen")
        self.assertEqual(self.user_cfg.read_text(), first, "zweiter Lauf darf nichts ändern")
        self.assertTrue(first.startswith("GRUB2_PASSWORD="))
        self.assertEqual(first.count("BEGIN fenstra-windows"), 1)

    def test_windows_removed(self):
        self.windows_installieren()
        self.user_cfg.write_text("set foo=1\n")
        self.run_script("dualboot", "pruefen")
        for p in (self.esp / WIN_ESP_UUID).rglob("*.efi"):
            p.unlink()
        self.run_script("dualboot", "pruefen")
        self.assertEqual(self.user_cfg.read_text(), "set foo=1\n")
        self.assertIn("Hidden=true", self.override.read_text())

    def test_no_windows_no_user_cfg(self):
        self.run_script("dualboot", "pruefen")
        self.assertFalse(self.user_cfg.exists())

    def test_windows_once_picks_entry_on_existing_partition(self):
        r = self.run_script("windows-einmalig")
        self.assertEqual(r.returncode, 0, r.stderr)
        # Boot0000 zeigt auf eine gelöschte Partition und darf nicht gewählt werden
        self.assertIn("-q -n 0002", self.efi_calls())

    def test_bootreparatur_existing_entry(self):
        r = self.run_script("dualboot", "bootreparatur")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("-q -o 0001,0002,0003", self.efi_calls())


if __name__ == "__main__":
    unittest.main()
