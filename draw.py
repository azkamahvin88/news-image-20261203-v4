#!/usr/bin/env python3
"""Thursday 3 December 2026 - The World on One Day (v4, reworked).

Draws a one-page newspaper front page, 1024x1024, entirely in code with PIL.
32 stories from Thursday 3 December 2026, 12 regions, 14 drawn scenes
(3 heroes + 11 medium), a UTC timeline strip, a 6-number strip, a
"TONIGHT STILL TO COME" box, a world map with 13 numbered pins, an ALSO list
of 18 more stories, and an "EARLIER NEWS, NOT SHOWN AS DEC 3" footer strip.

Style (rework, user order 3 Dec 17:44 WIB): REALISTIC, not flat illustration —
gradient skies/water/ground, soft glows, shading, deterministic surface
texture, depth. All 14 scenes + the map (dot-grid, not blobs) use it.
Rework fixes vs the first v4: the four column buildings are now four
different architectures (Seoul glass tower, KL Petronas silhouette, Fort Hood
military gate, new Indian parliament triangular facade) and the map is a
dot-grid plotted through the same projection as the pins.

Layout (1024x1024, margins 14):
  masthead 0-88 | timeline 88-114 | heroes 118-318 | medium rows
  324-488 / 494-658 / 664-828 | numbers 834-868 | map+ALSO 874-972 |
  footer 976-996 | disclaimer 998-1010.

Run:  python3 draw.py [out/entry.png]   (default: entry.png next to this file)
Deterministic: fixed palette, fixed geometry, no clock, no random, no network.
"""

import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
MX = 14  # side margin

# --- palette: navy + cream + red, disciplined like the round's winners ---
NAVY = (13, 32, 68)
NAVY2 = (24, 48, 96)
NAVY3 = (36, 64, 122)
PAPER = (246, 238, 210)
PANEL = (255, 255, 255)
BORDER = (198, 186, 164)
INK = (22, 22, 22)
GREY = (112, 108, 100)
RED = (178, 34, 34)
RED2 = (205, 52, 40)
GOLD = (214, 178, 60)
WHITE = (255, 255, 255)
SKY = (168, 196, 222)
SKY_NIGHT = (38, 54, 88)
GROUND = (96, 82, 62)
GREEN = (34, 120, 60)
ORANGE = (232, 120, 30)
YELLOW = (240, 200, 60)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


SERIF_B = lambda s: font("DejaVuSerif-Bold.ttf", s)   # masthead title
SERIF = lambda s: font("DejaVuSerif.ttf", s)
SANS = lambda s: font("DejaVuSans.ttf", s)
SANS_B = lambda s: font("DejaVuSans-Bold.ttf", s)


def wrap(d, text, fnt, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_lines(d, text, fnt, max_w, max_lines):
    """Wrap text, then cut to max_lines with an ellipsis on the last line."""
    lines = wrap(d, text, fnt, max_w)[:max_lines]
    while lines and d.textlength(lines[-1] + " ...", font=fnt) > max_w and len(lines[-1]) > 3:
        lines[-1] = lines[-1][:-1]
    if len(wrap(d, text, fnt, max_w)) > max_lines and lines:
        lines[-1] = lines[-1].rstrip() + " ..."
    return lines


def text_block(d, x, y, lines, fnt, fill, leading):
    for i, line in enumerate(lines):
        d.text((x, y + i * leading), line, font=fnt, fill=fill)


def chip(d, x_right, y, label, fnt, fill=RED, fg=WHITE, pad_x=7, pad_y=4):
    """Small number chip, right-aligned at x_right so it never overflows
    the panel. Sits in the top-right corner of a scene."""
    tw = d.textlength(label, font=fnt)
    bw, bh = int(tw) + 2 * pad_x, fnt.size + 2 * pad_y
    d.rectangle([x_right - bw, y, x_right, y + bh], fill=fill)
    d.text((x_right - bw + pad_x, y + pad_y - 1), label, font=fnt, fill=fg)
    return bw


def badge(d, x_right, y, label):
    """HOW SURE badge, right-aligned at the source line."""
    fnt = SANS_B(8)
    tw = d.textlength(label, font=fnt)
    fill = {"CONFIRMED": (24, 110, 60), "OFFICIAL": NAVY2, "REPORTED": (150, 110, 20),
            "CLAIM": (160, 40, 30), "FORECAST": (90, 60, 140),
            "OFFICIAL DATA": NAVY2}.get(label, GREY)
    d.rectangle([x_right - tw - 10, y, x_right, y + 13], fill=fill)
    d.text((x_right - tw - 5, y + 2), label, font=fnt, fill=WHITE)


def num_circle(d, cx, cy, n, r=11):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
    fnt = SANS_B(13 if r >= 11 else 11)
    tw = d.textlength(str(n), font=fnt)
    d.text((cx - tw / 2, cy - fnt.size / 2 - 1), str(n), font=fnt, fill=WHITE)


def ground(d, box, colour=GROUND):
    """A solid ground strip at the bottom of a scene box."""
    x0, y0, x1, y1 = box
    d.rectangle([x0, y1 - 12, x1, y1], fill=colour)


def windows(d, x0, y0, cols, rows, cw, ch, gap, lit=(250, 210, 90), dark=(52, 66, 92)):
    """A grid of lit/unlit windows on a building face."""
    for r in range(rows):
        for c in range(cols):
            x = x0 + c * (cw + gap)
            y = y0 + r * (ch + gap)
            col = lit if (r * cols + c) % 3 else dark
            d.rectangle([x, y, x + cw, y + ch], fill=col)


# ---------------------------------------------------------------- realism
# Photo-like treatment within PIL: smooth gradients, soft glows, deterministic
# surface texture. No flat solid skies/water/ground in any scene.

def lerp(a, b, t):
    """Blend two RGB colours; t=0 -> a, t=1 -> b."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(d, box, top, bottom):
    """Vertical gradient fill, deterministic."""
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for yy in range(y0, y1):
        d.line([(x0, yy), (x1, yy)], fill=lerp(top, bottom, (yy - y0) / h))


def hgrad(d, box, left, right):
    """Horizontal gradient fill, deterministic."""
    x0, y0, x1, y1 = box
    w = max(1, x1 - x0)
    for xx in range(x0, x1):
        d.line([(xx, y0), (xx, y1)], fill=lerp(left, right, (xx - x0) / w))


def soft_disc(d, cx, cy, rx, ry, colour, bg, steps=9, strength=0.6):
    """A soft radial glow: layered ellipses fading into bg.
    Draw largest (faintest) first, smallest (strongest) last."""
    for i in range(steps, 0, -1):
        t = i / steps
        d.ellipse([cx - rx * t, cy - ry * t, cx + rx * t, cy + ry * t],
                  fill=lerp(bg, colour, t * strength))


def speckle(d, box, n, seed, cols, size=1):
    """Deterministic surface texture: n speckles inside box."""
    r = random.Random(seed)
    x0, y0, x1, y1 = box
    for _ in range(n):
        x = r.randint(x0, x1)
        y = r.randint(y0, y1)
        d.rectangle([x, y, x + size - 1, y + size - 1], fill=r.choice(cols))


def ground_grad(d, box, top, bottom, seed):
    """Ground: vertical gradient + deterministic speckle texture."""
    vgrad(d, box, top, bottom)
    speckle(d, box, 26, seed, [lerp(top, bottom, 0.5), bottom, top])


# ---------------------------------------------------------------- scenes
# Every scene fills its box, has a ground line, and leaves the top-right
# corner free for the number chip. No floating subjects, no empty sky.

def scene_kyiv(d, box):
    """Hero 1: Kyiv opera house at night, drones overhead, smoke columns,
    low orange glow on the street. The blast is a glow, never a wheel.
    Realistic: gradient night sky, moon glow, facade shading, soft smoke."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (14, 20, 44), (56, 68, 108))
    # moon + glow on the LEFT (the chip owns the top-right corner)
    soft_disc(d, x0 + 25, y0 + 17, 26, 26, (235, 228, 190), (30, 40, 70), strength=0.5)
    d.ellipse([x0 + 16, y0 + 8, x0 + 34, y0 + 26], fill=(235, 228, 190))
    for sx, sy in [(30, 14), (70, 26), (120, 10), (200, 22), (250, 12)]:
        d.ellipse([x0 + sx, y0 + sy, x0 + sx + 3, y0 + sy + 3], fill=WHITE)
    # drones: small dark shapes with a red light
    for dx, dy in [(60, 34), (150, 22), (230, 40)]:
        d.polygon([(x0 + dx, y0 + dy), (x0 + dx + 14, y0 + dy + 4),
                   (x0 + dx, y0 + dy + 8)], fill=(18, 18, 24))
        d.ellipse([x0 + dx + 5, y0 + dy + 2, x0 + dx + 9, y0 + dy + 6], fill=RED2)
    # opera house: cream facade with vertical gradient + shaded right edge
    hx, hw = x0 + 26, 190
    vgrad(d, (hx, y0 + 52, hx + hw, y1 - 12), (238, 228, 198), (208, 192, 152))
    d.rectangle([hx + hw - 16, y0 + 52, hx + hw, y1 - 12], fill=(188, 172, 132))
    d.polygon([(hx - 8, y0 + 52), (hx + hw + 8, y0 + 52), (hx + hw // 2, y0 + 30)],
              fill=(214, 198, 158))
    for cx in range(hx + 14, hx + hw - 10, 30):
        d.rectangle([cx, y0 + 62, cx + 10, y1 - 12], fill=(206, 188, 146))
        d.rectangle([cx + 7, y0 + 62, cx + 10, y1 - 12], fill=(178, 160, 120))
    windows(d, hx + 52, y0 + 62, 4, 2, 12, 12, 8)
    d.rectangle([hx + 82, y1 - 34, hx + 122, y1 - 12], fill=(90, 62, 40))
    # smoke columns: soft layered puffs rising from the right block
    for sx, sy, sr in [(x1 - 78, y0 + 46, 16), (x1 - 58, y0 + 30, 20), (x1 - 92, y0 + 62, 12)]:
        soft_disc(d, sx, sy, sr, sr, (130, 130, 138), (40, 52, 84), steps=7, strength=0.55)
    # low orange glow on the street + small flame tongues
    soft_disc(d, x1 - 65, y1 - 18, 52, 16, ORANGE, (60, 60, 70), steps=8, strength=0.7)
    d.ellipse([x1 - 110, y1 - 30, x1 - 20, y1 - 8], fill=ORANGE)
    d.ellipse([x1 - 96, y1 - 26, x1 - 34, y1 - 12], fill=YELLOW)
    d.polygon([(x1 - 84, y1 - 12), (x1 - 74, y1 - 30), (x1 - 64, y1 - 12)], fill=ORANGE)
    d.polygon([(x1 - 58, y1 - 12), (x1 - 50, y1 - 26), (x1 - 42, y1 - 12)], fill=RED2)
    ground_grad(d, (x0, y1 - 12, x1, y1), (96, 82, 62), (58, 48, 38), 11)


def scene_train(d, box):
    """Hero 2: green armoured train on rails, Beijing hall, red carpet block.
    Realistic: gradient sky, shaded mountains, train with highlight + shadow."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (172, 202, 226), (236, 224, 192))
    # mountains behind, two-tone with pale snow light
    d.polygon([(x0, y0 + 62), (x0 + 70, y0 + 18), (x0 + 140, y0 + 62)], fill=(140, 168, 150))
    d.polygon([(x0 + 58, y0 + 28), (x0 + 70, y0 + 18), (x0 + 82, y0 + 28)], fill=(232, 236, 240))
    d.polygon([(x0 + 110, y0 + 62), (x0 + 190, y0 + 10), (x0 + 270, y0 + 62)], fill=(120, 152, 132))
    d.polygon([(x0 + 178, y0 + 20), (x0 + 190, y0 + 10), (x0 + 202, y0 + 20)], fill=(232, 236, 240))
    # Beijing hall with red roof, right side; facade gradient + shaded edge
    bx = x1 - 108
    vgrad(d, (bx, y0 + 44, x1 - 14, y1 - 12), (232, 220, 186), (206, 190, 150))
    d.polygon([(bx - 8, y0 + 44), (x1 - 6, y0 + 44), (x1 - 60, y0 + 26)], fill=RED)
    d.polygon([(bx - 8, y0 + 44), (x1 - 6, y0 + 44), (x1 - 60, y0 + 26)], fill=RED)
    for cx in range(bx + 12, x1 - 22, 22):
        d.rectangle([cx, y0 + 56, cx + 8, y1 - 12], fill=(198, 180, 140))
    # red carpet: solid block along the bottom right, darker at the edge
    vgrad(d, (x0 + 150, y1 - 26, x1 - 14, y1 - 12), (198, 44, 44), (150, 28, 28))
    # flags
    for fx in (x0 + 170, x0 + 250):
        d.rectangle([fx, y0 + 52, fx + 3, y1 - 26], fill=(90, 70, 50))
        d.polygon([(fx + 3, y0 + 52), (fx + 26, y0 + 58), (fx + 3, y0 + 64)], fill=RED)
    # the train: green cars on rails, sitting ON the ground; gradient + shine
    ty = y1 - 52
    for i in range(3):
        cx = x0 + 12 + i * 78
        vgrad(d, (cx, ty, cx + 72, ty + 26), (52, 128, 80), (26, 84, 46))
        d.rectangle([cx, ty, cx + 72, ty + 6], fill=(24, 84, 46))
        d.line([(cx, ty + 2), (cx + 72, ty + 2)], fill=(140, 200, 150), width=1)
        for wx in range(cx + 8, cx + 66, 16):
            d.rectangle([wx, ty + 9, wx + 10, ty + 19], fill=(250, 230, 140))
            d.rectangle([wx, ty + 9, wx + 4, ty + 19], fill=(255, 246, 190))
    # rails + sleepers + wheels
    d.rectangle([x0 + 6, ty + 30, x1 - 8, ty + 33], fill=(70, 70, 78))
    d.line([(x0 + 6, ty + 30), (x1 - 8, ty + 30)], fill=(150, 150, 160), width=1)
    for sx in range(x0 + 10, x1 - 10, 18):
        d.rectangle([sx, ty + 28, sx + 8, ty + 36], fill=(52, 52, 58))
    for wx in range(x0 + 26, x1 - 20, 52):
        d.ellipse([wx, ty + 24, wx + 10, ty + 34], fill=(30, 30, 34))
    # soft shadow under the train
    soft_disc(d, x0 + 130, ty + 40, 120, 6, (40, 40, 44), (96, 82, 62), steps=6, strength=0.5)
    ground_grad(d, (x0, y1 - 12, x1, y1), (96, 82, 62), (60, 50, 40), 12)


def scene_chart(d, box):
    """Hero 3: November temperature bar chart. A data-viz hero, like #1's.
    Realistic: gradient backdrop, faint grid, shaded bars, glowing 2C line."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (14, 22, 48), (26, 42, 88))
    # faint horizontal grid lines
    for gy in range(y0 + 24, y1 - 18, 18):
        d.line([(x0 + 44, gy), (x1 - 30, gy)], fill=(52, 66, 110), width=1)
    # y labels
    for lab, ly in [("2°C", 0.22), ("1.5°C", 0.48), ("1°C", 0.74)]:
        yy = y0 + int((y1 - y0 - 26) * ly) + 8
        d.text((x0 + 8, yy - 6), lab, font=SANS(9), fill=(170, 180, 205))
    # dashed red line at 2C + soft glow behind it
    y2 = y0 + int((y1 - y0 - 26) * 0.22) + 14
    soft_disc(d, (x0 + x1) // 2, y2, 130, 8, RED2, (20, 32, 66), steps=6, strength=0.45)
    for dx in range(x0 + 44, x1 - 12, 12):
        d.rectangle([dx, y2, dx + 7, y2 + 2], fill=RED2)
    # bars rising left to right; gradient bars, last bar red and tallest
    base = y1 - 18
    n = 13
    bw = (x1 - x0 - 60) // n
    for i in range(n):
        h = 14 + int(i * i * 0.55)
        bx = x0 + 46 + i * bw
        if i == n - 1:
            vgrad(d, (bx, base - h, bx + bw - 3, base), (232, 80, 60), (170, 30, 30))
        elif i >= 9:
            vgrad(d, (bx, base - h, bx + bw - 3, base), (226, 180, 80), (180, 130, 50))
        else:
            vgrad(d, (bx, base - h, bx + bw - 3, base), (170, 176, 130), (120, 128, 90))
        d.line([(bx, base - h), (bx + bw - 3, base - h)], fill=(255, 240, 200), width=1)
    d.text((x0 + 8, base + 2), "monthly temperature vs pre-industrial",
           font=SANS(8), fill=(170, 180, 205))
    # thermometer at right, glass tube with gradient mercury
    tx = x1 - 26
    d.rectangle([tx, y0 + 26, tx + 12, y1 - 30], fill=WHITE, outline=NAVY)
    vgrad(d, (tx + 3, y0 + 40, tx + 9, y1 - 34), (240, 90, 70), (190, 30, 30))
    d.ellipse([tx - 5, y1 - 42, tx + 17, y1 - 20], fill=RED)
    d.ellipse([tx - 2, y1 - 38, tx + 6, y1 - 28], fill=(240, 110, 90))


def scene_court_kr(d, box):
    """Panel 4: Seoul — modern glass tower behind a low courthouse base,
    Korean flag, gavel. REWORK: no longer a column building; the tower is
    the subject, so it cannot be confused with panels 11/12/14."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (164, 196, 226), (228, 234, 240))
    # soft sun glow upper right
    soft_disc(d, x1 - 30, y0 + 14, 24, 16, (255, 244, 200), (190, 212, 232), steps=7, strength=0.5)
    # glass tower: tapered slab, steel-blue gradient, lit window grid
    tx0, tx1 = x0 + 96, x0 + 168
    d.polygon([(tx0, y1 - 12), (tx0 + 8, y0 + 8), (tx1 - 8, y0 + 8), (tx1, y1 - 12)],
              fill=(96, 138, 186))
    vgrad(d, (tx0 + 2, y0 + 10, tx1 - 2, y1 - 12), (140, 180, 216), (66, 104, 152))
    # sky reflection: pale diagonal band across the glass
    d.polygon([(tx0 + 10, y0 + 40), (tx0 + 34, y0 + 12), (tx0 + 52, y0 + 12),
               (tx0 + 28, y0 + 40)], fill=(170, 200, 228))
    for wy in range(y0 + 16, y1 - 18, 9):
        for wx in range(tx0 + 8, tx1 - 8, 10):
            if (wx + wy) % 3 == 0:
                d.rectangle([wx, wy, wx + 5, wy + 4], fill=(220, 232, 244))
    # antenna spire
    d.rectangle([(tx0 + tx1) // 2 - 1, y0 + 2, (tx0 + tx1) // 2 + 1, y0 + 10], fill=(60, 80, 110))
    d.ellipse([(tx0 + tx1) // 2 - 2, y0, (tx0 + tx1) // 2 + 2, y0 + 4], fill=RED2)
    # low courthouse base at bottom-left, small, stone gradient
    hx, hw = x0 + 8, 78
    vgrad(d, (hx, y1 - 30, hx + hw, y1 - 12), (234, 224, 192), (206, 190, 150))
    d.polygon([(hx - 4, y1 - 30), (hx + hw + 4, y1 - 30), (hx + hw // 2, y1 - 40)],
              fill=(214, 198, 158))
    for cx in range(hx + 10, hx + hw - 6, 18):
        d.rectangle([cx, y1 - 28, cx + 6, y1 - 12], fill=(198, 180, 140))
    # gavel, lower right
    d.rectangle([x1 - 62, y1 - 40, x1 - 22, y1 - 28], fill=(120, 82, 40))
    d.rectangle([x1 - 52, y1 - 52, x1 - 32, y1 - 40], fill=(96, 62, 28))
    d.rectangle([x1 - 44, y1 - 28, x1 - 40, y1 - 12], fill=(120, 82, 40))
    # Korean flag on a pole, left
    d.rectangle([x0 + 8, y0 + 30, x0 + 11, y1 - 12], fill=(90, 70, 50))
    d.rectangle([x0 + 11, y0 + 30, x0 + 52, y0 + 52], fill=WHITE, outline=(180, 180, 180))
    d.ellipse([x0 + 26, y0 + 34, x0 + 38, y0 + 48], fill=RED)
    d.ellipse([x0 + 26, y0 + 41, x0 + 38, y0 + 48], fill=NAVY2)
    ground_grad(d, (x0, y1 - 12, x1, y1), (96, 82, 62), (60, 50, 40), 14)


def scene_riyadh(d, box):
    """Panel 5: Riyadh skyline at night, tower with a thin smoke wisp.
    Realistic: gradient night sky, lit windows with glow, soft smoke."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (18, 26, 54), (48, 62, 104))
    for sx, sy in [(20, 10), (60, 20), (120, 8), (180, 16), (210, 10)]:
        d.ellipse([x0 + sx, y0 + sy, x0 + sx + 2, y0 + sy + 2], fill=WHITE)
    # skyline blocks with gradient faces and lit windows
    for bx, bw, bh in [(0, 44, 46), (48, 34, 62), (86, 52, 38), (142, 40, 56), (186, 44, 42)]:
        vgrad(d, (x0 + bx, y1 - 12 - bh, x0 + bx + bw, y1 - 12),
              (64, 76, 110), (44, 52, 80))
        for wy in range(y1 - 12 - bh + 6, y1 - 16, 12):
            for wx in range(x0 + bx + 5, x0 + bx + bw - 6, 11):
                if (wx + wy) % 3 == 0:
                    d.rectangle([wx, wy, wx + 4, wy + 5], fill=(250, 210, 90))
    # the hit tower: taller, gradient face, smoke wisp + orange spark
    tx = x0 + 108
    vgrad(d, (tx, y0 + 22, tx + 26, y1 - 12), (88, 102, 138), (58, 68, 100))
    for wy in range(y0 + 28, y1 - 16, 11):
        d.rectangle([tx + 5, wy, tx + 9, wy + 5], fill=(250, 210, 90))
        d.rectangle([tx + 16, wy + 4, tx + 20, wy + 9], fill=(250, 210, 90))
    soft_disc(d, tx + 4, y0 + 14, 14, 10, (160, 160, 170), (30, 40, 72), steps=7, strength=0.5)
    soft_disc(d, tx + 13, y0 + 21, 8, 6, ORANGE, (60, 70, 110), steps=6, strength=0.8)
    ground_grad(d, (x0, y1 - 12, x1, y1), (44, 48, 64), (28, 30, 44), 15)


def scene_gaza(d, box):
    """Panel 6: flooded tent camp in the rain.
    Realistic: storm gradient sky, two-tone shaded tents, wet reflections."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (96, 110, 138), (150, 162, 182))
    # rain diagonals, two lengths for depth
    for rx in range(x0 + 6, x1 - 6, 16):
        d.line([(rx, y0 + 4), (rx - 6, y0 + 22)], fill=(200, 210, 230), width=1)
        d.line([(rx + 8, y0 + 30), (rx + 2, y0 + 48)], fill=(200, 210, 230), width=1)
    # tents: triangles with a light face and a shaded face + pole shadow
    for tx, tw, light, dark in [(8, 64, (220, 206, 168), (186, 172, 136)),
                                (76, 72, (198, 186, 148), (164, 150, 116)),
                                (152, 60, (226, 212, 174), (190, 176, 140))]:
        apex = (x0 + tx + tw // 2, y1 - 52)
        d.polygon([(x0 + tx, y1 - 12), apex, (x0 + tx + tw // 2, y1 - 12)], fill=light)
        d.polygon([apex, (x0 + tx + tw, y1 - 12), (x0 + tx + tw // 2, y1 - 12)], fill=dark)
        d.line([apex, (x0 + tx + tw // 2, y1 - 12)], fill=(120, 100, 70), width=2)
    # flood water: gradient + reflection streaks
    vgrad(d, (x0, y1 - 14, x1, y1), (76, 102, 136), (56, 82, 114))
    for wx in range(x0 + 10, x1 - 10, 26):
        d.line([(wx, y1 - 7), (wx + 14, y1 - 7)], fill=(160, 190, 220), width=1)


def scene_boat(d, box):
    """Panel 7: migrant boat on the waves, life ring, sun.
    Realistic: gradient sky + sun glow, layered shaded sea, hull shadow."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (150, 190, 222), (238, 224, 190))
    soft_disc(d, x1 - 29, y0 + 19, 26, 26, (250, 226, 130), (170, 200, 226), steps=8, strength=0.55)
    d.ellipse([x1 - 40, y0 + 8, x1 - 18, y0 + 30], fill=(245, 220, 120))
    # sea: layered wave bands, deep at the bottom, with white crests
    for wy, top, bot in [(y1 - 40, (66, 124, 180), (52, 110, 168)),
                         (y1 - 26, (48, 104, 160), (38, 96, 152)),
                         (y1 - 12, (34, 90, 146), (28, 84, 140))]:
        vgrad(d, (x0, wy, x1, y1), top, bot)
        for wx in range(x0 + 4, x1 - 8, 22):
            d.arc([wx, wy - 4, wx + 14, wy + 6], 200, 340, fill=WHITE, width=2)
    speckle(d, (x0, y1 - 40, x1, y1), 30, 17, [(200, 220, 240), (160, 190, 220)])
    # boat hull + people dots, with a soft shadow on the water
    soft_disc(d, x0 + 112, y1 - 18, 70, 6, (20, 60, 100), (40, 96, 152), steps=6, strength=0.5)
    d.polygon([(x0 + 34, y1 - 44), (x0 + 190, y1 - 44), (x0 + 172, y1 - 22),
               (x0 + 52, y1 - 22)], fill=(122, 84, 44))
    d.polygon([(x0 + 112, y1 - 44), (x0 + 190, y1 - 44), (x0 + 172, y1 - 22),
               (x0 + 112, y1 - 22)], fill=(96, 64, 32))
    d.rectangle([x0 + 60, y1 - 58, x0 + 164, y1 - 44], fill=(96, 64, 34))
    for px in range(x0 + 70, x0 + 160, 16):
        d.ellipse([px, y1 - 68, px + 7, y1 - 61], fill=(40, 32, 24))
    # life ring floating right, with highlight
    d.ellipse([x1 - 34, y1 - 52, x1 - 12, y1 - 30], outline=ORANGE, width=4)
    d.ellipse([x1 - 27, y1 - 45, x1 - 19, y1 - 37], outline=ORANGE, width=3)
    d.arc([x1 - 34, y1 - 52, x1 - 12, y1 - 30], 300, 60, fill=(255, 200, 140), width=2)


def scene_haiti(d, box):
    """Panel 8: armoured vehicle on a street, town behind, sun.
    Realistic: gradient sky + sun glow, shaded town blocks, vehicle shadow."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (178, 204, 228), (238, 230, 200))
    soft_disc(d, x1 - 32, y0 + 20, 24, 24, (250, 226, 130), (190, 210, 228), steps=8, strength=0.5)
    d.ellipse([x1 - 44, y0 + 8, x1 - 20, y0 + 32], fill=(245, 220, 120))
    # town blocks behind, gradient faces + shaded windows
    for bx, bw, bh, top, bot in [(0, 52, 34, (202, 188, 156), (182, 168, 136)),
                                 (56, 44, 48, (184, 168, 136), (164, 148, 116)),
                                 (104, 58, 30, (212, 198, 164), (192, 178, 144)),
                                 (166, 50, 44, (190, 176, 144), (170, 156, 124))]:
        vgrad(d, (x0 + bx, y1 - 12 - bh, x0 + bx + bw, y1 - 12), top, bot)
        for wy in range(y1 - 12 - bh + 5, y1 - 16, 10):
            for wx in range(x0 + bx + 5, x0 + bx + bw - 5, 11):
                if (wx + wy) % 4 == 0:
                    d.rectangle([wx, wy, wx + 4, wy + 5], fill=(90, 78, 60))
    # armoured vehicle: green box, turret, big wheels, on the ground
    vy = y1 - 46
    soft_disc(d, x0 + 111, vy + 36, 70, 6, (50, 50, 46), (96, 82, 62), steps=6, strength=0.5)
    vgrad(d, (x0 + 46, vy, x0 + 176, vy + 22), (72, 112, 64), (48, 82, 44))
    d.line([(x0 + 46, vy + 1), (x0 + 176, vy + 1)], fill=(140, 170, 130), width=1)
    d.rectangle([x0 + 96, vy - 12, x0 + 140, vy], fill=(48, 82, 44))
    d.rectangle([x0 + 116, vy - 18, x0 + 122, vy - 12], fill=(40, 70, 38))
    d.rectangle([x0 + 56, vy + 5, x0 + 74, vy + 13], fill=(190, 210, 220))
    d.rectangle([x0 + 146, vy + 5, x0 + 164, vy + 13], fill=(190, 210, 220))
    for wx in (x0 + 62, x0 + 106, x0 + 150):
        d.ellipse([wx, vy + 18, wx + 18, vy + 36], fill=(28, 28, 30))
        d.ellipse([wx + 5, vy + 23, wx + 13, vy + 31], fill=(110, 110, 116))
    ground_grad(d, (x0, y1 - 12, x1, y1), (96, 82, 62), (60, 50, 40), 18)


def scene_nepal(d, box):
    """Panel 9: Himalayan peaks, flood river, houses at the valley floor.
    Realistic: gradient sky, shaded rock faces, snow light, river sheen."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (170, 198, 226), (228, 236, 242))
    # peaks with snow caps, lit face + shaded face
    d.polygon([(x0, y1 - 12), (x0 + 52, y0 + 12), (x0 + 110, y1 - 12)], fill=(110, 128, 150))
    d.polygon([(x0 + 52, y0 + 12), (x0 + 110, y1 - 12), (x0 + 76, y1 - 12)], fill=(92, 110, 134))
    d.polygon([(x0 + 34, y0 + 28), (x0 + 52, y0 + 12), (x0 + 70, y0 + 28)], fill=WHITE)
    d.polygon([(x0 + 84, y1 - 12), (x0 + 150, y0 + 4), (x0 + 216, y1 - 12)], fill=(92, 110, 134))
    d.polygon([(x0 + 150, y0 + 4), (x0 + 216, y1 - 12), (x0 + 178, y1 - 12)], fill=(78, 94, 118))
    d.polygon([(x0 + 132, y0 + 22), (x0 + 150, y0 + 4), (x0 + 168, y0 + 22)], fill=WHITE)
    # flood river, muddy blue gradient, with houses on its banks
    vgrad(d, (x0, y1 - 44, x1, y1 - 12), (110, 142, 162), (84, 114, 138))
    for hx, hw, col, dark in [(14, 30, (196, 120, 80), (160, 96, 60)),
                              (52, 26, (170, 100, 70), (140, 80, 54)),
                              (180, 32, (204, 130, 84), (168, 104, 62))]:
        d.rectangle([x0 + hx, y1 - 40, x0 + hx + hw, y1 - 12], fill=col)
        d.rectangle([x0 + hx + hw - 8, y1 - 40, x0 + hx + hw, y1 - 12], fill=dark)
        d.polygon([(x0 + hx - 3, y1 - 40), (x0 + hx + hw // 2, y1 - 52),
                   (x0 + hx + hw + 3, y1 - 40)], fill=(120, 70, 50))
    for wx in range(x0 + 90, x1 - 20, 24):
        d.line([(wx, y1 - 24), (wx + 14, y1 - 24)], fill=(200, 220, 235), width=1)


def scene_famine(d, box):
    """Panel 10: cracked dry earth under a harsh sun.
    Realistic: hot gradient sky, glowing sun, shaded cracks, long shadows."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (238, 200, 130), (246, 178, 96))
    soft_disc(d, x1 - 33, y0 + 25, 34, 34, (250, 190, 80), (240, 205, 135), steps=9, strength=0.6)
    d.ellipse([x1 - 52, y0 + 6, x1 - 14, y0 + 44], fill=(240, 150, 40))
    d.ellipse([x1 - 44, y0 + 14, x1 - 22, y0 + 36], fill=(250, 190, 80))
    # cracked ground: gradient + darker plates with light rims
    vgrad(d, (x0, y1 - 46, x1, y1), (186, 136, 80), (150, 102, 56))
    for cx, cy, cw, ch in [(20, y1 - 40, 40, 8), (80, y1 - 34, 52, 10), (150, y1 - 42, 44, 8),
                           (40, y1 - 20, 60, 8), (120, y1 - 16, 56, 9)]:
        d.polygon([(x0 + cx, cy), (x0 + cx + cw // 2, cy + ch), (x0 + cx + cw, cy)],
                  fill=(140, 92, 48))
        d.line([(x0 + cx, cy), (x0 + cx + cw // 2, cy + ch)], fill=(210, 164, 104), width=1)
    speckle(d, (x0, y1 - 46, x1, y1), 30, 110, [(160, 110, 60), (130, 84, 44)])
    # a lone dry tree + empty bowl, with a long ground shadow
    soft_disc(d, x0 + 40, y1 - 36, 30, 5, (120, 80, 44), (168, 118, 68), steps=6, strength=0.5)
    d.rectangle([x0 + 30, y1 - 66, x0 + 36, y1 - 40], fill=(110, 76, 40))
    d.line([(x0 + 33, y1 - 66), (x0 + 16, y1 - 78)], fill=(110, 76, 40), width=3)
    d.line([(x0 + 33, y1 - 66), (x0 + 50, y1 - 80)], fill=(110, 76, 40), width=3)
    d.ellipse([x1 - 66, y1 - 26, x1 - 30, y1 - 12], fill=(120, 88, 60))
    d.ellipse([x1 - 60, y1 - 24, x1 - 36, y1 - 16], fill=(150, 112, 74))
    d.arc([x1 - 66, y1 - 26, x1 - 30, y1 - 12], 200, 340, fill=(190, 150, 100), width=1)


def scene_malaysia(d, box):
    """Panel 11: Kuala Lumpur — Petronas twin towers at dusk, scales of
    justice in front. REWORK: no longer a column building; the twin-tower
    silhouette is unmistakable next to panels 4/12/14."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (38, 56, 100), (196, 122, 74))
    # low sun glow on the horizon
    soft_disc(d, x0 + 40, y1 - 20, 40, 12, (250, 180, 100), (120, 90, 100), steps=7, strength=0.55)
    # Petronas towers: two tapered glass slabs + spires + skybridge
    for tx0, tx1 in [(x0 + 52, x0 + 100), (x0 + 128, x0 + 176)]:
        d.polygon([(tx0, y1 - 12), (tx0 + 8, y0 + 12), (tx1 - 8, y0 + 12), (tx1, y1 - 12)],
                  fill=(84, 118, 164))
        vgrad(d, (tx0 + 2, y0 + 14, tx1 - 2, y1 - 12), (126, 162, 200), (56, 84, 126))
        # lit windows: scattered warm dots
        for wy in range(y0 + 20, y1 - 18, 8):
            for wx in range(tx0 + 6, tx1 - 6, 9):
                if (wx * 3 + wy * 5) % 7 == 0:
                    d.rectangle([wx, wy, wx + 3, wy + 3], fill=(250, 214, 120))
        # spire
        d.polygon([(tx0 + (tx1 - tx0) // 2 - 2, y0 + 12), (tx0 + (tx1 - tx0) // 2 + 2, y0 + 12),
                   (tx0 + (tx1 - tx0) // 2, y0 + 2)], fill=(200, 210, 224))
    # skybridge between the towers
    d.rectangle([x0 + 100, y0 + 38, x0 + 128, y0 + 44], fill=(150, 175, 205))
    d.rectangle([x0 + 100, y0 + 38, x0 + 128, y0 + 40], fill=(210, 225, 240))
    # plaza: dark gradient base with light speckles
    vgrad(d, (x0, y1 - 14, x1, y1), (70, 66, 80), (44, 42, 54))
    speckle(d, (x0, y1 - 14, x1, y1), 16, 111, [(140, 130, 110), (100, 96, 110)])
    # scales of justice, small, lower left foreground
    d.rectangle([x0 + 18, y1 - 34, x0 + 21, y1 - 12], fill=(90, 70, 50))
    d.line([(x0 + 8, y1 - 34), (x0 + 31, y1 - 34)], fill=(90, 70, 50), width=2)
    d.polygon([(x0 + 8, y1 - 34), (x0 + 12, y1 - 24), (x0 + 16, y1 - 34)], fill=(150, 120, 60))
    d.polygon([(x0 + 23, y1 - 34), (x0 + 27, y1 - 24), (x0 + 31, y1 - 34)], fill=(150, 120, 60))
    # Malaysian flag on a pole, right
    d.rectangle([x1 - 24, y0 + 22, x1 - 21, y1 - 12], fill=(90, 70, 50))
    d.rectangle([x1 - 21, y0 + 22, x1 - 2, y0 + 42], fill=WHITE)
    for sy in range(4):
        d.rectangle([x1 - 21, y0 + 22 + sy * 5, x1 - 2, y0 + 24 + sy * 5], fill=RED)
    d.rectangle([x1 - 21, y0 + 22, x1 - 11, y0 + 33], fill=NAVY2)
    d.ellipse([x1 - 19, y0 + 24, x1 - 13, y0 + 31], fill=YELLOW)


def scene_forthood(d, box):
    """Panel 12: Fort Hood — military base gate, Texas flag, guard booth.
    REWORK: no courthouse, no columns; stone pillars + iron gate + road."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (168, 198, 226), (230, 234, 238))
    # soft clouds
    soft_disc(d, x0 + 40, y0 + 12, 30, 8, WHITE, (180, 205, 228), steps=6, strength=0.5)
    soft_disc(d, x0 + 170, y0 + 20, 26, 7, WHITE, (180, 205, 228), steps=6, strength=0.5)
    # stone pillars with gradient + cap stones
    for px in (x0 + 18, x1 - 48):
        vgrad(d, (px, y0 + 30, px + 30, y1 - 12), (216, 204, 178), (178, 164, 136))
        d.rectangle([px - 3, y0 + 24, px + 33, y0 + 30], fill=(150, 136, 110))
        d.line([(px, y0 + 30), (px, y1 - 12)], fill=(240, 230, 205), width=2)
    # iron gate bars between the pillars
    for gx in range(x0 + 52, x1 - 52, 10):
        d.rectangle([gx, y0 + 34, gx + 3, y1 - 12], fill=(52, 56, 64))
    d.rectangle([x0 + 48, y0 + 34, x1 - 48, y0 + 38], fill=(52, 56, 64))
    d.rectangle([x0 + 48, y1 - 26, x1 - 48, y1 - 22], fill=(52, 56, 64))
    # arch sign bar on top of the gate
    d.rectangle([x0 + 60, y0 + 16, x1 - 60, y0 + 26], fill=(70, 74, 84))
    d.text((x0 + 60, y0 + 17), "FORT HOOD", font=SANS_B(8), fill=(230, 230, 230))
    # Texas flag on a pole, right of the gate
    d.rectangle([x1 - 44, y0 + 18, x1 - 41, y1 - 12], fill=(90, 70, 50))
    d.rectangle([x1 - 41, y0 + 18, x1 - 8, y0 + 30], fill=WHITE)
    d.rectangle([x1 - 41, y0 + 18, x1 - 30, y0 + 30], fill=NAVY2)
    d.polygon([(x1 - 36, y0 + 20), (x1 - 34, y0 + 25), (x1 - 39, y0 + 22),
               (x1 - 33, y0 + 22), (x1 - 38, y0 + 25)], fill=WHITE)
    d.rectangle([x1 - 30, y0 + 18, x1 - 8, y0 + 24], fill=RED)
    # guard booth, small, with window + roof shadow
    vgrad(d, (x0 + 96, y1 - 38, x0 + 130, y1 - 12), (210, 200, 180), (180, 170, 148))
    d.polygon([(x0 + 92, y1 - 38), (x0 + 134, y1 - 38), (x0 + 113, y1 - 48)], fill=(120, 100, 80))
    d.rectangle([x0 + 104, y1 - 32, x0 + 122, y1 - 22], fill=(140, 170, 200))
    # road: grey gradient + centre dashes + long shadow
    vgrad(d, (x0, y1 - 12, x1, y1), (120, 118, 112), (88, 86, 82))
    for rx in range(x0 + 8, x1 - 8, 24):
        d.rectangle([rx, y1 - 7, rx + 12, y1 - 5], fill=(230, 226, 210))


def scene_clipper(d, box):
    """Panel 13: Europa Clipper spacecraft slingshotting past Earth.
    Realistic: deep-space gradient, star field, Earth with atmosphere glow."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (8, 12, 32), (22, 34, 76))
    for sx, sy, sr in [(16, 10, 1), (44, 26, 1), (90, 8, 1), (150, 18, 1),
                       (196, 12, 1), (120, 34, 1), (60, 44, 1), (180, 40, 1)]:
        d.ellipse([x0 + sx, y0 + sy, x0 + sx + sr + 1, y0 + sy + sr + 1], fill=WHITE)
    # Earth, big, lower left — atmosphere glow, ocean gradient, land, clouds
    soft_disc(d, x0 + 35, y0 + 53, 34, 34, (120, 180, 235), (14, 22, 54), steps=8, strength=0.5)
    d.ellipse([x0 + 8, y0 + 26, x0 + 62, y0 + 80], fill=(52, 110, 180))
    d.ellipse([x0 + 12, y0 + 30, x0 + 58, y0 + 76], fill=(64, 128, 196))
    d.ellipse([x0 + 18, y0 + 36, x0 + 40, y0 + 54], fill=(70, 150, 90))
    d.ellipse([x0 + 36, y0 + 58, x0 + 54, y0 + 72], fill=(70, 150, 90))
    d.arc([x0 + 8, y0 + 26, x0 + 62, y0 + 80], 300, 60, fill=(150, 200, 240), width=3)
    # terminator shadow on the right side of the planet
    d.ellipse([x0 + 34, y0 + 26, x0 + 62, y0 + 80], fill=(40, 86, 150))
    d.ellipse([x0 + 36, y0 + 58, x0 + 54, y0 + 72], fill=(56, 120, 76))
    # trajectory arc — bbox kept inside the scene
    d.arc([x0 + 20, y0 - 8, x1 + 30, y1 - 2], 250, 20, fill=(200, 210, 230), width=2)
    # spacecraft: silver body + two solar panels, upper right, with shine
    sx, sy = x1 - 96, y0 + 26
    vgrad(d, (sx, sy, sx + 34, sy + 16), (225, 230, 240), (170, 178, 192))
    vgrad(d, (sx - 26, sy + 4, sx, sy + 12), (56, 108, 178), (30, 70, 130))
    vgrad(d, (sx + 34, sy + 4, sx + 60, sy + 12), (56, 108, 178), (30, 70, 130))
    d.line([(sx, sy + 1), (sx + 34, sy + 1)], fill=(245, 248, 255), width=1)
    d.polygon([(sx + 34, sy + 4), (sx + 44, sy - 6), (sx + 44, sy + 2)], fill=(220, 225, 235))
    d.ellipse([sx + 12, sy + 5, sx + 22, sy + 11], fill=RED2)


def scene_parliament(d, box):
    """Panel 14: India's NEW parliament — wide triangular roofline, stepped
    hexagonal base, sandstone gradient. REWORK: no pediment + columns; the
    triangular stepped facade reads as a different building entirely."""
    x0, y0, x1, y1 = box
    vgrad(d, box, (168, 198, 226), (230, 234, 238))
    # soft sun glow upper right
    soft_disc(d, x1 - 30, y0 + 14, 22, 14, (255, 244, 200), (190, 212, 232), steps=7, strength=0.5)
    # stepped hexagonal base: three receding sandstone tiers
    hx, hw = x0 + 14, 150
    for ti, (ty, th, col_top, col_bot) in enumerate([
            (y0 + 52, 12, (232, 214, 174), (210, 190, 148)),
            (y0 + 40, 12, (236, 220, 182), (214, 196, 156)),
            (y0 + 28, 12, (240, 226, 190), (218, 200, 160))]):
        inset = ti * 14
        vgrad(d, (hx + inset, ty, hx + hw - inset, ty + th), col_top, col_bot)
    # wide triangular roof, sandstone gradient + shaded right slope
    d.polygon([(hx - 6, y0 + 40), (hx + hw + 6, y0 + 40), (hx + hw // 2, y0 + 18)],
              fill=(206, 176, 122))
    d.polygon([(hx + hw // 2, y0 + 18), (hx + hw + 6, y0 + 40), (hx + hw // 2 + 14, y0 + 40)],
              fill=(186, 156, 104))
    # central finial + rows of shaded windows on the tiers
    d.rectangle([hx + hw // 2 - 3, y0 + 10, hx + hw // 2 + 3, y0 + 20], fill=(150, 120, 70))
    d.ellipse([hx + hw // 2 - 5, y0 + 6, hx + hw // 2 + 5, y0 + 14], fill=(170, 140, 92))
    for wy in (y0 + 54, y0 + 42):
        for wx in range(hx + 22, hx + hw - 14, 16):
            d.rectangle([wx, wy, wx + 8, wy + 6], fill=(120, 100, 70))
    # entrance: dark doorway + steps
    d.rectangle([hx + hw // 2 - 12, y1 - 34, hx + hw // 2 + 12, y1 - 12], fill=(90, 66, 40))
    d.rectangle([hx + hw // 2 - 16, y1 - 14, hx + hw // 2 + 16, y1 - 12], fill=(170, 150, 116))
    # ballot box + ballot slip, lower right, with shadow
    soft_disc(d, x1 - 37, y1 - 12, 22, 4, (60, 60, 60), (96, 82, 62), steps=5, strength=0.4)
    d.rectangle([x1 - 56, y1 - 36, x1 - 18, y1 - 12], fill=(70, 90, 130))
    d.rectangle([x1 - 50, y1 - 40, x1 - 24, y1 - 36], fill=(52, 70, 104))
    d.rectangle([x1 - 42, y1 - 52, x1 - 32, y1 - 40], fill=WHITE, outline=(120, 120, 120))
    d.line([(x1 - 40, y1 - 48), (x1 - 34, y1 - 42)], fill=RED, width=2)
    # Indian flag on a pole, left
    d.rectangle([x0 + 8, y0 + 30, x0 + 11, y1 - 12], fill=(90, 70, 50))
    d.rectangle([x0 + 11, y0 + 30, x0 + 52, y0 + 38], fill=(255, 153, 51))
    d.rectangle([x0 + 11, y0 + 38, x0 + 52, y0 + 46], fill=WHITE)
    d.rectangle([x0 + 11, y0 + 46, x0 + 52, y0 + 54], fill=(19, 136, 8))
    d.ellipse([x0 + 28, y0 + 39, x0 + 36, y0 + 47], outline=NAVY2, width=1)
    ground_grad(d, (x0, y1 - 12, x1, y1), (96, 82, 62), (60, 50, 40), 114)


# ---------------------------------------------------------------- panels

def hero_panel(img, d, x, y, w, item, scene_fn):
    """A hero panel: big scene + tag + 2-line headline + 2-line body +
    one WHY line + source line with badge. Number circle top-left of scene,
    red chip top-right of scene. Everything flows top-down; nothing overlaps."""
    scene_h, text_h = 114, 100
    h = scene_h + text_h
    d.rectangle([x, y, x + w, y + h], fill=PANEL, outline=BORDER)
    scene_fn(d, (x + 1, y + 1, x + w - 1, y + scene_h))
    num_circle(d, x + 16, y + 16, item["n"], r=12)
    chip(d, x + w - 8, y + 8, item["chip"], SANS_B(10))
    ty = y + scene_h + 5
    d.text((x + 8, ty), item["tag"], font=SANS_B(9), fill=RED)
    ty += 12
    hl = fit_lines(d, item["head"], SANS_B(15), w - 16, 2)
    text_block(d, x + 8, ty, hl, SANS_B(15), INK, 16)
    ty += 16 * len(hl) + 2
    body = fit_lines(d, item["body"], SANS(10), w - 16, 2)
    text_block(d, x + 8, ty, body, SANS(10), INK, 11)
    ty += 11 * len(body) + 2
    prefix = "WHY IT MATTERS  "
    pw = d.textlength(prefix, font=SANS_B(8))
    why_lines = fit_lines(d, item["why"], SANS(9), w - 16 - pw, 1)
    if why_lines:
        d.text((x + 8, ty), prefix, font=SANS_B(8), fill=RED)
        d.text((x + 8 + pw, ty), why_lines[0], font=SANS(9), fill=INK)
        ty += 11
    ty += 2
    d.text((x + 8, ty), item["src"], font=SANS(8), fill=GREY)
    badge(d, x + w - 8, ty - 1, item["badge"])
    return h


def med_panel(img, d, x, y, w, item, scene_fn):
    """A medium panel: scene + tag + 2-line headline + 2-line body + source.
    Same flowing layout as the hero, at a smaller scale."""
    scene_h, text_h = 80, 78
    h = scene_h + text_h
    d.rectangle([x, y, x + w, y + h], fill=PANEL, outline=BORDER)
    scene_fn(d, (x + 1, y + 1, x + w - 1, y + scene_h))
    num_circle(d, x + 13, y + 13, item["n"], r=10)
    chip(d, x + w - 7, y + 7, item["chip"], SANS_B(9))
    ty = y + scene_h + 5
    d.text((x + 7, ty), item["tag"], font=SANS_B(8), fill=RED)
    ty += 11
    hl = fit_lines(d, item["head"], SANS_B(11), w - 14, 2)
    text_block(d, x + 7, ty, hl, SANS_B(11), INK, 13)
    ty += 13 * len(hl) + 1
    body = fit_lines(d, item["body"], SANS(9), w - 14, 2)
    text_block(d, x + 7, ty, body, SANS(9), INK, 11)
    ty += 11 * len(body) + 2
    d.text((x + 7, ty), item["src"], font=SANS(7), fill=GREY)
    badge(d, x + w - 7, ty - 1, item["badge"])
    return h


# ---------------------------------------------------------------- map

# Dot-grid world map: land mask on a 60 x 19 grid (lon -170..+184, lat 75..-55).
# Each row lists (col_start, col_end) inclusive land ranges — no hand-counted
# strings, so the grid cannot drift. Dots are plotted through the same
# projection as the pins, so pins sit exactly on their land.
LAND_ROWS = [
    [(0, 4), (8, 18), (20, 24), (28, 28), (34, 58)],   # 75N Arctic
    [(0, 5), (7, 19), (20, 25), (29, 32), (33, 58)],   # 68N
    [(0, 5), (6, 19), (21, 24), (29, 32), (33, 58)],   # 61N
    [(6, 18), (27, 33), (33, 58)],                      # 55N
    [(7, 17), (27, 34), (35, 45), (44, 51), (52, 52)],  # 48N
    [(7, 17), (27, 34), (34, 39), (40, 51), (51, 53)],  # 41N
    [(7, 16), (25, 35), (35, 39), (40, 42), (44, 50), (52, 52)],  # 34N
    [(9, 14), (25, 36), (36, 39), (40, 43), (44, 47)],  # 27N
    [(11, 15), (25, 36), (41, 43), (44, 47)],           # 21N
    [(13, 15), (25, 30), (33, 37), (44, 47)],           # 14N
    [(15, 19), (25, 29), (30, 35), (44, 48)],           # 7N
    [(15, 21), (28, 34), (44, 50)],                     # 0
    [(15, 21), (28, 35), (45, 52)],                     # 7S
    [(16, 21), (28, 35), (37, 37), (47, 52)],           # 14S
    [(16, 21), (28, 34), (37, 37), (47, 53)],           # 21S
    [(17, 21), (29, 33), (47, 53)],                     # 27S
    [(17, 20), (48, 52), (56, 57)],                     # 34S
    [(18, 19), (56, 57)],                               # 41S
    [(18, 19)],                                          # 48S
]


def draw_map(d, x, y, w, h, pins):
    """World map: dot-grid land on a gradient sea, red numbered pins."""
    d.rectangle([x, y, x + w, y + h], fill=(214, 226, 234), outline=BORDER)
    vgrad(d, (x + 1, y + 1, x + w - 1, y + h - 1), (218, 230, 238), (202, 216, 230))
    d.text((x + 6, y + 3), "THE DAY ON THE MAP", font=SANS_B(9), fill=RED)
    d.text((x + w - 6 - d.textlength("13 PINS · 1 GLOBAL STORY", font=SANS_B(8)),
            y + 4), "13 PINS · 1 GLOBAL STORY", font=SANS_B(8), fill=GREY)

    def proj(lon, lat):
        px = x + 8 + (lon + 170) / 360.0 * (w - 16)
        py = y + 16 + (75 - lat) / 130.0 * (h - 22)
        return px, py

    # dot-grid land: one dot per land cell, tone varies deterministically
    for ri, ranges in enumerate(LAND_ROWS):
        lat = 75 - (ri + 0.5) * (130.0 / 19)
        for c0, c1 in ranges:
            for c in range(c0, c1 + 1):
                lon = -170 + (c + 0.5) * (360.0 / 60)
                px, py = proj(lon, lat)
                tone = (158, 170, 128) if (c * 7 + ri * 13) % 5 else (144, 156, 116)
                d.ellipse([px - 1.9, py - 1.9, px + 1.9, py + 1.9], fill=tone)
    for n, lon, lat, dx, dy in pins:
        px, py = proj(lon, lat)
        px += dx
        py += dy
        r = 6
        d.ellipse([px - r, py - r, px + r, py + r], fill=RED, outline=WHITE, width=1)
        fnt = SANS_B(8)
        tw = d.textlength(str(n), font=fnt)
        d.text((px - tw / 2, py - 5), str(n), font=fnt, fill=WHITE)


# ---------------------------------------------------------------- data

TIMELINE = [
    ("OVERNIGHT", "Russia: 918 drones downed"),
    ("EARLY THU", "Debris hits Riyadh tower"),
    ("MORNING KST", "Kim Keon Hee term final"),
    ("THURSDAY", "Kim heads home from China"),
    ("DAYTIME", "Haiti deploys Salvadoran troops"),
    ("20:14 UTC", "Europa Clipper flies past Earth"),
]

HEROES = [
    {"n": 1, "chip": "25 KILLED", "tag": "UKRAINE · RUSSIA · WAR",
     "head": "Russian strikes kill at least 25 across Ukraine",
     "body": "90+ injured; 10 dead near Kyiv, 6 at Kharkiv bus station. A mall strike kills 4 more on Thursday — Klitschko.",
     "why": "Berlin accuses Putin of 'duplicity'.",
     "src": "RTE · BBC", "badge": "CONFIRMED", "scene": scene_kyiv},
    {"n": 2, "chip": "FIRST SINCE 1982", "tag": "CHINA · NORTH KOREA · DIPLOMACY",
     "head": "Kim Jong Un heads home by train",
     "body": "Left Tianjin late Wed; due at Dandong Thu after first state visit since 1982.",
     "why": "Beijing–Pyongyang ties tighten.",
     "src": "YONHAP", "badge": "REPORTED", "scene": scene_train},
    {"n": 3, "chip": "+2.05°C", "tag": "GLOBAL · CLIMATE · COPERNICUS",
     "head": "November is first month above 2°C",
     "body": "Copernicus: November averaged 2.05°C above pre-industrial levels, the first month on record above 2°C.",
     "why": "The Paris 2°C line, crossed for a month.",
     "src": "COPERNICUS · AFP · ABC", "badge": "OFFICIAL DATA", "scene": scene_chart},
]

MEDIUMS = [
    {"n": 4, "chip": "5 YEARS", "tag": "S. KOREA · THU 10:15 KST",
     "head": "Court upholds 5-year term for Kim Keon Hee",
     "body": "Supreme Court finalises 5 years for gifts taken for favours; 9 years in all, on the martial-law anniversary.",
     "src": "YONHAP · REUTERS", "badge": "OFFICIAL", "scene": scene_court_kr},
    {"n": 5, "chip": "4 INJURED", "tag": "SAUDI ARABIA · EARLY THU",
     "head": "Houthi debris hits Riyadh tower, 4 hurt",
     "body": "Missile debris fell on an Olaya tower early Thu; 2 Saudis, 2 Egyptians hurt.",
     "src": "SPA · REUTERS", "badge": "OFFICIAL", "scene": scene_riyadh},
    {"n": 6, "chip": "20,000+", "tag": "GAZA · CAMPS FLOODED",
     "head": "Storm floods 20,000+ Gaza tents",
     "body": "Rain swamps tents and Nasser Hospital wards; 1.5m displaced exposed, media office says.",
     "src": "REUTERS", "badge": "REPORTED", "scene": scene_gaza},
    {"n": 7, "chip": "224 / 171", "tag": "MAURITANIA · TOLL RISES",
     "head": "224 dead, 171 alive off Mauritania",
     "body": "395 aboard (Seck via BBC); consul counts 177 ashore. Toll disputed.",
     "src": "BBC", "badge": "REPORTED", "scene": scene_boat},
    {"n": 8, "chip": "3 YEARS HELD", "tag": "HAITI · THURSDAY",
     "head": "Haiti sends Salvadoran troops into Carrefour",
     "body": "Wed launch, reported Thu: Salvadoran soldiers move to retake gang-held town.",
     "src": "FRANCE 24", "badge": "REPORTED", "scene": scene_haiti},
    {"n": 9, "chip": "3,915 DEAD", "tag": "NEPAL · THURSDAY",
     "head": "Nepal declares 3,915 flood missing dead",
     "body": "3,915 missing from Aug floods declared dead Thu; 623 foreigners among them.",
     "src": "AFP", "badge": "OFFICIAL", "scene": scene_nepal},
    {"n": 10, "chip": "FLASHING RED", "tag": "AFRICA · HUNGER",
     "head": "UN: famine warnings 'flashing red'",
     "body": "Guterres warned Wed: Sudan 19m+ hungry, S. Sudan half in crisis, Somalia 1.5m emergency.",
     "src": "UN NEWS", "badge": "OFFICIAL", "scene": scene_famine},
    {"n": 11, "chip": "ACQUITTED", "tag": "MALAYSIA · THURSDAY",
     "head": "Malaysia ex-PM Muhyiddin cleared of sedition",
     "body": "Court acquits the former prime minister in his sedition case.",
     "src": "STRAITS TIMES", "badge": "REPORTED", "scene": scene_malaysia},
    {"n": 12, "chip": "FIRING SQUAD", "tag": "USA · APPEALS RULING",
     "head": "Court clears way for Fort Hood gunman's execution",
     "body": "Nidal Hasan killed 13 in 2009; first military execution in decades looms.",
     "src": "FRANCE 24", "badge": "CONFIRMED", "scene": scene_forthood},
    {"n": 13, "chip": "20:14 UTC", "tag": "SPACE · 20:14 UTC",
     "head": "Europa Clipper due to skim Earth tonight",
     "body": "20:14 UTC Thu, 3,200km west of Africa; 9 instruments on.",
     "src": "NASA · JPL", "badge": "FORECAST", "scene": scene_clipper},
    {"n": 14, "chip": "VOTE TODAY", "tag": "SOUTH ASIA · PARLIAMENT",
     "head": "Rajya Sabha votes today on 850-seat bills",
     "body": "Decides Thu: delimitation + 33% women's seats; Lok Sabha passed 363–166 Tue.",
     "src": "REUTERS", "badge": "CONFIRMED", "scene": scene_parliament},
]

NUMBERS = [
    ("25", "killed across Ukraine"),
    ("2.05°C", "November above pre-industrial"),
    ("9 years", "Kim Keon Hee in all"),
    ("20,000+", "Gaza tents flooded"),
    ("161.47", "yen per dollar, Wed high"),
    ("$95.53", "Brent Thu 02:05 GMT"),
]

TONIGHT = [
    ("14:00 UTC", "Rajya Sabha result"),
    ("14:00 UTC", "Chess Game 8 begins"),
    ("15:00 UTC", "Huang before Senate Banking"),
    ("20:14 UTC", "Europa Clipper closest approach"),
]

ALSO = [
    "15  MACKAY — M5.3 quake shakes Queensland — ABC AUSTRALIA",
    "16  HASINA — puts off 16 Dec return to 31 Dec — REUTERS",
    "17  BRENT — Oil rises third day: Brent $95.53 — REUTERS",
    "18  HUANG — faces Senate Banking Thu 15:00 UTC — REUTERS",
    "19  CHESS — Game 8, Sindarov leads Gukesh 4.5–2.5 — FIDE",
    "20  S. AFRICA — 122 bodies in funeral-fraud probe — BBC/EWN",
    "21  SYRIA — Trump clears US military aid — REUTERS",
    "22  GERMANY — $7bn space funding planned — REUTERS",
    "23  INDONESIA — Prabowo orders crackdown on protests — CNA",
    "24  PHILIPPINES — Sara Duterte impeachment trial",
    "25  AUSTRALIA — ASIO warns of copycat attack risk",
    "26  ARGENTINA — BHP, Lundin back $8.7bn copper",
    "27  S. KOREA — Bill to lift retirement age to 65",
    "28  SPAIN — Bird flu: outdoor poultry banned",
    "29  YEMEN — Houthi attack kills 4 children — ARAB NEWS",
    "30  LEBANON — Hezbollah protest in Beirut, 2nd night — REUTERS",
    "31  PENTAGON — confirms China tested space weapon — DoD",
    "32  ISRAEL — Eisenkot bloc 48 seats; mandate ends Sun — REUTERS",
]

# (number, lon, lat, dx, dy) — dx/dy nudge crowded pins apart.
PINS = [
    (1, 30, 50, 0, -6), (2, 116, 40, 0, 0), (4, 127, 37, 0, 0),
    (5, 47, 25, 0, 0), (6, 34, 31, -10, -4), (7, -17, 15, 0, 0),
    (8, -72, 19, 0, 0), (9, 85, 28, -8, -6), (10, 30, 13, 0, 0),
    (11, 102, 3, 0, 0), (12, -98, 31, 0, 0), (13, -30, 5, 0, 0),
    (14, 77, 28, 10, 6),
]

FOOTER = ("EARLIER NEWS, NOT SHOWN AS DEC 3:  UN Lebanon war-crimes report Tue 1 Dec · "
          "Senate passed Epstein bill Tue 2 Dec · Supreme Court heard AR-15 case 2 Dec · "
          "Estonia shut Russia border crossings 1 Dec · China space-weapon test was October · "
          "PNG rejected Bougainville bid 81–25 on 2 Dec · Buffett (96) and Caine (93) died 1 Dec")


# ---------------------------------------------------------------- build

def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # --- masthead (0-88): navy band, gold kicker, big serif date ---
    d.rectangle([0, 0, W, 88], fill=NAVY)
    d.text((MX, 8), "THE WORLD IN ONE DAY", font=SANS_B(13), fill=GOLD)
    right = "32 STORIES · 12 REGIONS · ALL DATED"
    d.text((W - MX - d.textlength(right, font=SANS_B(10)), 8), right,
           font=SANS_B(10), fill=GOLD)
    right2 = "EVERY STORY SOURCED · TIMES UTC"
    d.text((W - MX - d.textlength(right2, font=SANS_B(10)), 23), right2,
           font=SANS_B(10), fill=(200, 210, 230))
    d.text((MX, 28), "Thursday 3 December 2026", font=SERIF_B(44), fill=WHITE)

    # --- timeline strip (88-114): six time-labelled beats of the day ---
    d.rectangle([0, 88, W, 114], fill=NAVY2)
    cell = (W - 2 * MX) // 6
    for i, (when, what) in enumerate(TIMELINE):
        x = MX + i * cell
        d.text((x, 91), when, font=SANS_B(8), fill=GOLD)
        lines = fit_lines(d, what, SANS(9), cell - 8, 1)
        if lines:
            d.text((x, 101), lines[0], font=SANS(9), fill=WHITE)
        if i:
            d.line([(x - 5, 92), (x - 5, 110)], fill=(70, 90, 130), width=1)

    # --- heroes (118-332): three large panels ---
    hx = [MX, 350, 686]
    for item, x in zip(HEROES, hx):
        hero_panel(img, d, x, 118, 324, item, item["scene"])

    # --- medium rows (338-496 / 502-660 / 666-824): four across ---
    mx = [MX, 265, 516, 767]
    rows = [(338, MEDIUMS[0:4]), (502, MEDIUMS[4:8]), (666, MEDIUMS[8:11])]
    for y, items in rows:
        for item, x in zip(items, mx):
            med_panel(img, d, x, y, 243, item, item["scene"])

    # --- TONIGHT box (666-824, last column of row 3) ---
    tx, ty, tw = 767, 666, 243
    d.rectangle([tx, ty, tx + tw, ty + 158], fill=NAVY)
    d.text((tx + 10, ty + 8), "TONIGHT STILL TO COME", font=SANS_B(10), fill=GOLD)
    d.line([(tx + 10, ty + 26), (tx + tw - 10, ty + 26)], fill=(70, 90, 130), width=1)
    ry = ty + 34
    for when, what in TONIGHT:
        d.text((tx + 10, ry), when, font=SANS_B(9), fill=GOLD)
        lines = fit_lines(d, what, SANS(9), tw - 20 - 62, 2)
        text_block(d, tx + 76, ry, lines, SANS(9), WHITE, 11)
        ry += 30

    # --- numbers strip (830-864): six global figures ---
    d.rectangle([0, 830, W, 864], fill=NAVY)
    ncell = (W - 2 * MX) // 6
    for i, (num, lab) in enumerate(NUMBERS):
        x = MX + i * ncell
        d.text((x, 834), num, font=SANS_B(16), fill=WHITE)
        d.text((x, 852), lab, font=SANS(8), fill=(200, 210, 230))
        if i:
            d.line([(x - 5, 834), (x - 5, 860)], fill=(70, 90, 130), width=1)

    # --- map (870-968) + ALSO list (870-968) ---
    draw_map(d, MX, 870, 300, 98, PINS)
    ax, ay = 322, 870
    d.text((ax, ay + 2), "ALSO ON THURSDAY 3 DECEMBER", font=SANS_B(10), fill=RED)
    d.text((W - MX - d.textlength("18 MORE STORIES", font=SANS_B(8)), ay + 3),
           "18 MORE STORIES", font=SANS_B(8), fill=GREY)
    col_w = 340
    for i, item in enumerate(ALSO):
        col = 0 if i < 9 else 1
        row = i % 9
        x = ax + col * (col_w + 8)
        y = ay + 16 + row * 9
        # red number, dark text
        num, _, rest = item.partition("  ")
        d.text((x, y), num, font=SANS_B(8), fill=RED)
        d.text((x + 18, y), rest, font=SANS(8), fill=INK)

    # --- footer strip (972-992): what is NOT 3 December ---
    d.rectangle([MX, 972, W - MX, 992], outline=RED, width=1)
    flines = fit_lines(d, FOOTER, SANS(8), W - 2 * MX - 12, 2)
    text_block(d, MX + 6, 975, flines, SANS(8), INK, 9)

    # --- disclaimer (994-1006) ---
    d.text((MX, 996), "Every story above happened or was first reported on Thursday 3 December 2026 "
                      "(any time zone), except items tagged Wed/Mon. Scenes are drawn, not photographs.",
           font=SANS(8), fill=GREY)
    legend = "OFFICIAL · CONFIRMED 2+ · REPORTED 1 · CLAIM 1 side · FORECAST"
    d.text((W - MX - d.textlength(legend, font=SANS(8)), 996), legend,
           font=SANS(8), fill=GREY)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    img = build()
    img.save(out, optimize=True)
    size = os.path.getsize(out)
    print(f"wrote {out}: {img.size[0]}x{img.size[1]}, {size} bytes "
          f"({'OK' if size <= 1048576 else 'OVER 1 MiB'})")


if __name__ == "__main__":
    main()
