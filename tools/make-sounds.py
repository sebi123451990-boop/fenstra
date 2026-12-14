#!/usr/bin/env python3
"""Erzeugt das Klang-Theme „Fenstra“ (eigene, synthetisch erzeugte Klänge).

Weiche, glockenähnliche Töne; Namen nach der freedesktop-Klangspezifikation.
Aufruf: python3 tools/make-sounds.py   (benötigt numpy und ffmpeg mit libvorbis)
"""
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

ZIEL = Path(__file__).resolve().parent.parent / "system_files/usr/share/sounds/fenstra"
RATE = 48000


def hz(note: str) -> float:
    namen = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "H": 2, "B": 2}
    halbton = namen[note[0]] + (1 if "#" in note else 0)
    oktave = int(note[-1])
    return 440.0 * 2 ** ((halbton + 12 * (oktave - 4)) / 12)


def glocke(note: str, dauer: float, laut: float = 1.0, abkling: float = 3.0) -> np.ndarray:
    """Glockenähnlicher Ton: Grundton + leicht unharmonische Obertöne, weich abklingend."""
    t = np.arange(int(RATE * dauer)) / RATE
    f = hz(note)
    ton = (np.sin(2 * np.pi * f * t)
           + 0.35 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * abkling * 1.8)
           + 0.15 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * abkling * 2.6)
           + 0.06 * np.sin(2 * np.pi * f * 4.2 * t) * np.exp(-t * abkling * 4.0))
    anschlag = np.minimum(1, t / 0.006)
    return laut * ton * anschlag * np.exp(-t * abkling)


def folge(noten, abstand, dauer, **kw) -> np.ndarray:
    teile = [(i * abstand, glocke(n, dauer, **kw)) for i, n in enumerate(noten)]
    laenge = max(int(RATE * s) + len(x) for s, x in teile)
    out = np.zeros(laenge)
    for s, x in teile:
        a = int(RATE * s)
        out[a:a + len(x)] += x
    return out


def mischen(*teile) -> np.ndarray:
    """Spuren unterschiedlicher Länge übereinanderlegen."""
    out = np.zeros(max(len(x) for x in teile))
    for x in teile:
        out[:len(x)] += x
    return out


def akkord(noten, dauer, **kw) -> np.ndarray:
    return sum(glocke(n, dauer, **kw) for n in noten)


def rauschen_wisch(dauer: float) -> np.ndarray:
    """Papierkorb leeren: kurzes, gefiltertes Rauschen mit fallender Helligkeit."""
    n = int(RATE * dauer)
    rng = np.random.default_rng(5)
    x = rng.standard_normal(n)
    t = np.arange(n) / RATE
    # einfacher, zeitlich veränderlicher Tiefpass
    y = np.zeros(n)
    for i in range(1, n):
        a = 0.35 * np.exp(-t[i] * 3) + 0.03
        y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    huelle = np.minimum(1, t / 0.02) * np.exp(-t * 5)
    knistern = (rng.random(n) > 0.9993) * rng.standard_normal(n) * 3 * np.exp(-t * 4)
    return (y * 2.5 + knistern) * huelle


KLAENGE = {
    "desktop-login": lambda: mischen(folge(["C5", "E5", "G5", "C6"], 0.16, 1.8, abkling=2.2),
                                     0.5 * akkord(["C4", "G4"], 2.3, abkling=1.4)),
    "desktop-logout": lambda: folge(["G5", "E5", "C5"], 0.18, 1.4, abkling=2.4),
    "dialog-information": lambda: glocke("E6", 0.9, abkling=4.5),
    "dialog-warning": lambda: folge(["A5", "E5"], 0.14, 0.7, abkling=5),
    "dialog-error": lambda: folge(["D4", "D4"], 0.13, 0.5, abkling=8, laut=1.2),
    "bell": lambda: glocke("A5", 0.5, abkling=7),
    "message-new-instant": lambda: folge(["G6", "C7"], 0.09, 0.6, abkling=6, laut=0.8),
    "message": lambda: folge(["E6", "A6"], 0.1, 0.6, abkling=6, laut=0.8),
    "device-added": lambda: folge(["C5", "G5"], 0.1, 0.6, abkling=6),
    "device-removed": lambda: folge(["G5", "C5"], 0.1, 0.6, abkling=6),
    "complete": lambda: akkord(["C5", "E5", "G5"], 1.0, abkling=4),
    "trash-empty": lambda: rauschen_wisch(0.7),
    "battery-low": lambda: folge(["E5", "C5"], 0.2, 0.6, abkling=6),
}


def speichern(name: str, mono: np.ndarray) -> None:
    mono = mono / max(1e-9, np.max(np.abs(mono))) * 0.7          # einheitliche Lautstärke
    ende = int(RATE * 0.02)
    mono[-ende:] *= np.linspace(1, 0, ende)
    verz = int(RATE * 0.004)                                      # leichte Stereobreite
    links = mono
    rechts = np.concatenate([np.zeros(verz), mono[:-verz]]) * 0.92 + mono * 0.08
    stereo = (np.stack([links, rechts], axis=1) * 32767).astype(np.int16)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "x.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(stereo.tobytes())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "libvorbis",
                        "-q:a", "5", str(ZIEL / "stereo" / f"{name}.oga")], check=True)


def main():
    (ZIEL / "stereo").mkdir(parents=True, exist_ok=True)
    (ZIEL / "index.theme").write_text(
        "[Sound Theme]\nName=Fenstra\nComment=Klänge von Fenstra\nInherits=freedesktop\n"
        "Directories=stereo\n\n[stereo]\nOutputProfile=stereo\n", encoding="utf-8")
    for name, erzeuge in KLAENGE.items():
        speichern(name, erzeuge())
        print("Klang:", name)


if __name__ == "__main__":
    main()
