"""Tests: Grafikkarten-Erkennung für die automatische Wahl der Fenstra-Variante beim Installieren."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parent.parent / "system_files/usr/libexec/fenstra/grafik-erkennen"


def geraete(*liste):
    tmp = tempfile.TemporaryDirectory()
    for i, (hersteller, klasse) in enumerate(liste):
        d = Path(tmp.name) / f"0000:0{i}:00.0"
        d.mkdir()
        (d / "vendor").write_text(hersteller + "\n")
        (d / "class").write_text(klasse + "\n")
    return tmp


def erkennen(tmp):
    return subprocess.run(["bash", str(SKRIPT)], capture_output=True, text=True,
                          env=dict(os.environ, FENSTRA_PCI=tmp.name)).stdout.strip()


class TestGrafik(unittest.TestCase):
    def test_nvidia(self):
        tmp = geraete(("0x8086", "0x060000"), ("0x10de", "0x030000"))
        self.assertEqual(erkennen(tmp), "nvidia")
        tmp.cleanup()

    def test_laptop_mit_zwei_grafikchips(self):
        tmp = geraete(("0x8086", "0x030000"), ("0x10de", "0x030200"))   # Intel + NVIDIA (3D-Controller)
        self.assertEqual(erkennen(tmp), "nvidia")
        tmp.cleanup()

    def test_nvidia_audio_zaehlt_nicht(self):
        tmp = geraete(("0x1002", "0x030000"), ("0x10de", "0x040300"))   # AMD-Grafik + NVIDIA-Soundchip
        self.assertEqual(erkennen(tmp), "standard")
        tmp.cleanup()

    def test_ohne_geraete(self):
        tmp = geraete()
        self.assertEqual(erkennen(tmp), "standard")
        tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
