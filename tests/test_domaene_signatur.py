"""Tests: Domänen-Helfer (mit nachgebautem realm) und Signaturprüfung (policy.json)."""

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELFER = ROOT / "system_files/usr/libexec/fenstra/domaene"
SIGNATUR = ROOT / "build_files/signatur.py"

FAKE_REALM = r"""#!/usr/bin/env python3
import os, sys, pathlib
zustand = pathlib.Path(os.environ["FAKE_STATE"])
log = pathlib.Path(os.environ["FAKE_LOG"])
log.open("a").write("realm " + " ".join(sys.argv[1:]) + "\n")
a = sys.argv[1:]
if a[0] == "list":
    print(zustand.read_text() if zustand.exists() else "", end="")
elif a[0] == "discover":
    sys.exit(0 if a[1] == "firma.local" else 1)
elif a[0] == "join":
    pw = sys.stdin.readline().rstrip("\n")
    pathlib.Path(os.environ["FAKE_PW"]).write_text(pw)
    if pw != "Geheim 123!":
        print("realm: Couldn't join realm: Insufficient permissions to join the domain", file=sys.stderr)
        sys.exit(1)
    zustand.write_text("firma.local\n")
    conf = pathlib.Path(os.environ["FENSTRA_SSSD_CONF"])
    conf.write_text("[sssd]\ndomains = firma.local\n\n[domain/firma.local]\nid_provider = ad\n"
                    "use_fully_qualified_names = True\nfallback_homedir = /home/%u@%d\n")
elif a[0] == "leave":
    zustand.unlink()
"""
NOOP = "#!/bin/sh\necho \"$(basename \"$0\") $*\" >> \"$FAKE_LOG\"\n"


class TestDomaene(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        b = t / "bin"
        b.mkdir()
        for name, inhalt in {"realm": FAKE_REALM, "authselect": NOOP, "systemctl": NOOP, "hostnamectl": NOOP}.items():
            (b / name).write_text(inhalt)
            (b / name).chmod(0o755)
        self.env = dict(os.environ, PATH=f"{b}:{os.environ['PATH']}", FAKE_STATE=str(t / "state"),
                        FAKE_LOG=str(t / "log"), FAKE_PW=str(t / "pw"),
                        FENSTRA_SSSD_CONF=str(t / "sssd.conf"), FENSTRA_SUDOERS=str(t / "sudoers"))
        self.t = t

    def tearDown(self):
        self.tmp.cleanup()

    def lauf(self, *args, eingabe=""):
        return subprocess.run([sys.executable, str(HELFER), *args], input=eingabe,
                              capture_output=True, text=True, env=self.env)

    def test_beitreten_und_verlassen(self):
        r = self.lauf("beitreten", "firma.local", "administrator", "--admins-duerfen-verwalten",
                      "--rechnername", "PC-MUELLER", eingabe="Geheim 123!\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.t / "pw").read_text(), "Geheim 123!")
        log = (self.t / "log").read_text()
        self.assertNotIn("Geheim", log)                       # Kennwort nie auf der Befehlszeile
        self.assertIn("hostnamectl set-hostname PC-MUELLER", log)
        self.assertIn("authselect enable-feature with-mkhomedir", log)
        conf = (self.t / "sssd.conf").read_text()
        self.assertIn("use_fully_qualified_names = False", conf)
        self.assertIn("fallback_homedir = /home/%u", conf)
        self.assertEqual(stat.S_IMODE((self.t / "sssd.conf").stat().st_mode), 0o600)
        self.assertIn("%domain\\ admins", (self.t / "sudoers").read_text())
        self.assertEqual(json.loads(self.lauf("status").stdout)["domaenen"], ["firma.local"])
        # zweiter Beitritt wird abgelehnt
        self.assertEqual(self.lauf("beitreten", "firma.local", "administrator", eingabe="x\n").returncode, 1)
        r = self.lauf("verlassen")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.t / "sudoers").exists())
        self.assertFalse(json.loads(self.lauf("status").stdout)["verbunden"])

    def test_falsches_kennwort(self):
        r = self.lauf("beitreten", "firma.local", "administrator", eingabe="falsch\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Kennwort ist falsch", r.stderr)

    def test_unbekannte_domaene(self):
        r = self.lauf("beitreten", "gibtsnicht.local", "admin", eingabe="x\n")
        self.assertIn("nicht gefunden", r.stderr)

    def test_eingaben_pruefen(self):
        for args in (["firma", "admin"], ["firma.local; rm -rf /", "admin"], ["firma.local", "-admin"],
                     ["firma.local", "admin x"], ["firma.local", "admin", "--rechnername", "VIEL-ZU-LANGER-NAME"]):
            r = self.lauf("beitreten", *args, eingabe="x\n")
            self.assertEqual(r.returncode, 1, args)
        self.assertFalse((self.t / "log").exists() and "join" in (self.t / "log").read_text())
        self.assertEqual(self.lauf("beitreten", "firma.local", "admin", eingabe="\n").returncode, 1)


class TestSignatur(unittest.TestCase):
    def test_policy_ergaenzen(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w / "etc/containers").mkdir(parents=True)
            (w / "etc/containers/policy.json").write_text(json.dumps({
                "default": [{"type": "reject"}],
                "transports": {"docker": {"ghcr.io/ublue-os": [{"type": "sigstoreSigned", "keyPath": "/x"}]}}}))
            key = w / "cosign.pub"
            key.write_text("-----BEGIN PUBLIC KEY-----\nabc\n-----END PUBLIC KEY-----\n")
            subprocess.run([sys.executable, str(SIGNATUR), str(key), "ghcr.io/max/fenstra", str(w)], check=True,
                           capture_output=True)
            p = json.loads((w / "etc/containers/policy.json").read_text())
            self.assertIn("ghcr.io/ublue-os", p["transports"]["docker"])          # Bestehendes bleibt
            regel = p["transports"]["docker"]["ghcr.io/max/fenstra"][0]
            self.assertEqual(regel["keyPath"], "/etc/pki/containers/fenstra.pub")
            self.assertTrue((w / "etc/pki/containers/fenstra.pub").is_file())
            self.assertIn("use-sigstore-attachments: true", (w / "etc/containers/registries.d/fenstra.yaml").read_text())

    def test_ohne_schluessel_und_privater_schluessel(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            r = subprocess.run([sys.executable, str(SIGNATUR), str(w / "fehlt.pub"), "ghcr.io/max/fenstra", str(w)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)
            self.assertFalse((w / "etc").exists())
            key = w / "cosign.pub"
            key.write_text("-----BEGIN ENCRYPTED SIGSTORE PRIVATE KEY-----\n")
            r = subprocess.run([sys.executable, str(SIGNATUR), str(key), "ghcr.io/max/fenstra", str(w)],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
