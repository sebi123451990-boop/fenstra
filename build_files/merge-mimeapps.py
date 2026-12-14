#!/usr/bin/env python3
"""Setzt Standardprogramme in einer mimeapps.list, ohne bestehende Einträge zu verlieren.

Aufruf:
  merge-mimeapps.py ZIEL DEFAULTS.list [--desktop DATEI.desktop ...]

- ZIEL: z. B. /etc/xdg/mimeapps.list (wird angelegt, falls nicht vorhanden)
- DEFAULTS.list: feste Zuordnungen (Abschnitt [Default Applications])
- --desktop: jede genannte .desktop-Datei wird Standard für alle MIME-Typen,
  die sie selbst in „MimeType=“ angibt (z. B. OpenOffice Writer für .odt/.doc/.docx)
Feste Zuordnungen aus DEFAULTS.list haben immer Vorrang.
"""

import argparse
import configparser
from pathlib import Path

SECTION = "Default Applications"


def read_list(path: Path) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str  # Groß-/Kleinschreibung der MIME-Typen erhalten
    if path.is_file():
        cp.read(path, encoding="utf-8")
    return cp


def desktop_mimetypes(path: Path) -> list[str]:
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("MimeType="):
            return [m for m in line.split("=", 1)[1].split(";") if m.strip()]
    return []


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("target", type=Path)
    ap.add_argument("defaults", type=Path)
    ap.add_argument("--desktop", type=Path, action="append", default=[])
    ns = ap.parse_args()

    target = read_list(ns.target)
    if not target.has_section(SECTION):
        target.add_section(SECTION)

    for desktop in ns.desktop:
        for mime in desktop_mimetypes(desktop):
            target[SECTION][mime] = desktop.name

    fixed = read_list(ns.defaults)
    if fixed.has_section(SECTION):
        for mime, app in fixed[SECTION].items():
            target[SECTION][mime] = app

    ns.target.parent.mkdir(parents=True, exist_ok=True)
    with ns.target.open("w", encoding="utf-8") as fh:
        target.write(fh, space_around_delimiters=False)
    print(f"{ns.target}: {len(target[SECTION])} Zuordnungen")


if __name__ == "__main__":
    main()
