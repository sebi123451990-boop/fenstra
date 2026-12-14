#!/usr/bin/env python3
"""Erzeugt den Startbildschirm (Plymouth) mit Fenstra-Logo.

Aufruf: python3 tools/make-branding.py   (benötigt cairocffi und die Schrift Poppins)
"""
import math
from pathlib import Path

import cairocffi as cairo

ZIEL = Path(__file__).resolve().parent.parent / "system_files/usr/share/plymouth/themes/fenstra"


def stern(ctx, cx, cy, r):
    inner = r * 0.28
    ctx.move_to(cx, cy - r)
    for k in range(1, 8):
        ang = -math.pi / 2 + k * math.pi / 4
        rad = r if k % 2 == 0 else inner
        ctx.line_to(cx + rad * math.cos(ang), cy + rad * math.sin(ang))
    ctx.close_path()


def wasserzeichen():
    w, h = 720, 290
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    # Leuchtender Stern über dem Schriftzug
    cx, cy, r = w / 2, 96, 46
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, r * 1.8)
    g.add_color_stop_rgba(0, 0.55, 0.85, 1, 0.45)
    g.add_color_stop_rgba(1, 0.55, 0.85, 1, 0)
    c.set_source(g)
    c.arc(cx, cy, r * 1.8, 0, 2 * math.pi)
    c.fill()
    c.set_source_rgb(1, 1, 1)
    stern(c, cx, cy, r)
    c.fill()
    # Schriftzug „Fenstra“
    c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(78)
    ext = c.text_extents("Fenstra")
    c.move_to((w - ext[4]) / 2, 262)
    c.set_source_rgba(1, 1, 1, 0.95)
    c.show_text("Fenstra")
    s.write_to_png(str(ZIEL / "watermark.png"))


THEME = """[Plymouth Theme]
Name=Fenstra
Description=Startbildschirm von Fenstra
ModuleName=two-step

[two-step]
Font=Poppins 12
TitleFont=Poppins Light 26
ImageDir=/usr/share/plymouth/themes/fenstra
DialogHorizontalAlignment=.5
DialogVerticalAlignment=.6
TitleHorizontalAlignment=.5
TitleVerticalAlignment=.3
HorizontalAlignment=.5
VerticalAlignment=.72
WatermarkHorizontalAlignment=.5
WatermarkVerticalAlignment=.42
Transition=none
TransitionDuration=0.0
BackgroundStartColor=0x0b3d78
BackgroundEndColor=0x031630
ProgressBarBackgroundColor=0x0b2a52
ProgressBarForegroundColor=0x8cd9ff
MessageBelowAnimation=true

[boot-up]
UseEndAnimation=false

[shutdown]
UseEndAnimation=false

[reboot]
UseEndAnimation=false
"""


def main():
    ZIEL.mkdir(parents=True, exist_ok=True)
    wasserzeichen()
    (ZIEL / "fenstra.plymouth").write_text(THEME, encoding="utf-8")
    print("Startbildschirm geschrieben nach", ZIEL)


if __name__ == "__main__":
    main()
