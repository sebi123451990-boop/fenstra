"""Gemeinsame Bausteine für die Fenstra-Fenster (Qt 6).

Gestaltung angelehnt an die Systemsteuerung von Windows 7:
heller Hintergrund, grüne Kategorie-Überschriften, blaue Links.
"""
from __future__ import annotations

import shutil
import sys
from typing import Callable, Sequence

from PyQt6.QtCore import QProcess, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox, QWidget

GRUEN = "#1e7b1e"
BLAU = "#0066cc"
GRAU = "#5a5a5a"

STIL = f"""
QWidget#fenstra-seite {{ background: #ffffff; }}
QLabel[rolle="titel"] {{ font-size: 15pt; color: #1e395b; }}
QLabel[rolle="untertitel"] {{ color: {GRAU}; }}
QLabel[rolle="kategorie"] {{ font-size: 12pt; }}
QLabel[rolle="hinweis"] {{ color: {GRAU}; }}
QPushButton {{ padding: 5px 14px; }}
"""


def app(name: str, desktop_datei: str, icon: str) -> QApplication:
    a = QApplication.instance() or QApplication(sys.argv)
    a.setApplicationName(name)
    a.setApplicationDisplayName(name)
    a.setDesktopFileName(desktop_datei)
    a.setWindowIcon(QIcon.fromTheme(icon))
    a.setStyleSheet(STIL)
    return a


def starte(befehl: Sequence[str]) -> bool:
    """Programm unabhängig vom Fenster starten. Gibt False zurück, wenn es fehlt."""
    if not befehl or shutil.which(befehl[0]) is None:
        return False
    return QProcess.startDetached(befehl[0], list(befehl[1:]))[0]


def einstellungen(kcm: str) -> bool:
    """Eine Seite der KDE-Systemeinstellungen öffnen (z. B. kcm_printer_manager)."""
    return starte(["systemsettings", kcm])


class Link(QLabel):
    """Klickbarer Text im Stil eines Windows-Systemsteuerungs-Links."""

    def __init__(self, text: str, aktion: Callable[[], object], farbe: str = BLAU,
                 rolle: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.klartext = text
        self.aktion = aktion
        self.setText(f'<a href="#" style="color:{farbe}; text-decoration:none">{text}</a>')
        self.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                     | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.linkActivated.connect(lambda _: self.ausfuehren())
        if rolle:
            self.setProperty("rolle", rolle)

    def ausfuehren(self) -> None:
        ergebnis = self.aktion()
        if ergebnis is False:
            QMessageBox.information(self.window(), "Nicht verfügbar",
                                    f"„{self.klartext}“ ist auf diesem Computer nicht installiert.")
