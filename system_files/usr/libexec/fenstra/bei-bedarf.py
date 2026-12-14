#!/usr/bin/env python3
"""Hintergrundprogramme nur starten, wenn sie gebraucht werden (bei jeder Anmeldung).

Beim Bau des Images werden einige Autostart-Einträge der Basis nach
/usr/share/fenstra/autostart-bei-bedarf verschoben. Dieses Skript entscheidet je Eintrag:

  KDE Connect (Smartphone-Link)  – nur wenn schon ein Telefon gekoppelt ist
                                   (sonst startet es beim Öffnen von „Smartphone-Link“)
  Steam                          – nur mit gewähltem Gaming-Paket
  Discover-Update-Hinweis        – nie (Fenstra meldet Updates selbst)
  alles andere                   – wie bisher

Hat der Benutzer einen gleichnamigen Eintrag in ~/.config/autostart, gilt dessen Hidden=…
"""
from __future__ import annotations

import configparser
import os
import shlex
import subprocess
import sys
from pathlib import Path

ORDNER = Path(os.environ.get("FENSTRA_BEI_BEDARF", "/usr/share/fenstra/autostart-bei-bedarf"))
AUSWAHL = Path(os.environ.get("FENSTRA_AUSWAHL", "/var/lib/fenstra/auswahl"))


def konfig() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def eintrag(datei: Path) -> configparser.SectionProxy | None:
    cp = configparser.RawConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(datei, encoding="utf-8")
    except configparser.Error:
        return None
    return cp["Desktop Entry"] if cp.has_section("Desktop Entry") else None


def telefon_gekoppelt() -> bool:
    datei = konfig() / "kdeconnect/trusted_devices"
    try:
        return any(z.startswith("[") for z in datei.read_text(encoding="utf-8").splitlines())
    except OSError:
        return False


def gaming_gewaehlt() -> bool:
    try:
        return "gaming" in AUSWAHL.read_text().split()
    except OSError:
        return False


def entscheiden(name: str) -> bool:
    n = name.lower()
    if "discover" in n and "notifier" in n:
        return False
    if "kdeconnect" in n:
        return telefon_gekoppelt()
    if "steam" in n:
        return gaming_gewaehlt()
    return True


def vom_benutzer_abgeschaltet(name: str) -> bool:
    e = eintrag(konfig() / "autostart" / name)
    return e is not None and e.get("Hidden", "false").lower() == "true"


def exec_zeile(exe: str) -> list[str]:
    teile = shlex.split(exe)
    return [t.replace("%%", "%") for t in teile if not (len(t) == 2 and t[0] == "%")]


def plan() -> list[tuple[str, list[str]]]:
    starten = []
    if not ORDNER.is_dir():
        return starten
    for datei in sorted(ORDNER.glob("*.desktop")):
        e = eintrag(datei)
        if e is None or not e.get("Exec"):
            continue
        if not entscheiden(datei.name) or vom_benutzer_abgeschaltet(datei.name):
            continue
        starten.append((datei.name, exec_zeile(e["Exec"])))
    return starten


def main(argv: list[str]) -> int:
    probelauf = "--plan" in argv
    for name, befehl in plan():
        if probelauf:
            print(name, " ".join(befehl))
            continue
        try:
            subprocess.Popen(befehl, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as fehler:
            print(f"{name}: {fehler}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
