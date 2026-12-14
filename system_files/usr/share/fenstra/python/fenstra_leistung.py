"""Leistungsoptionen – wie „Visuelle Effekte → Für optimale Leistung anpassen“ unter Windows.

Modi (gespeichert in ~/.config/fenstra/leistung):
  auto    – Fenstra entscheidet nach der Hardware (Standard)
  schoen  – „Optimale Darstellung“: Glas-Effekt, Animationen, Vorschaubilder, Dateiindex
  schnell – „Optimale Leistung“: ohne Glas und Animationen, einfacher Programmumschalter,
            kein Dateiindex im Hintergrund

Bei „schoen“ werden die eigenen Einträge des Benutzers gelöscht, sodass die Fenstra-Vorgaben
aus /etc/xdg gelten. Angewendet wird nur, wenn sich die Stufe ändert – eigene Anpassungen in den
Systemeinstellungen bleiben sonst erhalten.
"""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
from pathlib import Path

MODI = ("auto", "schoen", "schnell")

# (Datei, Gruppe, Schlüssel, Wert bei „schnell“)
EINSTELLUNGEN = [
    ("kwinrc", "Plugins", "blurEnabled", "false"),           # Glas-/Unschärfe-Effekt
    ("kwinrc", "Plugins", "contrastEnabled", "false"),
    ("kwinrc", "Plugins", "slidingpopupsEnabled", "false"),
    ("kwinrc", "TabBox", "LayoutName", "big_icons"),         # Alt+Tab ohne Live-Vorschaubilder
    ("kdeglobals", "KDE", "AnimationDurationFactor", "0"),   # keine Animationen
    ("baloofilerc", "Basic Settings", "Indexing-Enabled", "false"),  # kein Dateiindex
]


def konfig_ordner() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def ram_mb() -> int:
    try:
        for zeile in Path(os.environ.get("FENSTRA_MEMINFO", "/proc/meminfo")).read_text().splitlines():
            if zeile.startswith("MemTotal:"):
                return int(zeile.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        pass
    return 0


def threads() -> int:
    if os.environ.get("FENSTRA_CPUS"):
        return int(os.environ["FENSTRA_CPUS"])
    return os.cpu_count() or 1


def grafikbeschleunigung() -> bool:
    """Gibt es eine Grafikkarte mit Treiber? Ohne Render-Knoten zeichnet der Prozessor alles selbst."""
    muster = os.environ.get("FENSTRA_DRI", "/dev/dri") + "/renderD*"
    return bool(glob.glob(muster))


def hardware() -> dict:
    return {"ram_mb": ram_mb(), "threads": threads(), "grafik": grafikbeschleunigung()}


def ist_schwach(hw: dict) -> bool:
    return (0 < hw["ram_mb"] < 6000) or hw["threads"] <= 2 or not hw["grafik"]


def modus() -> str:
    try:
        m = (konfig_ordner() / "fenstra/leistung").read_text().strip()
    except OSError:
        return "auto"
    return m if m in MODI else "auto"


def stufe(m: str | None = None, hw: dict | None = None) -> str:
    """Tatsächlich anzuwendende Stufe: „schoen“ oder „schnell“."""
    m = m or modus()
    if m != "auto":
        return m
    return "schnell" if ist_schwach(hw or hardware()) else "schoen"


def befehle(st: str) -> list[list[str]]:
    """kwriteconfig6-Aufrufe für eine Stufe."""
    aus = []
    for datei, gruppe, schluessel, wert in EINSTELLUNGEN:
        basis = ["kwriteconfig6", "--file", datei, "--group", gruppe, "--key", schluessel]
        aus.append(basis + ([wert] if st == "schnell" else ["--delete"]))
    return aus


def anwenden(st: str, ausfuehren=subprocess.run) -> None:
    for b in befehle(st):
        ausfuehren(b, check=False)
    for b in (["dbus-send", "--session", "--type=method_call", "--dest=org.kde.KWin", "/KWin",
               "org.kde.KWin.reconfigure"],
              ["balooctl6", "disable" if st == "schnell" else "enable"]):
        if shutil.which(b[0]) or ausfuehren is not subprocess.run:
            ausfuehren(b, check=False)
    marke = konfig_ordner() / "fenstra/leistung-angewendet"
    marke.parent.mkdir(parents=True, exist_ok=True)
    marke.write_text(st + "\n")


def angewendet() -> str:
    try:
        return (konfig_ordner() / "fenstra/leistung-angewendet").read_text().strip()
    except OSError:
        return ""


def setzen(m: str, ausfuehren=subprocess.run) -> str:
    if m not in MODI:
        raise ValueError(m)
    datei = konfig_ordner() / "fenstra/leistung"
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(m + "\n")
    st = stufe(m)
    anwenden(st, ausfuehren)
    return st


def bei_anmeldung(ausfuehren=subprocess.run) -> str | None:
    """Nur anwenden, wenn sich die Stufe geändert hat (z. B. Festplatte in neuen Rechner, RAM aufgerüstet).

    Die allererste Anmeldung mit „schoen“ ändert nichts – dann gelten ohnehin die Vorgaben.
    """
    st = stufe()
    vorher = angewendet()
    if st == vorher or (not vorher and st == "schoen"):
        if not vorher:
            marke = konfig_ordner() / "fenstra/leistung-angewendet"
            marke.parent.mkdir(parents=True, exist_ok=True)
            marke.write_text(st + "\n")
        return None
    anwenden(st, ausfuehren)
    return st


def beschreibung(hw: dict | None = None) -> str:
    hw = hw or hardware()
    teile = [f"{hw['ram_mb'] / 1024:.0f} GB Arbeitsspeicher", f"{hw['threads']} Prozessor-Threads",
             "Grafikbeschleunigung" if hw["grafik"] else "keine Grafikbeschleunigung"]
    return ", ".join(teile)
