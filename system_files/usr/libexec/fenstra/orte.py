#!/usr/bin/env python3
"""Trägt „Dieser PC“ als ersten Eintrag in die Orte-Leiste des Explorers (Dolphin) ein.

Gibt es noch keine Orte-Datei (~/.local/share/user-places.xbel), wird eine mit den
Windows-üblichen Einträgen angelegt: Dieser PC, Eigene Dateien, Desktop, Dokumente,
Downloads, Bilder, Musik, Videos, Papierkorb.
"""
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share"))
DATEI = Path(os.environ.get("FENSTRA_PLACES", DATA / "user-places.xbel"))
DIESER_PC = Path(os.environ.get("FENSTRA_DIESER_PC", DATA / "fenstra" / "Dieser PC"))
NS_BOOKMARK = "http://www.freedesktop.org/standards/desktop-bookmarks"
ET.register_namespace("bookmark", NS_BOOKMARK)
ET.register_namespace("mime", "http://www.freedesktop.org/standards/shared-mime-info")
ET.register_namespace("kdepriv", "http://www.kde.org/kdepriv")


def user_dir(name: str, fallback: str) -> Path:
    try:
        out = subprocess.run(["xdg-user-dir", name], capture_output=True, text=True, timeout=5).stdout.strip()
        if out and out != str(HOME):
            return Path(out)
    except (OSError, subprocess.SubprocessError):
        pass
    return HOME / fallback


def lesezeichen(href: str, titel: str, icon: str) -> ET.Element:
    b = ET.Element("bookmark", href=href)
    ET.SubElement(b, "title").text = titel
    info = ET.SubElement(b, "info")
    meta = ET.SubElement(info, "metadata", owner="http://freedesktop.org")
    ET.SubElement(meta, f"{{{NS_BOOKMARK}}}icon", name=icon)
    return b


def standard() -> ET.Element:
    root = ET.Element("xbel")
    for href, titel, icon in [
        (HOME.as_uri(), "Eigene Dateien", "user-home"),
        (user_dir("DESKTOP", "Desktop").as_uri(), "Desktop", "user-desktop"),
        (user_dir("DOCUMENTS", "Dokumente").as_uri(), "Dokumente", "folder-documents"),
        (user_dir("DOWNLOAD", "Downloads").as_uri(), "Downloads", "folder-download"),
        (user_dir("PICTURES", "Bilder").as_uri(), "Bilder", "folder-pictures"),
        (user_dir("MUSIC", "Musik").as_uri(), "Musik", "folder-music"),
        (user_dir("VIDEOS", "Videos").as_uri(), "Videos", "folder-videos"),
        ("trash:/", "Papierkorb", "user-trash"),
    ]:
        root.append(lesezeichen(href, titel, icon))
    return root


def main() -> int:
    href = DIESER_PC.as_uri()
    if DATEI.is_file():
        root = ET.parse(DATEI).getroot()
    else:
        root = standard()
    if any(b.get("href") == href for b in root.iter("bookmark")):
        return 0
    root.insert(0, lesezeichen(href, "Dieser PC", "computer"))
    DATEI.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, " ")
    inhalt = ET.tostring(root, encoding="unicode")
    DATEI.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xbel>\n' + inhalt + "\n",
                     encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
