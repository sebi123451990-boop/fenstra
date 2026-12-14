#!/usr/bin/env python3
"""Signaturprüfung für Fenstra-Updates einrichten (beim Bauen des Images).

Liegt build_files/cosign.pub vor und ist IMAGE_REPO gesetzt, wird
  * der öffentliche Schlüssel nach /etc/pki/containers/fenstra.pub kopiert,
  * /etc/containers/policy.json um eine sigstoreSigned-Regel für IMAGE_REPO ergänzt,
  * /etc/containers/registries.d/fenstra.yaml angelegt (Signaturen liegen in der Registry).
Ohne Schlüssel passiert nichts – unsignierte Eigenbauten bleiben möglich.

Aufruf: signatur.py SCHLUESSEL IMAGE_REPO [WURZEL]
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path


def einrichten(schluessel: Path, repo: str, wurzel: Path = Path("/")) -> bool:
    if not schluessel.is_file() or not repo:
        print("Signaturprüfung: kein cosign.pub oder IMAGE_REPO – übersprungen")
        return False
    if "BEGIN PUBLIC KEY" not in schluessel.read_text(encoding="ascii", errors="replace"):
        raise SystemExit("cosign.pub ist kein öffentlicher Schlüssel – bitte NIE den privaten Schlüssel einchecken")
    ziel = wurzel / "etc/pki/containers/fenstra.pub"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(schluessel, ziel)

    policy_datei = wurzel / "etc/containers/policy.json"
    try:
        policy = json.loads(policy_datei.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        policy = {"default": [{"type": "insecureAcceptAnything"}]}
    transports = policy.setdefault("transports", {})
    regel = [{"type": "sigstoreSigned", "keyPath": "/etc/pki/containers/fenstra.pub",
              "signedIdentity": {"type": "matchRepository"}}]
    transports.setdefault("docker", {})[repo] = regel
    policy_datei.parent.mkdir(parents=True, exist_ok=True)
    policy_datei.write_text(json.dumps(policy, indent=4) + "\n", encoding="utf-8")

    reg = wurzel / "etc/containers/registries.d/fenstra.yaml"
    reg.parent.mkdir(parents=True, exist_ok=True)
    reg.write_text(f"docker:\n  {repo}:\n    use-sigstore-attachments: true\n", encoding="utf-8")
    print(f"Signaturprüfung für {repo} eingerichtet")
    return True


if __name__ == "__main__":
    einrichten(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else Path("/"))
