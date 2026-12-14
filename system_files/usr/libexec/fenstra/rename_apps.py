#!/usr/bin/env python3
"""Gibt Programmen im Startmenü vertraute deutsche Windows-Namen.

Aufruf: rename-apps.py VERZEICHNIS "datei.desktop=Neuer Name|Suchwort;Suchwort;" ...

Setzt im Abschnitt [Desktop Entry] Name[de] und ergänzt Keywords[de],
damit z. B. die Suche nach „Explorer“ oder „Task-Manager“ im Startmenü funktioniert.
Der englische Name (Name=) bleibt unverändert. Fehlende Dateien werden übersprungen.
"""

import sys
from pathlib import Path


def rename(path: Path, name: str, keywords: str) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()

    # 1. Durchgang: vorhandene deutsche Suchwörter einsammeln
    old_keywords = ""
    in_main = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_main = stripped == "[Desktop Entry]"
        elif in_main and line.startswith("Keywords[de]="):
            old_keywords = line.split("=", 1)[1]

    # 2. Durchgang: neu schreiben
    out: list[str] = []
    in_main = False
    inserted = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_main = stripped == "[Desktop Entry]"
        if in_main and (line.startswith("Name[de]=") or line.startswith("Keywords[de]=")):
            continue
        out.append(line)
        if in_main and not inserted and line.startswith("Name="):
            out.append(f"Name[de]={name}")
            words = [w for w in (keywords + ";" + old_keywords).split(";") if w]
            unique = list(dict.fromkeys(words))   # doppelte entfernen, Reihenfolge behalten
            if unique:
                out.append("Keywords[de]=" + ";".join(unique) + ";")
            inserted = True
    if not inserted:
        raise ValueError(f"{path.name}: kein Name= im [Desktop Entry]")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> int:
    directory = Path(sys.argv[1])
    for spec in sys.argv[2:]:
        filename, rest = spec.split("=", 1)
        name, _, keywords = rest.partition("|")
        path = directory / filename
        if not path.is_file():
            print(f"übersprungen (nicht installiert): {filename}")
            continue
        rename(path, name, keywords)
        print(f"{filename} → {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
