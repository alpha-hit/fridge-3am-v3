#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- The Pickle Jar Jailbreak.

A program that writes ONE image: the inside of a fridge at 3 a.m.,
where the food is living its secret night life.

The joke: the pickle jar has tipped over and the pickles are escaping.
The glass jar lies on its side, lid off, brine puddling on the shelf --
and the pickles are marching out in a chain, one lookout posted at the
jar mouth in a little red bandana, the rest waddling toward a cheese
slice they have propped up as a ramp, sliding down to the fridge floor
to celebrate their freedom. The milk carton sleeps through it all; the
eggs stare. A small wall clock reads 3:00. One frame, one gag, readable
at thumbnail size: big tipped jar, green pickle chain, yellow ramp.

Everything is drawn in code with the Python standard library only
(no Pillow, no third-party imports): a small software rasterizer
(rects, ellipses, rotated ellipses, polygons, thick lines, a tiny
bitmap font) plus a hand-rolled PNG encoder (zlib + struct). No
external assets, no network, no randomness. Running `python3 main.py`
always writes the exact same PNG bytes (fixed geometry, fixed palette).

The output goes to $MAKEFUN_OUTPUT_DIR when set (the grader sets it
to /output and runs from a read-only working directory), otherwise
to the current directory. The file is chmodded 0644 before exit.

Entry for make.fun's "One Image: The Fridge at 3 A.M." bounty.
Round 2 polish: fresh concept after round 1 ("Night-Shift Butter")
ranked 2731 of 2742.
"""

import argparse
import hashlib
import math
import os
import struct
import zlib

W, H = 1024, 1024
OUT_NAME = "fridge-3am.png"

# ---------------------------------------------------------------- palette
DEEP_TOP = (13, 42, 58)        # fridge interior, top
DEEP_BOT = (5, 17, 27)         # fridge interior, bottom
WALL = (22, 58, 76)            # back wall panel
WALL_EDGE = (34, 80, 102)
SHELF = (46, 96, 120)
SHELF_EDGE = (70, 130, 158)
GLOW = (255, 214, 130)         # warm fridge-light
GLOW_SOFT = (255, 232, 170)
GLASS = (178, 208, 204)        # pickle jar glass
GLASS_DARK = (120, 155, 150)
GLASS_HI = (225, 240, 236)
BRINE = (168, 196, 110)
PICKLE = (96, 158, 62)         # pickle green
PICKLE_DARK = (62, 112, 38)
PICKLE_LIGHT = (140, 196, 96)
BANDANA = (196, 52, 52)
CHEESE = (250, 198, 70)
CHEESE_DARK = (214, 158, 40)
CHEESE_HOLE = (232, 178, 52)
INK = (24, 24, 28)
WHITE = (255, 255, 255)
MILK = (240, 244, 246)
MILK_BLUE = (90, 140, 190)
EGG = (250, 240, 210)
PLATE = (226, 234, 238)


# ---------------------------------------------------------------- canvas
class Canvas:
    """A plain RGB canvas with a small software rasterizer."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pix = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pix[i] = col[0]
            self.pix[i + 1] = col[1]
            self.pix[i + 2] = col[2]

    def blend(self, x, y, col, alpha):
        if alpha <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        if alpha >= 255:
            self.set(x, y, col)
            return
        i = (y * self.w + x) * 3
        a = alpha / 255.0
        self.pix[i] = int(self.pix[i] + (col[0] - self.pix[i]) * a + 0.5)
        self.pix[i + 1] = int(self.pix[i + 1] + (col[1] - self.pix[i + 1]) * a + 0.5)
        self.pix[i + 2] = int(self.pix[i + 2] + (col[2] - self.pix[i + 2]) * a + 0.5)

    def hline(self, x0, x1, y, col):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        for _ in range(x1 - x0 + 1):
            self.pix[i] = col[0]
            self.pix[i + 1] = col[1]
            self.pix[i + 2] = col[2]
            i += 3

    def rect(self, x0, y0, x1, y1, col):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.hline(x0, x1, y, col)

    def disc(self, cx, cy, r, col):
        r = int(r)
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, y, col)

    def disc_blend(self, cx, cy, r, col, alpha):
        r = int(r)
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            for x in range(cx - dx, cx + dx + 1):
                self.blend(x, y, col, alpha)

    def ellipse(self, box, col, outline=None, width=1):
        x0, y0, x1, y1 = [int(v) for v in box]
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = int(rx * math.sqrt(1 - t * t))
            self.hline(int(cx - dx), int(cx + dx), y, col)
        if outline is not None:
            self.ellipse_outline(box, outline, width)

    def ellipse_outline(self, box, col, width=1):
        x0, y0, x1, y1 = [int(v) for v in box]
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        steps = int(2 * math.pi * max(rx, ry)) + 8
        for s in range(steps + 1):
            a = 2 * math.pi * s / steps
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            self.disc(x, y, max(1, width // 2), col)

    def arc(self, box, start_deg, end_deg, col, width=1):
        x0, y0, x1, y1 = [int(v) for v in box]
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        start = math.radians(start_deg)
        end = math.radians(end_deg)
        if end <= start:
            end += 2 * math.pi
        steps = max(8, int((end - start) * max(rx, ry)))
        for s in range(steps + 1):
            a = start + (end - start) * s / steps
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            self.disc(x, y, max(1, width // 2), col)

    def polygon(self, points, col):
        pts = [(int(x), int(y)) for x, y in points]
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), y, col)

    def polygon_blend(self, points, col, alpha):
        pts = [(int(x), int(y)) for x, y in points]
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(math.ceil(xs[k])), int(math.floor(xs[k + 1])) + 1):
                    self.blend(x, y, col, alpha)

    def rellipse(self, cx, cy, rx, ry, deg, col, outline=None, width=1):
        """Filled ellipse rotated by deg (clockwise) around (cx, cy)."""
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for s in range(28):
            t = 2 * math.pi * s / 28
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, col)
        if outline is not None:
            for s in range(28):
                t = 2 * math.pi * s / 28
                ex, ey = rx * math.cos(t), ry * math.sin(t)
                x = int(cx + ex * ca - ey * sa)
                y = int(cy + ex * sa + ey * ca)
                self.disc(x, y, max(1, width // 2), outline)

    def rounded_rect(self, box, radius, col, outline=None, width=1):
        x0, y0, x1, y1 = [int(v) for v in box]
        r = int(radius)
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            dy = 0
            if y < y0 + r:
                dy = (y0 + r) - y
            elif y > y1 - r:
                dy = y - (y1 - r)
            if dy >= r:
                continue
            dx = int(math.sqrt(max(0, r * r - dy * dy))) if dy else r
            if y0 + r <= y <= y1 - r:
                self.hline(x0, x1, y, col)
            else:
                self.hline(x0 + r - dx, x1 - r + dx, y, col)
        if outline is not None:
            for y in range(y0, y0 + width):
                self.hline(x0 + r, x1 - r, y, outline)
                self.hline(x0 + r, x1 - r, y1 - y + y0, outline)
            for x in range(x0, x0 + width):
                self.rect(x, y0 + r, x, y1 - r, outline)
                self.rect(x1 - x + x0, y0 + r, x1 - x + x0, y1 - r, outline)
            for (ccx, ccy, a0, a1) in ((x0 + r, y0 + r, 180, 270),
                                       (x1 - r, y0 + r, 270, 360),
                                       (x0 + r, y1 - r, 90, 180),
                                       (x1 - r, y1 - r, 0, 90)):
                self.arc([ccx - r, ccy - r, ccx + r, ccy + r],
                         a0, a1, outline, width)

    def line(self, x0, y0, x1, y1, col, width=1):
        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist * 2) + 1)
        rad = max(1, width // 2)
        for s in range(steps + 1):
            t = s / steps
            self.disc(int(x0 + dx * t), int(y0 + dy * t), rad, col)


# ---------------------------------------------------------------- bitmap font
# Tiny 5x7 bitmap font: only the characters this image needs.
FONT = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    ":": ["00000", "00100", "00000", "00000", "00000", "00100", "00000"],
    "z": ["00000", "00000", "11111", "00010", "00100", "01000", "11111"],
}


def draw_text(cv, cx, cy, text, scale, col):
    """Draw text centred on (cx, cy) with the bitmap font."""
    widths = [5 * scale + scale for _ in text]
    total = sum(widths) - scale
    x = cx - total // 2
    top = cy - (7 * scale) // 2
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            x += 6 * scale
            continue
        for row, bits in enumerate(glyph):
            for col_i, bit in enumerate(bits):
                if bit == "1":
                    cv.rect(x + col_i * scale, top + row * scale,
                            x + col_i * scale + scale - 1,
                            top + row * scale + scale - 1, col)
        x += 6 * scale


# ---------------------------------------------------------------- PNG encoder
def write_png(path, cv):
    """Encode the canvas as a PNG (filter 0, zlib) and write it."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.pix[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    return hashlib.sha256(png).hexdigest()

# ---------------------------------------------------------------- scene
def rot(cx, cy, dx, dy, deg):
    """Rotate local offset (dx, dy) by deg clockwise around (cx, cy)."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)


def eye(cv, cx, cy, r, look_dx=0, look_dy=0):
    """A wide, excited eye."""
    cv.ellipse([cx - r, cy - r, cx + r, cy + r], WHITE, outline=INK, width=2)
    px, py = cx + look_dx, cy + look_dy
    pr = max(2, int(r * 0.45))
    cv.ellipse([px - pr, py - pr, px + pr, py + pr], INK)
    hr = max(1, int(r * 0.2))
    cv.ellipse([px - hr, py - int(r * 0.3), px + hr, py], WHITE)


def draw_pickle(cv, cx, cy, rx, ry, deg=0, bandana=False, arms=None,
                legs=False, look=1):
    """One escaping pickle: bumpy green body, stripes, face, limbs."""
    cv.rellipse(cx, cy, rx, ry, deg, PICKLE, outline=PICKLE_DARK, width=3)
    # Bumps along the top edge.
    for bx, by in ((-0.55, -0.72), (0.0, -0.85), (0.55, -0.72)):
        px, py = rot(cx, cy, bx * rx, by * ry, deg)
        cv.disc(int(px), int(py), max(3, int(ry * 0.22)), PICKLE_LIGHT)
    # Two dark stripes across the body.
    for sx in (-0.35, 0.3):
        x0, y0 = rot(cx, cy, sx * rx, -ry * 0.55, deg)
        x1, y1 = rot(cx, cy, sx * rx, ry * 0.55, deg)
        cv.line(int(x0), int(y0), int(x1), int(y1), PICKLE_DARK, width=3)
    # Face: two eyes and a smile. Vertical pickles get a face near the
    # top (eyes side by side); horizontal pickles get a face on the
    # front (+x) end (eyes one above the other).
    if ry > rx:
        ex, ey = rot(cx, cy, -rx * 0.35, -ry * 0.45, deg)
        eye(cv, int(ex), int(ey), max(5, int(rx * 0.3)), look_dx=2 * look)
        ex2, ey2 = rot(cx, cy, rx * 0.35, -ry * 0.45, deg)
        eye(cv, int(ex2), int(ey2), max(5, int(rx * 0.3)), look_dx=2 * look)
        mx, my = rot(cx, cy, 0, -ry * 0.12, deg)
        cv.arc([int(mx) - 12, int(my) - 8, int(mx) + 12, int(my) + 10],
               20, 160, INK, width=3)
    else:
        ex, ey = rot(cx, cy, rx * 0.35, -ry * 0.25, deg)
        eye(cv, int(ex), int(ey), max(5, int(ry * 0.3)), look_dx=2 * look)
        ex2, ey2 = rot(cx, cy, rx * 0.35, ry * 0.28, deg)
        eye(cv, int(ex2), int(ey2), max(5, int(ry * 0.3)), look_dx=2 * look)
        mx, my = rot(cx, cy, rx * 0.55, ry * 0.05, deg)
        cv.arc([int(mx) - 12, int(my) - 8, int(mx) + 12, int(my) + 10],
               20, 160, INK, width=3)
    # Bandana for the lookout.
    if bandana:
        tx, ty = rot(cx, cy, -rx * 0.15, -ry * 0.95, deg)
        tx, ty = int(tx), int(ty)
        cv.polygon([(tx - 16, ty + 4), (tx + 16, ty + 4), (tx, ty - 16)],
                   BANDANA)
        cv.polygon([(tx + 14, ty), (tx + 26, ty - 8), (tx + 22, ty + 6)],
                   BANDANA)
    # Arms.
    if arms == "point":
        ax, ay = rot(cx, cy, rx * 0.9, 0, deg)
        cv.line(int(ax), int(ay), int(ax) + 34, int(ay) - 6,
                PICKLE_DARK, width=6)
    elif arms == "cheer":
        for sgn in (-1, 1):
            ax, ay = rot(cx, cy, sgn * rx * 0.55, -ry * 0.7, deg)
            cv.line(int(ax), int(ay), int(ax) + sgn * 16,
                    int(ay) - 22, PICKLE_DARK, width=6)
    elif arms == "up":
        ax, ay = rot(cx, cy, 0, -ry * 0.9, deg)
        cv.line(int(ax), int(ay), int(ax) - 4, int(ay) - 20,
                PICKLE_DARK, width=6)
        cv.line(int(ax), int(ay), int(ax) + 10, int(ay) - 18,
                PICKLE_DARK, width=6)
    # Little legs, marching on the shelf.
    if legs:
        for sgn in (-1, 1):
            lx, ly = rot(cx, cy, sgn * rx * 0.4, ry * 0.85, deg)
            cv.line(int(lx), int(ly), int(lx) + sgn * 4,
                    int(ly) + 14, PICKLE_DARK, width=5)


def draw_background(cv):
    """Dark fridge interior, back wall, warm light wash."""
    for y in range(H):
        t = y / (H - 1)
        col = tuple(int(DEEP_TOP[i] + (DEEP_BOT[i] - DEEP_TOP[i]) * t)
                    for i in range(3))
        cv.hline(0, W - 1, y, col)
    cv.rounded_rect([70, 60, W - 70, H - 60], 36, WALL,
                    outline=WALL_EDGE, width=4)
    for r, a in ((430, 26), (330, 34), (230, 46), (140, 60)):
        cv.disc_blend(512, 120, r, (255, 220, 140), a)


def draw_light(cv):
    """The fridge light: a glowing bulb hanging top-centre."""
    cv.line(512, 60, 512, 108, (10, 20, 30), width=6)
    for r, a in ((120, 30), (85, 55), (55, 90)):
        cv.disc_blend(512, 132, r, (255, 222, 140), a)
    cv.rounded_rect([492, 100, 532, 128], 6, (60, 66, 72))
    cv.ellipse([478, 122, 546, 190], GLOW, outline=(255, 240, 190), width=3)
    cv.ellipse([496, 136, 528, 168], GLOW_SOFT)


def draw_clock(cv):
    """Tiny wall clock reading 3:00 -- the only text in the image."""
    cv.rounded_rect([800, 92, 928, 150], 12, (10, 24, 34),
                    outline=(90, 140, 170), width=3)
    draw_text(cv, 864, 121, "3:00", 5, (140, 230, 190))


def draw_shelf(cv, y):
    """A glass shelf bar with a highlight."""
    cv.rounded_rect([70, y, W - 70, y + 26], 10, SHELF)
    cv.line(78, y + 5, W - 78, y + 5, SHELF_EDGE, width=3)


def draw_milk_carton(cv):
    """A milk carton dozing on the top shelf (background character)."""
    x0, y0 = 150, 300
    cv.rounded_rect([x0, y0, x0 + 110, y0 + 170], 10, MILK,
                    outline=(180, 190, 198), width=3)
    cv.polygon([(x0, y0), (x0 + 110, y0), (x0 + 88, y0 - 42),
                (x0 + 22, y0 - 42)], MILK)
    cv.line(x0 + 22, y0 - 42, x0 + 88, y0 - 42, (150, 160, 170), width=4)
    cv.line(x0, y0, x0 + 22, y0 - 42, (180, 190, 198), width=3)
    cv.line(x0 + 110, y0, x0 + 88, y0 - 42, (180, 190, 198), width=3)
    cv.rect(x0, y0 + 60, x0 + 110, y0 + 118, MILK_BLUE)
    cv.ellipse([x0 + 38, y0 + 72, x0 + 72, y0 + 106], WHITE)
    # Closed, sleeping eyes (two little curves) and small "z"s.
    cv.arc([x0 + 26, y0 + 26, x0 + 48, y0 + 44], 200, 340, INK, width=3)
    cv.arc([x0 + 62, y0 + 26, x0 + 84, y0 + 44], 200, 340, INK, width=3)
    draw_text(cv, x0 + 124, y0 - 22, "z", 3, (170, 200, 220))
    draw_text(cv, x0 + 138, y0 - 50, "z", 3, (140, 175, 200))


def draw_eggs(cv):
    """An egg carton on the top shelf, eggs peeking out, watching."""
    x0, y0 = 700, 330
    cv.rounded_rect([x0, y0 + 60, x0 + 210, y0 + 140], 12, (206, 178, 132),
                    outline=(160, 132, 92), width=3)
    for ex in (x0 + 22, x0 + 92, x0 + 162):
        cv.ellipse([ex, y0, ex + 52, y0 + 74], EGG,
                   outline=(200, 184, 150), width=2)
        # One eye each, all staring down at the jailbreak.
        cv.ellipse([ex + 16, y0 + 26, ex + 30, y0 + 40], INK)
        cv.ellipse([ex + 19, y0 + 29, ex + 25, y0 + 35], WHITE)


def draw_jar(cv):
    """The pickle jar, tipped on its side, lid off, pickles inside."""
    # Jar body lying horizontally, closed end left, mouth right.
    cv.rounded_rect([120, 640, 430, 790], 34, GLASS,
                    outline=GLASS_DARK, width=4)
    # Pickles visible through the glass, stacked inside the jar.
    for (px, py, prx, pry) in ((200, 690, 62, 26), (290, 730, 66, 26),
                               (210, 755, 58, 24), (330, 680, 56, 24)):
        cv.ellipse([px - prx, py - pry, px + prx, py + pry], PICKLE_DARK)
        cv.ellipse([px - prx + 8, py - pry + 6, px + prx - 8, py + pry - 6],
                   PICKLE)
        cv.line(px - 20, py - 10, px - 20, py + 10, PICKLE_DARK, width=3)
        cv.line(px + 18, py - 10, px + 18, py + 10, PICKLE_DARK, width=3)
    # Glass highlight: a pale diagonal shine across the jar.
    cv.polygon_blend([(170, 650), (230, 650), (180, 785), (140, 785)],
                     GLASS_HI, 90)
    # The mouth: a darker rim ring at the right end.
    cv.ellipse([408, 648, 448, 782], GLASS_DARK)
    cv.ellipse([418, 662, 440, 768], (30, 50, 44))
    # Brine puddle spilling from the mouth onto the shelf.
    cv.ellipse([440, 800, 620, 846], BRINE)
    cv.ellipse([470, 812, 590, 838], (188, 212, 130))
    # The lid, flung off, lying on the shelf left of the jar.
    cv.ellipse([84, 814, 156, 846], (150, 160, 150),
               outline=(100, 110, 110), width=3)
    cv.ellipse([96, 822, 144, 838], (110, 120, 120))


def draw_cheese_ramp(cv):
    """A cheese slice propped as a ramp from the shelf to the floor."""
    cv.polygon([(806, 850), (884, 850), (962, 952), (888, 958)],
               CHEESE)
    # Holes in the cheese.
    for (hx, hy, hr) in ((856, 884, 12), (884, 912, 9), (916, 938, 11)):
        cv.disc(hx, hy, hr, CHEESE_HOLE)
    # Edge of the slice.
    cv.line(806, 850, 962, 952, CHEESE_DARK, width=4)
    cv.line(884, 850, 888, 958, CHEESE_DARK, width=4)


def draw_jailbreak(cv):
    """The escape chain: lookout, marchers, slider, celebrators."""
    # Lookout posted at the jar mouth, bandana on, pointing the way.
    draw_pickle(cv, 470, 700, 26, 56, deg=0, bandana=True, arms="point")
    # The marching chain along the shelf toward the ramp.
    draw_pickle(cv, 560, 802, 36, 23, legs=True)
    draw_pickle(cv, 640, 806, 33, 21, legs=True)
    draw_pickle(cv, 716, 802, 36, 23, legs=True)
    draw_pickle(cv, 782, 806, 30, 20, legs=True)
    # One pickle sliding down the cheese ramp, arms up.
    draw_pickle(cv, 905, 898, 30, 20, deg=38, arms="up")
    # Two escapees celebrating on the fridge floor.
    draw_pickle(cv, 700, 928, 32, 22, arms="cheer", legs=True)
    draw_pickle(cv, 790, 934, 30, 21, arms="cheer", legs=True)
    # Little green footprints trailing from the jar to the ramp.
    for (fx, fy) in ((510, 836), (580, 838), (660, 836), (730, 838),
                     (800, 836)):
        cv.disc(fx, fy, 5, PICKLE_DARK)


def draw_foreground(cv):
    """Soft shadow under the shelf scene + vignette."""
    for y in range(830, 872):
        for x in range(110, 960):
            nx = (x - 535) / 425.0
            ny = (y - 851) / 21.0
            if nx * nx + ny * ny <= 1:
                cv.blend(x, y, (0, 0, 0), 60)
    # Vignette: gently darken the corners so the centre reads first.
    for y in range(H):
        ny = (y - H / 2) / (H / 2)
        for x in range(W):
            nx = (x - W / 2) / (W / 2)
            d = nx * nx + ny * ny
            if d > 1.15:
                cv.blend(x, y, (0, 0, 0), min(48, int((d - 1.15) * 90)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=None,
                        help="output PNG path (default: "
                             "$MAKEFUN_OUTPUT_DIR/fridge-3am.png, "
                             "or ./fridge-3am.png)")
    args = parser.parse_args()

    if args.out:
        out_path = args.out
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
        out_path = os.path.join(out_dir, OUT_NAME)

    cv = Canvas(W, H, DEEP_TOP)
    draw_background(cv)
    draw_light(cv)
    draw_clock(cv)
    # Top shelf (y=470) holds the sleeping milk and the watching eggs.
    draw_shelf(cv, 470)
    draw_milk_carton(cv)
    draw_eggs(cv)
    # Bottom shelf (y=850) is the jailbreak.
    draw_shelf(cv, 850)
    draw_jar(cv)
    draw_cheese_ramp(cv)
    draw_jailbreak(cv)
    draw_foreground(cv)

    digest = write_png(out_path, cv)
    print(f"wrote {out_path} ({W}x{H}) sha256={digest}")


if __name__ == "__main__":
    main()
