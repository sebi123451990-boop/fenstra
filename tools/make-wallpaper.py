#!/usr/bin/env python3
"""Erzeugt die vier Standard-Hintergrundbilder von Fenstra (eigene Gestaltung).

  Klassik  – blaue Lichtbänder (Standard)
  Nacht    – Sternenhimmel mit Polarlicht
  Morgen   – Morgendämmerung mit Lichtstrahlen
  Wald     – Hügelketten im Nebel

Aufruf: python3 tools/make-wallpaper.py   (benötigt: pip install cairocffi; Schrift Poppins)
"""

import json
import math
import random
from pathlib import Path

import cairocffi as cairo

ROOT = Path(__file__).resolve().parent.parent / "system_files/usr/share/wallpapers"
BW, BH = 2560, 1440                       # Entwurfsgröße; andere Größen werden skaliert
SIZES = [(1920, 1080), (2560, 1440), (3840, 2160)]
FONT_BOLD = ("Poppins", cairo.FONT_WEIGHT_BOLD)
FONT_LIGHT = ("Poppins Light", cairo.FONT_WEIGHT_NORMAL)


# --------------------------------------------------------------------------- #
# Bausteine
# --------------------------------------------------------------------------- #

def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def linear(ctx, x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for pos, col, *a in stops:
        g.add_color_stop_rgba(pos, *rgb(col), a[0] if a else 1)
    ctx.set_source(g)
    ctx.paint()


def glow_spot(ctx, x, y, r, col, alpha):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *rgb(col), alpha)
    g.add_color_stop_rgba(1, *rgb(col), 0)
    ctx.set_source(g)
    ctx.paint()


def ribbon(ctx, pts, col, width, strength=1.0, layers=48):
    """Weich leuchtendes Band: außen breit und blass, innen schmal und hell."""
    r, g, b = rgb(col)
    k = 14 / layers * strength
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(layers):
        t = i / (layers - 1)
        ctx.set_line_width(width * (1.0 - 0.93 * t))
        ctx.set_source_rgba(r, g, b, k * (0.025 + 0.11 * t * t))
        ctx.move_to(*pts[0])
        for j in range(1, len(pts), 3):
            ctx.curve_to(*pts[j], *pts[j + 1], *pts[j + 2])
        ctx.stroke()


def bokeh(ctx, rnd, n, y_min, col, a_max, r_max):
    for _ in range(n):
        x, y = rnd.uniform(0, BW), rnd.uniform(y_min, BH)
        r = rnd.uniform(4, r_max)
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, *rgb(col), rnd.uniform(0.04, a_max))
        g.add_color_stop_rgba(1, *rgb(col), 0)
        ctx.set_source(g)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()


def vignette(ctx, col="#000814", alpha=0.45):
    g = cairo.RadialGradient(BW / 2, BH / 2, BH * 0.45, BW / 2, BH / 2, BW * 0.72)
    g.add_color_stop_rgba(0, *rgb(col), 0)
    g.add_color_stop_rgba(1, *rgb(col), alpha)
    ctx.set_source(g)
    ctx.paint()


def star_path(ctx, cx, cy, r):
    """Kompass-Stern (wie im Start-Knopf): vier lange, vier kurze Zacken."""
    inner = r * 0.28
    ctx.move_to(cx, cy - r)
    for k in range(1, 8):
        ang = -math.pi / 2 + k * math.pi / 4
        rad = r if k % 2 == 0 else inner
        ctx.line_to(cx + rad * math.cos(ang), cy + rad * math.sin(ang))
    ctx.close_path()


def wordmark(ctx, x, y, size, col, anchor="center", glow=None, alpha=1.0):
    """„✦ Fenstra OS“ – Stern + fettes „Fenstra“ + dünnes „OS“.
    (x, y) = Grundlinie; anchor: left | center | right."""
    ctx.save()
    ctx.select_font_face(FONT_BOLD[0], cairo.FONT_SLANT_NORMAL, FONT_BOLD[1])
    ctx.set_font_size(size)
    w_name = ctx.text_extents("Fenstra")[4]
    ctx.select_font_face(FONT_LIGHT[0], cairo.FONT_SLANT_NORMAL, FONT_LIGHT[1])
    w_os = ctx.text_extents("OS")[4]
    star_r = size * 0.42
    gap1, gap2 = size * 0.30, size * 0.22
    total = 2 * star_r + gap1 + w_name + gap2 + w_os
    x0 = {"left": x, "center": x - total / 2, "right": x - total}[anchor]
    cy = y - size * 0.36

    def zeichnen():
        star_path(ctx, x0 + star_r, cy, star_r)
        ctx.fill()
        ctx.select_font_face(FONT_BOLD[0], cairo.FONT_SLANT_NORMAL, FONT_BOLD[1])
        ctx.move_to(x0 + 2 * star_r + gap1, y)
        ctx.show_text("Fenstra")
        ctx.select_font_face(FONT_LIGHT[0], cairo.FONT_SLANT_NORMAL, FONT_LIGHT[1])
        ctx.move_to(x0 + 2 * star_r + gap1 + w_name + gap2, y)
        ctx.show_text("OS")

    if glow:   # weicher Schein hinter dem Schriftzug
        glow_col, glow_a = glow
        for i in range(10):
            ctx.save()
            ctx.set_source_rgba(*rgb(glow_col), glow_a / 10)
            ctx.translate(0, 0)
            ctx.new_path()
            star_path(ctx, x0 + star_r, cy, star_r * (1 + 0.06 * i))
            ctx.fill()
            ctx.restore()
        glow_spot_local = cairo.RadialGradient(x0 + total / 2, cy, 0, x0 + total / 2, cy, total * 0.7)
        glow_spot_local.add_color_stop_rgba(0, *rgb(glow_col), glow_a * 0.6)
        glow_spot_local.add_color_stop_rgba(1, *rgb(glow_col), 0)
        ctx.set_source(glow_spot_local)
        ctx.paint()

    ctx.set_source_rgba(*rgb(col), alpha)
    zeichnen()
    ctx.restore()


# --------------------------------------------------------------------------- #
# Motive (Koordinaten im Entwurfsraster 2560 × 1440)
# --------------------------------------------------------------------------- #

def klassik(ctx):
    rnd = random.Random(7)
    g = cairo.RadialGradient(BW * 0.42, BH * 0.55, 50, BW * 0.5, BH * 0.5, BW * 0.75)
    g.add_color_stop_rgb(0.0, 0.16, 0.55, 0.88)
    g.add_color_stop_rgb(0.45, 0.05, 0.30, 0.62)
    g.add_color_stop_rgb(1.0, 0.01, 0.10, 0.27)
    ctx.set_source(g)
    ctx.paint()
    glow_spot(ctx, BW * 0.25, BH * 0.8, BW * 0.45, "#73d9ff", 0.35)
    for pts, col, w in [
        ([(-100, 1150), (500, 900), (1100, 1250), (1600, 950), (2000, 700), (2300, 800), (2700, 500)], "#bfeeff", 260),
        ([(-100, 1300), (600, 1050), (1200, 1350), (1700, 1080), (2100, 860), (2400, 950), (2700, 700)], "#8cd9ff", 180),
        ([(-100, 980), (400, 820), (900, 1050), (1500, 820), (1900, 620), (2350, 700), (2700, 380)], "#ffffff", 110),
        ([(-100, 1420), (700, 1250), (1300, 1440), (1800, 1250), (2200, 1100), (2450, 1150), (2700, 950)], "#66bfff", 220),
    ]:
        ribbon(ctx, pts, col, w)
    bokeh(ctx, rnd, 60, BH * 0.25, "#d9f2ff", 0.22, 28)
    vignette(ctx, "#000514", 0.45)
    wordmark(ctx, BW * 0.5, BH * 0.43, 120, "#ffffff", "center", glow=("#9fdcff", 0.25), alpha=0.95)


def nacht(ctx):
    rnd = random.Random(21)
    linear(ctx, 0, 0, 0, BH, [(0, "#01030a"), (0.55, "#061633"), (1, "#0b2a52")])
    # Sterne
    for _ in range(900):
        x, y = rnd.uniform(0, BW), rnd.uniform(0, BH * 0.85)
        r = rnd.choice([0.6, 0.8, 1.0, 1.2, 1.6, 2.2])
        ctx.set_source_rgba(1, 1, 1, rnd.uniform(0.25, 0.95) * (1 - y / BH * 0.6))
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
    # Polarlicht
    for pts, col, w, s in [
        ([(-200, 700), (500, 350), (1100, 650), (1500, 420), (1900, 200), (2300, 420), (2800, 250)], "#2de0b0", 420, 1.2),
        ([(-200, 820), (600, 520), (1200, 760), (1600, 560), (2000, 380), (2400, 560), (2800, 420)], "#3fa9ff", 300, 1.0),
        ([(-200, 600), (400, 300), (1000, 520), (1400, 260), (1800, 120), (2300, 300), (2800, 120)], "#a66bff", 260, 0.7),
    ]:
        ribbon(ctx, pts, col, w, s)
    # Horizont-Schein und dunkle Hügel
    glow_spot(ctx, BW * 0.5, BH * 1.05, BW * 0.6, "#1d5fa8", 0.5)
    ctx.set_source_rgb(*rgb("#020812"))
    ctx.move_to(0, BH)
    for x in range(0, BW + 41, 40):
        y = BH * 0.86 + 40 * math.sin(x / 310) + 25 * math.sin(x / 97 + 1.3)
        ctx.line_to(x, y)
    ctx.line_to(BW, BH)
    ctx.close_path()
    ctx.fill()
    vignette(ctx, "#000000", 0.4)
    wordmark(ctx, BW - 170, BH * 0.80, 84, "#e8f6ff", "right", glow=("#2de0b0", 0.18), alpha=0.92)


def morgen(ctx):
    rnd = random.Random(3)
    linear(ctx, 0, 0, 0, BH, [(0, "#7fb8ec"), (0.45, "#b9d8f2"), (0.75, "#f6d7c3"), (1, "#f9c59d")])
    # Sonne links unten
    glow_spot(ctx, BW * 0.18, BH * 0.92, BW * 0.55, "#fff1d6", 0.85)
    glow_spot(ctx, BW * 0.18, BH * 0.92, BW * 0.12, "#ffffff", 0.9)
    # Lichtstrahlen
    ctx.save()
    for i in range(14):
        ang = math.radians(-78 + i * 6.5 + rnd.uniform(-1.5, 1.5))
        spread = math.radians(rnd.uniform(1.2, 2.6))
        L = BW * 1.6
        sx, sy = BW * 0.18, BH * 0.92
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, L * 0.7)
        g.add_color_stop_rgba(0, 1, 1, 1, rnd.uniform(0.10, 0.22))
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g)
        ctx.move_to(sx, sy)
        ctx.line_to(sx + L * math.cos(ang - spread), sy + L * math.sin(ang - spread))
        ctx.line_to(sx + L * math.cos(ang + spread), sy + L * math.sin(ang + spread))
        ctx.close_path()
        ctx.fill()
    ctx.restore()
    # Weiche Wolkenbänder
    for pts, col, w, s in [
        ([(-100, 980), (600, 900), (1200, 1040), (1800, 930), (2200, 880), (2500, 960), (2700, 900)], "#ffffff", 220, 1.3),
        ([(-100, 1180), (700, 1100), (1300, 1220), (1900, 1120), (2200, 1080), (2500, 1140), (2700, 1100)], "#ffe9d6", 260, 1.2),
    ]:
        ribbon(ctx, pts, col, w, s)
    bokeh(ctx, rnd, 40, BH * 0.4, "#ffffff", 0.25, 24)
    vignette(ctx, "#2a3a55", 0.18)
    wordmark(ctx, BW * 0.62, BH * 0.40, 112, "#16365c", "center", glow=("#ffffff", 0.35), alpha=0.9)


def wald(ctx):
    rnd = random.Random(11)
    linear(ctx, 0, 0, 0, BH, [(0, "#cfe9e1"), (0.5, "#e3f1e6"), (1, "#f2f6ea")])
    glow_spot(ctx, BW * 0.72, BH * 0.30, BW * 0.35, "#fffbe6", 0.7)
    # Hügelketten von hinten nach vorne: heller und blasser hinten (Luftperspektive)
    schichten = [
        ("#a9cfc4", 0.48, 70, 0.0017, 0.0061),
        ("#86b8ab", 0.58, 80, 0.0021, 0.0083),
        ("#5f9a8b", 0.68, 85, 0.0026, 0.0101),
        ("#3d7a6c", 0.78, 90, 0.0031, 0.0124),
        ("#1f5649", 0.88, 80, 0.0037, 0.0151),
    ]
    for i, (col, base, amp, f1, f2) in enumerate(schichten):
        ph1, ph2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
        ctx.set_source_rgb(*rgb(col))
        ctx.move_to(0, BH)
        for x in range(0, BW + 21, 20):
            y = BH * base - amp * math.sin(x * f1 + ph1) - amp * 0.45 * math.sin(x * f2 + ph2)
            # angedeutete Baumspitzen auf den vorderen Ketten
            if i >= 2:
                y -= (i - 1) * 6 * abs(math.sin(x * 0.11 + ph2))
            ctx.line_to(x, y)
        ctx.line_to(BW, BH)
        ctx.close_path()
        ctx.fill()
        # Nebel zwischen den Ketten (nicht vor der vordersten Kette)
        if i == len(schichten) - 1:
            continue
        g = cairo.LinearGradient(0, BH * (base - 0.02), 0, BH * (base + 0.12))
        g.add_color_stop_rgba(0, 1, 1, 1, 0)
        g.add_color_stop_rgba(0.5, 1, 1, 1, 0.28)
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g)
        ctx.paint()
    vignette(ctx, "#0b2a24", 0.22)
    wordmark(ctx, BW - 190, BH * 0.22, 96, "#1f5649", "right", glow=("#ffffff", 0.35), alpha=0.92)


MOTIVE = {
    "FenstraKlassik": ("Fenstra Klassik", klassik),
    "FenstraNacht": ("Fenstra Nacht", nacht),
    "FenstraMorgen": ("Fenstra Morgen", morgen),
    "FenstraWald": ("Fenstra Wald", wald),
}


def main():
    for paket, (name, zeichne) in MOTIVE.items():
        ziel = ROOT / paket / "contents/images"
        ziel.mkdir(parents=True, exist_ok=True)
        for w, h in SIZES:
            surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
            ctx = cairo.Context(surf)
            ctx.scale(w / BW, h / BH)
            zeichne(ctx)
            surf.write_to_png(str(ziel / f"{w}x{h}.png"))
        meta = {"KPlugin": {"Authors": [{"Name": "Fenstra"}], "Id": paket,
                            "License": "CC-BY-SA-4.0", "Name": name}}
        (ROOT / paket / "metadata.json").write_text(json.dumps(meta, indent=4, ensure_ascii=False) + "\n")
        print("fertig:", name)


if __name__ == "__main__":
    main()
