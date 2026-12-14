"""Tests für den Windows-VM-Assistenten (Antwortdatei und VM-Anlage mit simulierten Werkzeugen)."""

import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIBEXEC = ROOT / "system_files/usr/libexec/fenstra"
NS = {"u": "urn:schemas-microsoft-com:unattend"}


class TestAntwortdatei(unittest.TestCase):
    def erzeuge(self, benutzer, kennwort):
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / "autounattend.xml"
            r = subprocess.run([sys.executable, str(LIBEXEC / "vm_antwortdatei.py"), str(ziel)],
                               input=f"{benutzer}\n{kennwort}\n", capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(oct(ziel.stat().st_mode & 0o777), "0o600")
            return ziel.read_text(encoding="utf-8")

    def test_gueltiges_xml_mit_konto(self):
        xml = self.erzeuge("max", 'Ge<h>eim&"1')
        root = ET.fromstring(xml)            # muss trotz Sonderzeichen gültiges XML sein
        werte = [e.text for e in root.iter("{urn:schemas-microsoft-com:unattend}Value")]
        self.assertIn('Ge<h>eim&"1', werte)
        namen = [e.text for e in root.iter("{urn:schemas-microsoft-com:unattend}Name")]
        self.assertIn("max", namen)

    def test_inhalte(self):
        root = ET.fromstring(self.erzeuge("anna", "test1234"))
        paesse = [s.get("pass") for s in root.findall("u:settings", NS)]
        self.assertEqual(paesse, ["windowsPE", "specialize", "oobeSystem"])
        texte = "".join(root.itertext())
        self.assertIn("VK7JG-NPHTM-C97JM-9MPGT-3V66T", texte)
        self.assertIn("fDenyTSConnections", texte)
        self.assertIn("fDisabledAllowList", texte)
        self.assertIn("de-DE", texte)
        befehle = root.findall(".//u:FirstLogonCommands/u:SynchronousCommand", NS)
        orders = [int(b.find("u:Order", NS).text) for b in befehle]
        self.assertEqual(orders, list(range(1, len(befehle) + 1)))

    def test_ohne_kennwort(self):
        r = subprocess.run([sys.executable, str(LIBEXEC / "vm_antwortdatei.py"), "/tmp/x.xml"],
                           input="max\n\n", capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)


class TestVmEinrichten(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        (t / "bin").mkdir()
        self.log = t / "log"
        self.vm_existiert = t / "vm-existiert"
        fakes = {
            "virsh": f'#!/bin/bash\necho "virsh $*" >> {self.log}\n'
                     f'[[ "$*" == *dominfo* ]] && {{ [[ -f {self.vm_existiert} ]] && exit 0 || exit 1; }}\nexit 0\n',
            "xorriso": f'#!/bin/bash\necho "xorriso $*" >> {self.log}\n'
                       'while [[ $# -gt 0 ]]; do [[ "$1" == -o ]] && { touch "$2"; }; shift; done\n',
            "virt-install": f'#!/bin/bash\necho "virt-install $*" >> {self.log}\n',
        }
        for name, inhalt in fakes.items():
            p = t / "bin" / name
            p.write_text(inhalt)
            p.chmod(0o755)
        self.iso = t / "Win11_Deutsch.iso"
        self.iso.write_bytes(b"ISO")
        self.bilder = t / "images"
        self.env = {**os.environ, "PATH": f"{t / 'bin'}:{os.environ['PATH']}", "FENSTRA_TEST": "1",
                    "FENSTRA_VM_IMAGES": str(self.bilder), "FENSTRA_VM_WORK": str(t / "work"),
                    "FENSTRA_LIBEXEC": str(LIBEXEC)}

    def tearDown(self):
        self.tmp.cleanup()

    def lauf(self, *args, eingabe="max\ngeheim1\n"):
        return subprocess.run(["bash", str(LIBEXEC / "vm-einrichten"), *args], env=self.env,
                              input=eingabe, capture_output=True, text=True)

    def test_vm_anlegen(self):
        r = self.lauf(str(self.iso), "8192", "4", "80")
        self.assertEqual(r.returncode, 0, r.stderr)
        log = self.log.read_text()
        self.assertIn("--boot uefi", log)
        self.assertIn("--tpm backend.type=emulator,backend.version=2.0,model=tpm-crb", log)
        self.assertIn("--memory 8192 --vcpus 4", log)
        self.assertIn("size=80,bus=sata", log)
        self.assertIn(f"--cdrom {self.bilder}/windows-installation.iso", log)
        self.assertTrue((self.bilder / "windows-installation.iso").exists())
        self.assertTrue((self.bilder / "windows-antwort.iso").exists())
        self.assertFalse(any(Path(self.env["FENSTRA_VM_WORK"]).rglob("autounattend.xml")),
                         "Antwortdatei mit Kennwort muss danach gelöscht sein")
        self.assertNotIn("geheim1", log, "Kennwort darf nie in Befehlszeilen auftauchen")

    def test_ungueltig(self):
        for args, eingabe in [((str(self.iso), "1024", "4", "80"), "max\ngeheim1\n"),
                              ((str(self.iso), "8192", "1", "80"), "max\ngeheim1\n"),
                              ((str(self.iso), "8192", "4", "20"), "max\ngeheim1\n"),
                              (("/gibt/es/nicht.iso", "8192", "4", "80"), "max\ngeheim1\n"),
                              ((str(self.iso), "8192", "4", "80"), "max mustermann\ngeheim1\n"),
                              ((str(self.iso), "8192", "4", "80"), "max\nab\n")]:
            with self.subTest(args=args, eingabe=eingabe):
                self.assertNotEqual(self.lauf(*args, eingabe=eingabe).returncode, 0)

    def test_vm_existiert_schon(self):
        self.vm_existiert.touch()
        r = self.lauf(str(self.iso), "8192", "4", "80")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("bereits", r.stderr)


if __name__ == "__main__":
    unittest.main()
