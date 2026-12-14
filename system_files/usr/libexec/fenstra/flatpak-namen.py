#!/usr/bin/env python3
"""Gibt Flatpak-Programmen im Startmenü deutsche Windows-Namen (pro Benutzer).

Flatpak-Einträge haben Vorrang vor Systemeinträgen. Darum wird für jedes Programm
eine Kopie mit geändertem Name[de] in ~/.local/share/applications angelegt
(markiert mit X-Fenstra-Umbenannt=true). Fremde Dateien werden nie überschrieben;
ist das Programm deinstalliert, wird die Kopie entfernt.
"""
import importlib.util
import os
import sys
from pathlib import Path

LIBEXEC = Path(os.environ.get("FENSTRA_LIBEXEC", "/usr/libexec/fenstra"))
LISTE = Path(os.environ.get("FENSTRA_NAMEN_LISTE", "/usr/share/fenstra/flatpak-namen.list"))
QUELLEN = [Path(p) for p in os.environ.get(
    "FENSTRA_FLATPAK_EXPORTS",
    f"{Path.home()}/.local/share/flatpak/exports/share/applications:/var/lib/flatpak/exports/share/applications",
).split(":")]
ZIEL = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "applications"
MARKE = "X-Fenstra-Umbenannt=true"

spec = importlib.util.spec_from_file_location("rename_apps", LIBEXEC / "rename_apps.py")
rename_apps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rename_apps)


def eintraege():
    for zeile in LISTE.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile or zeile.startswith("#"):
            continue
        datei, rest = zeile.split("=", 1)
        name, _, stichworte = rest.partition("|")
        yield datei, name, stichworte


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    for datei, name, stichworte in eintraege():
        ziel = ZIEL / datei
        eigene = ziel.is_file() and MARKE in ziel.read_text(encoding="utf-8", errors="replace")
        if ziel.exists() and not eigene:
            continue                       # vom Benutzer selbst angelegt – nicht anfassen
        quelle = next((q / datei for q in QUELLEN if (q / datei).is_file()), None)
        if quelle is None:
            if eigene:
                ziel.unlink()              # Programm wurde entfernt
            continue
        text = quelle.read_text(encoding="utf-8")
        text = text.replace("[Desktop Entry]\n", f"[Desktop Entry]\n{MARKE}\n", 1)
        ziel.write_text(text, encoding="utf-8")
        rename_apps.rename(ziel, name, stichworte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
