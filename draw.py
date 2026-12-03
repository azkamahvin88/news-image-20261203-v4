#!/usr/bin/env python3
"""Thursday 3 December 2026 - The World on One Day (v4).

Draws a one-page newspaper front page, 1024x1024, entirely in code with PIL.
32 stories from Thursday 3 December 2026, 12 regions, 14 drawn scenes
(3 heroes + 11 medium), a UTC timeline strip, a 6-number strip, a
"TONIGHT STILL TO COME" box, a world map with 13 numbered pins, an ALSO list
of 18 more stories, and an "EARLIER NEWS, NOT SHOWN AS DEC 3" footer strip.

Layout (1024x1024, margins 14):
  masthead 0-88 | timeline 88-114 | heroes 118-318 | medium rows
  324-488 / 494-658 / 664-828 | numbers 834-868 | map+ALSO 874-972 |
  footer 976-996 | disclaimer 998-1010.

Run:  python3 draw.py [out/entry.png]   (default: entry.png next to this file)
Deterministic: fixed palette, fixed geometry, no clock, no random, no network.
"""

import os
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


# ---------------------------------------------------------------- scenes
# Every scene fills its box, has a ground line, and leaves the top-right
# corner free for the number chip. No floating subjects, no empty sky.

def scene_kyiv(d, box):
    """Hero 1: Kyiv opera house at night, drones overhead, smoke columns,
    low orange glow on the street. The blast is a glow, never a wheel."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=SKY_NIGHT)
    # moon + stars on the LEFT (the chip owns the top-right corner)
    d.ellipse([x0 + 16, y0 + 8, x0 + 34, y0 + 26], fill=(235, 228, 190))
    for sx, sy in [(30, 14), (70, 26), (120, 10), (200, 22), (250, 12)]:
        d.ellipse([x0 + sx, y0 + sy, x0 + sx + 3, y0 + sy + 3], fill=WHITE)
    # drones: small dark shapes with a red light
    for dx, dy in [(60, 34), (150, 22), (230, 40)]:
        d.polygon([(x0 + dx, y0 + dy), (x0 + dx + 14, y0 + dy + 4),
                   (x0 + dx, y0 + dy + 8)], fill=(18, 18, 24))
        d.ellipse([x0 + dx + 5, y0 + dy + 2, x0 + dx + 9, y0 + dy + 6], fill=RED2)
    # opera house: cream facade, columns, pediment, lit windows
    hx, hw = x0 + 26, 190
    d.rectangle([hx, y0 + 52, hx + hw, y1 - 12], fill=(232, 220, 188))
    d.polygon([(hx - 8, y0 + 52), (hx + hw + 8, y0 + 52), (hx + hw // 2, y0 + 30)],
              fill=(214, 198, 158))
    for cx in range(hx + 14, hx + hw - 10, 30):
        d.rectangle([cx, y0 + 62, cx + 10, y1 - 12], fill=(206, 188, 146))
    windows(d, hx + 52, y0 + 62, 4, 2, 12, 12, 8)
    d.rectangle([hx + 82, y1 - 34, hx + 122, y1 - 12], fill=(90, 62, 40))
    # smoke columns rising from the right block
    for sx, sy, sr in [(x1 - 78, y0 + 46, 16), (x1 - 58, y0 + 30, 20), (x1 - 92, y0 + 62, 12)]:
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(120, 120, 128))
    # low orange glow on the street + small flame tongues
    d.ellipse([x1 - 110, y1 - 30, x1 - 20, y1 - 8], fill=ORANGE)
    d.ellipse([x1 - 96, y1 - 26, x1 - 34, y1 - 12], fill=YELLOW)
    d.polygon([(x1 - 84, y1 - 12), (x1 - 74, y1 - 30), (x1 - 64, y1 - 12)], fill=ORANGE)
    d.polygon([(x1 - 58, y1 - 12), (x1 - 50, y1 - 26), (x1 - 42, y1 - 12)], fill=RED2)
    ground(d, box)


def scene_train(d, box):
    """Hero 2: green armoured train on rails, Beijing hall, red carpet block."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(188, 210, 226))
    # mountains behind
    d.polygon([(x0, y0 + 62), (x0 + 70, y0 + 18), (x0 + 140, y0 + 62)], fill=(140, 168, 150))
    d.polygon([(x0 + 110, y0 + 62), (x0 + 190, y0 + 10), (x0 + 270, y0 + 62)], fill=(120, 152, 132))
    # Beijing hall with red roof, right side
    bx = x1 - 108
    d.rectangle([bx, y0 + 44, x1 - 14, y1 - 12], fill=(228, 214, 178))
    d.polygon([(bx - 8, y0 + 44), (x1 - 6, y0 + 44), (x1 - 60, y0 + 26)], fill=RED)
    for cx in range(bx + 12, x1 - 22, 22):
        d.rectangle([cx, y0 + 56, cx + 8, y1 - 12], fill=(198, 180, 140))
    # red carpet: solid block along the bottom right
    d.rectangle([x0 + 150, y1 - 26, x1 - 14, y1 - 12], fill=RED)
    # flags
    for fx in (x0 + 170, x0 + 250):
        d.rectangle([fx, y0 + 52, fx + 3, y1 - 26], fill=(90, 70, 50))
        d.polygon([(fx + 3, y0 + 52), (fx + 26, y0 + 58), (fx + 3, y0 + 64)], fill=RED)
    # the train: green cars on rails, sitting ON the ground
    ty = y1 - 52
    for i in range(3):
        cx = x0 + 12 + i * 78
        d.rectangle([cx, ty, cx + 72, ty + 26], fill=(38, 110, 62))
        d.rectangle([cx, ty, cx + 72, ty + 6], fill=(24, 84, 46))
        for wx in range(cx + 8, cx + 66, 16):
            d.rectangle([wx, ty + 9, wx + 10, ty + 19], fill=(250, 230, 140))
    # rails + sleepers + wheels
    d.rectangle([x0 + 6, ty + 30, x1 - 8, ty + 33], fill=(70, 70, 78))
    for sx in range(x0 + 10, x1 - 10, 18):
        d.rectangle([sx, ty + 28, sx + 8, ty + 36], fill=(52, 52, 58))
    for wx in range(x0 + 26, x1 - 20, 52):
        d.ellipse([wx, ty + 24, wx + 10, ty + 34], fill=(30, 30, 34))
    ground(d, box)


def scene_chart(d, box):
    """Hero 3: November temperature bar chart. A data-viz hero, like #1's."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(16, 26, 54))
    # y labels
    for lab, ly in [("2°C", 0.22), ("1.5°C", 0.48), ("1°C", 0.74)]:
        yy = y0 + int((y1 - y0 - 26) * ly) + 8
        d.text((x0 + 8, yy - 6), lab, font=SANS(9), fill=(170, 180, 205))
    # dashed red line at 2C
    y2 = y0 + int((y1 - y0 - 26) * 0.22) + 14
    for dx in range(x0 + 44, x1 - 12, 12):
        d.rectangle([dx, y2, dx + 7, y2 + 2], fill=RED2)
    # bars rising left to right; last bar red and tallest
    base = y1 - 18
    n = 13
    bw = (x1 - x0 - 60) // n
    for i in range(n):
        h = 14 + int(i * i * 0.55)
        bx = x0 + 46 + i * bw
        col = RED2 if i == n - 1 else (216, 164, 62) if i >= 9 else (150, 158, 110)
        d.rectangle([bx, base - h, bx + bw - 3, base], fill=col)
    d.text((x0 + 8, base + 2), "monthly temperature vs pre-industrial",
           font=SANS(8), fill=(170, 180, 205))
    # thermometer at right
    tx = x1 - 26
    d.rectangle([tx, y0 + 26, tx + 12, y1 - 30], fill=WHITE, outline=NAVY)
    d.rectangle([tx + 3, y0 + 40, tx + 9, y1 - 34], fill=RED)
    d.ellipse([tx - 5, y1 - 42, tx + 17, y1 - 20], fill=RED)


def scene_court_kr(d, box):
    """Panel 4: Seoul courthouse, gavel, Korean flag."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=SKY)
    hx, hw = x0 + 14, 150
    d.rectangle([hx, y0 + 34, hx + hw, y1 - 12], fill=(232, 220, 188))
    d.polygon([(hx - 6, y0 + 34), (hx + hw + 6, y0 + 34), (hx + hw // 2, y0 + 16)],
              fill=(206, 188, 146))
    for cx in range(hx + 12, hx + hw - 8, 26):
        d.rectangle([cx, y0 + 44, cx + 8, y1 - 12], fill=(198, 180, 140))
    windows(d, hx + 44, y0 + 46, 3, 1, 10, 10, 8)
    # gavel, lower right
    d.rectangle([x1 - 62, y1 - 40, x1 - 22, y1 - 28], fill=(120, 82, 40))
    d.rectangle([x1 - 52, y1 - 52, x1 - 32, y1 - 40], fill=(96, 62, 28))
    d.rectangle([x1 - 44, y1 - 28, x1 - 40, y1 - 12], fill=(120, 82, 40))
    # Korean flag on a pole, left
    d.rectangle([x0 + 8, y0 + 30, x0 + 11, y1 - 12], fill=(90, 70, 50))
    d.rectangle([x0 + 11, y0 + 30, x0 + 52, y0 + 52], fill=WHITE, outline=(180, 180, 180))
    d.ellipse([x0 + 26, y0 + 34, x0 + 38, y0 + 48], fill=RED)
    d.ellipse([x0 + 26, y0 + 41, x0 + 38, y0 + 48], fill=NAVY2)
    ground(d, box)


def scene_riyadh(d, box):
    """Panel 5: Riyadh skyline at night, tower with a thin smoke wisp."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(24, 32, 62))
    for sx, sy in [(20, 10), (60, 20), (120, 8), (180, 16), (210, 10)]:
        d.ellipse([x0 + sx, y0 + sy, x0 + sx + 2, y0 + sy + 2], fill=WHITE)
    # skyline blocks with lit windows
    for bx, bw, bh in [(0, 44, 46), (48, 34, 62), (86, 52, 38), (142, 40, 56), (186, 44, 42)]:
        d.rectangle([x0 + bx, y1 - 12 - bh, x0 + bx + bw, y1 - 12], fill=(52, 62, 92))
        for wy in range(y1 - 12 - bh + 6, y1 - 16, 12):
            for wx in range(x0 + bx + 5, x0 + bx + bw - 6, 11):
                if (wx + wy) % 3 == 0:
                    d.rectangle([wx, wy, wx + 4, wy + 5], fill=(250, 210, 90))
    # the hit tower: taller, with smoke wisp + orange spark at the top
    tx = x0 + 108
    d.rectangle([tx, y0 + 22, tx + 26, y1 - 12], fill=(72, 84, 118))
    for wy in range(y0 + 28, y1 - 16, 11):
        d.rectangle([tx + 5, wy, tx + 9, wy + 5], fill=(250, 210, 90))
        d.rectangle([tx + 16, wy + 4, tx + 20, wy + 9], fill=(250, 210, 90))
    d.ellipse([tx - 8, y0 + 8, tx + 10, y0 + 26], fill=(140, 140, 150))
    d.ellipse([tx + 2, y0 + 2, tx + 16, y0 + 16], fill=(170, 170, 180))
    d.ellipse([tx + 8, y0 + 16, tx + 18, y0 + 26], fill=ORANGE)
    ground(d, box, colour=(40, 44, 60))


def scene_gaza(d, box):
    """Panel 6: flooded tent camp in the rain."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(96, 110, 138))
    # rain diagonals
    for rx in range(x0 + 6, x1 - 6, 16):
        d.line([(rx, y0 + 4), (rx - 6, y0 + 22)], fill=(200, 210, 230), width=1)
        d.line([(rx + 8, y0 + 30), (rx + 2, y0 + 48)], fill=(200, 210, 230), width=1)
    # tents: triangles on a flooded ground
    for tx, tw, col in [(8, 64, (214, 200, 160)), (76, 72, (190, 178, 140)), (152, 60, (222, 208, 170))]:
        d.polygon([(x0 + tx, y1 - 12), (x0 + tx + tw // 2, y1 - 52),
                   (x0 + tx + tw, y1 - 12)], fill=col)
        d.line([(x0 + tx + tw // 2, y1 - 52), (x0 + tx + tw // 2, y1 - 12)],
               fill=(120, 100, 70), width=2)
    # flood water with reflections
    d.rectangle([x0, y1 - 14, x1, y1], fill=(70, 96, 130))
    for wx in range(x0 + 10, x1 - 10, 26):
        d.line([(wx, y1 - 7), (wx + 14, y1 - 7)], fill=(160, 190, 220), width=1)


def scene_boat(d, box):
    """Panel 7: migrant boat on the waves, life ring, sun."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(150, 190, 222))
    d.ellipse([x1 - 40, y0 + 8, x1 - 18, y0 + 30], fill=(245, 220, 120))
    # sea: layered wave bands
    for wy, col in [(y1 - 40, (52, 110, 168)), (y1 - 26, (38, 96, 152)), (y1 - 12, (28, 84, 140))]:
        d.rectangle([x0, wy, x1, y1], fill=col)
        for wx in range(x0 + 4, x1 - 8, 22):
            d.arc([wx, wy - 4, wx + 14, wy + 6], 200, 340, fill=WHITE, width=2)
    # boat hull + people dots
    d.polygon([(x0 + 34, y1 - 44), (x0 + 190, y1 - 44), (x0 + 172, y1 - 22),
               (x0 + 52, y1 - 22)], fill=(122, 84, 44))
    d.rectangle([x0 + 60, y1 - 58, x0 + 164, y1 - 44], fill=(96, 64, 34))
    for px in range(x0 + 70, x0 + 160, 16):
        d.ellipse([px, y1 - 68, px + 7, y1 - 61], fill=(40, 32, 24))
    # life ring floating right
    d.ellipse([x1 - 34, y1 - 52, x1 - 12, y1 - 30], outline=ORANGE, width=4)
    d.ellipse([x1 - 27, y1 - 45, x1 - 19, y1 - 37], outline=ORANGE, width=3)


def scene_haiti(d, box):
    """Panel 8: armoured vehicle on a street, town behind, sun."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(178, 204, 228))
    d.ellipse([x1 - 44, y0 + 8, x1 - 20, y0 + 32], fill=(245, 220, 120))
    # town blocks behind
    for bx, bw, bh, col in [(0, 52, 34, (196, 182, 150)), (56, 44, 48, (176, 160, 128)),
                            (104, 58, 30, (206, 192, 158)), (166, 50, 44, (182, 168, 136))]:
        d.rectangle([x0 + bx, y1 - 12 - bh, x0 + bx + bw, y1 - 12], fill=col)
        for wy in range(y1 - 12 - bh + 5, y1 - 16, 10):
            for wx in range(x0 + bx + 5, x0 + bx + bw - 5, 11):
                if (wx + wy) % 4 == 0:
                    d.rectangle([wx, wy, wx + 4, wy + 5], fill=(90, 78, 60))
    # armoured vehicle: green box, turret, big wheels, on the ground
    vy = y1 - 46
    d.rectangle([x0 + 46, vy, x0 + 176, vy + 22], fill=(58, 96, 52))
    d.rectangle([x0 + 96, vy - 12, x0 + 140, vy], fill=(48, 82, 44))
    d.rectangle([x0 + 116, vy - 18, x0 + 122, vy - 12], fill=(40, 70, 38))
    d.rectangle([x0 + 56, vy + 5, x0 + 74, vy + 13], fill=(190, 210, 220))
    d.rectangle([x0 + 146, vy + 5, x0 + 164, vy + 13], fill=(190, 210, 220))
    for wx in (x0 + 62, x0 + 106, x0 + 150):
        d.ellipse([wx, vy + 18, wx + 18, vy + 36], fill=(28, 28, 30))
        d.ellipse([wx + 5, vy + 23, wx + 13, vy + 31], fill=(110, 110, 116))
    ground(d, box)


def scene_nepal(d, box):
    """Panel 9: Himalayan peaks, flood river, houses at the valley floor."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(170, 198, 226))
    # peaks with snow caps
    d.polygon([(x0, y1 - 12), (x0 + 52, y0 + 12), (x0 + 110, y1 - 12)], fill=(110, 128, 150))
    d.polygon([(x0 + 34, y0 + 28), (x0 + 52, y0 + 12), (x0 + 70, y0 + 28)], fill=WHITE)
    d.polygon([(x0 + 84, y1 - 12), (x0 + 150, y0 + 4), (x0 + 216, y1 - 12)], fill=(92, 110, 134))
    d.polygon([(x0 + 132, y0 + 22), (x0 + 150, y0 + 4), (x0 + 168, y0 + 22)], fill=WHITE)
    # flood river, muddy brown-blue, with houses on its banks
    d.polygon([(x0, y1 - 12), (x0 + 60, y1 - 44), (x0 + 130, y1 - 44), (x1, y1 - 12)],
              fill=(96, 128, 150))
    for hx, hw, col in [(14, 30, (196, 120, 80)), (52, 26, (170, 100, 70)), (180, 32, (204, 130, 84))]:
        d.rectangle([x0 + hx, y1 - 40, x0 + hx + hw, y1 - 12], fill=col)
        d.polygon([(x0 + hx - 3, y1 - 40), (x0 + hx + hw // 2, y1 - 52),
                   (x0 + hx + hw + 3, y1 - 40)], fill=(120, 70, 50))
    for wx in range(x0 + 90, x1 - 20, 24):
        d.line([(wx, y1 - 24), (wx + 14, y1 - 24)], fill=(200, 220, 235), width=1)


def scene_famine(d, box):
    """Panel 10: cracked dry earth under a harsh sun."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(232, 190, 120))
    d.ellipse([x1 - 52, y0 + 6, x1 - 14, y0 + 44], fill=(240, 150, 40))
    d.ellipse([x1 - 44, y0 + 14, x1 - 22, y0 + 36], fill=(250, 190, 80))
    # cracked ground
    d.rectangle([x0, y1 - 46, x1, y1], fill=(178, 128, 74))
    for cx, cy, cw, ch in [(20, y1 - 40, 40, 8), (80, y1 - 34, 52, 10), (150, y1 - 42, 44, 8),
                           (40, y1 - 20, 60, 8), (120, y1 - 16, 56, 9)]:
        d.polygon([(x0 + cx, cy), (x0 + cx + cw // 2, cy + ch), (x0 + cx + cw, cy)],
                  fill=(140, 92, 48))
    # a lone dry tree + empty bowl
    d.rectangle([x0 + 30, y1 - 66, x0 + 36, y1 - 40], fill=(110, 76, 40))
    d.line([(x0 + 33, y1 - 66), (x0 + 16, y1 - 78)], fill=(110, 76, 40), width=3)
    d.line([(x0 + 33, y1 - 66), (x0 + 50, y1 - 80)], fill=(110, 76, 40), width=3)
    d.ellipse([x1 - 66, y1 - 26, x1 - 30, y1 - 12], fill=(120, 88, 60))
    d.ellipse([x1 - 60, y1 - 24, x1 - 36, y1 - 16], fill=(150, 112, 74))


def scene_malaysia(d, box):
    """Panel 11: Kuala Lumpur courthouse, Malaysian flag, scales of justice."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=SKY)
    hx, hw = x0 + 14, 150
    d.rectangle([hx, y0 + 34, hx + hw, y1 - 12], fill=(232, 220, 188))
    d.polygon([(hx - 6, y0 + 34), (hx + hw + 6, y0 + 34), (hx + hw // 2, y0 + 16)],
              fill=(206, 188, 146))
    for cx in range(hx + 12, hx + hw - 8, 26):
        d.rectangle([cx, y0 + 44, cx + 8, y1 - 12], fill=(198, 180, 140))
    windows(d, hx + 44, y0 + 46, 3, 1, 10, 10, 8)
    # Malaysian flag: red/white stripes + blue canton with yellow crescent
    d.rectangle([x1 - 66, y0 + 22, x1 - 16, y0 + 46], fill=WHITE)
    for sy in range(4):
        d.rectangle([x1 - 66, y0 + 22 + sy * 6, x1 - 16, y0 + 25 + sy * 6], fill=RED)
    d.rectangle([x1 - 66, y0 + 22, x1 - 40, y0 + 38], fill=NAVY2)
    d.ellipse([x1 - 60, y0 + 25, x1 - 48, y0 + 35], fill=YELLOW)
    d.rectangle([x1 - 62, y0 + 16, x1 - 59, y1 - 12], fill=(90, 70, 50))
    # scales of justice, small, lower left of the flag
    d.rectangle([x1 - 52, y1 - 34, x1 - 49, y1 - 12], fill=(90, 70, 50))
    d.line([(x1 - 62, y1 - 34), (x1 - 39, y1 - 34)], fill=(90, 70, 50), width=2)
    d.polygon([(x1 - 62, y1 - 34), (x1 - 58, y1 - 24), (x1 - 54, y1 - 34)], fill=(150, 120, 60))
    d.polygon([(x1 - 47, y1 - 34), (x1 - 43, y1 - 24), (x1 - 39, y1 - 34)], fill=(150, 120, 60))
    ground(d, box)


def scene_forthood(d, box):
    """Panel 12: US courthouse with columns, American flag, gavel."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=SKY)
    hx, hw = x0 + 14, 150
    d.rectangle([hx, y0 + 34, hx + hw, y1 - 12], fill=(226, 214, 184))
    d.polygon([(hx - 6, y0 + 34), (hx + hw + 6, y0 + 34), (hx + hw // 2, y0 + 16)],
              fill=(200, 182, 142))
    for cx in range(hx + 12, hx + hw - 8, 26):
        d.rectangle([cx, y0 + 44, cx + 8, y1 - 12], fill=(192, 174, 136))
    windows(d, hx + 44, y0 + 46, 3, 1, 10, 10, 8)
    # US flag on a pole, right
    d.rectangle([x1 - 60, y0 + 18, x1 - 57, y1 - 12], fill=(90, 70, 50))
    for sy in range(4):
        d.rectangle([x1 - 57, y0 + 18 + sy * 6, x1 - 14, y0 + 21 + sy * 6], fill=RED)
        d.rectangle([x1 - 57, y0 + 21 + sy * 6, x1 - 14, y0 + 24 + sy * 6], fill=WHITE)
    d.rectangle([x1 - 57, y0 + 18, x1 - 36, y0 + 30], fill=NAVY2)
    for sx in range(x1 - 54, x1 - 38, 5):
        for sy in range(y0 + 21, y0 + 29, 4):
            d.ellipse([sx, sy, sx + 1, sy + 1], fill=WHITE)
    # gavel, lower left
    d.rectangle([x0 + 20, y1 - 38, x0 + 56, y1 - 26], fill=(120, 82, 40))
    d.rectangle([x0 + 30, y1 - 50, x0 + 46, y1 - 38], fill=(96, 62, 28))
    ground(d, box)


def scene_clipper(d, box):
    """Panel 13: Europa Clipper spacecraft slingshotting past Earth."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(10, 16, 40))
    for sx, sy in [(16, 10), (44, 26), (90, 8), (150, 18), (196, 12), (120, 34), (60, 44)]:
        d.ellipse([x0 + sx, y0 + sy, x0 + sx + 2, y0 + sy + 2], fill=WHITE)
    # Earth, big, lower left — fully inside the scene box
    d.ellipse([x0 + 8, y0 + 26, x0 + 62, y0 + 80], fill=(52, 110, 180))
    d.ellipse([x0 + 18, y0 + 36, x0 + 40, y0 + 54], fill=(70, 150, 90))
    d.ellipse([x0 + 36, y0 + 58, x0 + 54, y0 + 72], fill=(70, 150, 90))
    d.arc([x0 + 8, y0 + 26, x0 + 62, y0 + 80], 300, 60, fill=(150, 200, 240), width=3)
    # trajectory arc — bbox kept inside the scene
    d.arc([x0 + 20, y0 - 8, x1 + 30, y1 - 2], 250, 20, fill=(200, 210, 230), width=2)
    # spacecraft: silver body + two solar panels, upper right
    sx, sy = x1 - 96, y0 + 26
    d.rectangle([sx, sy, sx + 34, sy + 16], fill=(200, 205, 215))
    d.rectangle([sx - 26, sy + 4, sx, sy + 12], fill=(40, 90, 160))
    d.rectangle([sx + 34, sy + 4, sx + 60, sy + 12], fill=(40, 90, 160))
    d.polygon([(sx + 34, sy + 4), (sx + 44, sy - 6), (sx + 44, sy + 2)], fill=(220, 225, 235))
    d.ellipse([sx + 12, sy + 5, sx + 22, sy + 11], fill=RED2)


def scene_parliament(d, box):
    """Panel 14: Indian parliament with dome, ballot box in front."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=SKY)
    hx, hw = x0 + 14, 150
    d.rectangle([hx, y0 + 40, hx + hw, y1 - 12], fill=(228, 210, 170))
    d.ellipse([hx + hw // 2 - 22, y0 + 14, hx + hw // 2 + 22, y0 + 44], fill=(196, 164, 110))
    d.rectangle([hx + hw // 2 - 3, y0 + 6, hx + hw // 2 + 3, y0 + 16], fill=(150, 120, 70))
    for cx in range(hx + 12, hx + hw - 8, 24):
        d.rectangle([cx, y0 + 50, cx + 8, y1 - 12], fill=(198, 178, 138))
    windows(d, hx + 40, y0 + 52, 3, 1, 10, 10, 8)
    # ballot box + ballot slip, lower right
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
    ground(d, box)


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

# Rough equirectangular continent blobs, hand-placed (not a traced map).
CONTINENTS = [
    # North America
    [(8, 18), (30, 8), (58, 10), (78, 18), (72, 30), (48, 34), (30, 30), (14, 26)],
    # South America
    [(52, 52), (72, 50), (84, 62), (76, 82), (62, 74), (52, 62)],
    # Europe
    [(128, 12), (150, 8), (162, 16), (152, 26), (134, 24)],
    # Africa
    [(128, 34), (152, 32), (168, 40), (162, 62), (146, 66), (132, 52)],
    # Asia
    [(164, 8), (210, 6), (252, 12), (258, 26), (232, 34), (200, 30), (178, 22)],
    # SE Asia islands
    [(218, 44), (232, 42), (238, 50), (224, 54)],
    # Australia
    [(228, 66), (256, 64), (260, 76), (236, 78)],
]


def draw_map(d, x, y, w, h, pins):
    """World map: grey land blobs on a pale sea, red numbered pins."""
    d.rectangle([x, y, x + w, y + h], fill=(228, 232, 226), outline=BORDER)
    d.text((x + 6, y + 3), "THE DAY ON THE MAP", font=SANS_B(9), fill=RED)
    d.text((x + w - 6 - d.textlength("13 PINS · 1 GLOBAL STORY", font=SANS_B(8)),
            y + 4), "13 PINS · 1 GLOBAL STORY", font=SANS_B(8), fill=GREY)

    def proj(lon, lat):
        px = x + 8 + (lon + 170) / 360.0 * (w - 16)
        py = y + 16 + (75 - lat) / 130.0 * (h - 22)
        return px, py

    for poly in CONTINENTS:
        pts = [proj(-170 + (px / 270.0) * 360, 75 - (py / 100.0) * 130) for px, py in poly]
        d.polygon(pts, fill=(196, 198, 186), outline=(170, 172, 160))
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
