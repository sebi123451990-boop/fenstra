"""Einfache Übersetzung für die Fenstra-Fenster.

Texte stehen im Quelltext auf Deutsch. Ist die Systemsprache nicht Deutsch, wird – soweit
vorhanden – die englische Übersetzung aus /usr/share/fenstra/i18n/en.json verwendet.
Fehlende Übersetzungen bleiben deutsch (lieber deutsch als leer).

    from fenstra_i18n import t
    QLabel(t("Systemsteuerung"))
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

KATALOGE = [Path(__file__).resolve().parent.parent / "i18n", Path("/usr/share/fenstra/i18n")]


def sprache() -> str:
    """„de“ oder „en“ – nach den üblichen Umgebungsvariablen."""
    erzwungen = os.environ.get("FENSTRA_SPRACHE")
    if erzwungen:
        return erzwungen
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        wert = os.environ.get(var, "")
        if wert and wert not in ("C", "POSIX", "C.UTF-8"):
            return "de" if wert.split(":")[0].lower().startswith("de") else "en"
    return "de"


@lru_cache(maxsize=4)
def katalog(code: str) -> dict[str, str]:
    for ordner in KATALOGE:
        datei = ordner / f"{code}.json"
        if datei.is_file():
            return json.loads(datei.read_text(encoding="utf-8"))
    return {}


def t(text: str) -> str:
    if sprache() == "de":
        return text
    return katalog("en").get(text, text)
