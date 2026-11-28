#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Draws a framed, carefully presented image of the entrant's "Your Melody"
section: eight melody notes on a treble staff plus the Melody No.
(Prelude Pass number), and writes it as a 1024x1024 PNG.

Pure Python standard library only: no network, no dependencies, no files
read at run time. The PNG is encoded by hand (zlib + struct) and all text
is rendered with an embedded 5x7 bitmap font.
"""

import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
IVORY = (250, 246, 236)
PAPER = (255, 253, 247)
NAVY = (23, 42, 78)
NAVY_SOFT = (52, 74, 116)
GOLD = (176, 141, 60)
GOLD_LIGHT = (212, 175, 105)
INK = (28, 32, 44)
GREY = (110, 112, 124)

# ------------------------------------------------------------------ font
# 5x7 bitmap font: '#' = on, '.' = off. Only the glyphs we need.
FONT = {
    "A": ("..#..", ".#.#.", "#...#", "#...#", "#####", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "#": ("#.#.#", "#.#.#", "#####", "#.#.#", "#####", "#.#.#", "#.#.#"),
    "*": (".....", ".....", ".###.", ".###.", ".###.", ".....", "....."),
}

# --------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect_outline(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x0, x1, y, c, t=1):
        self.fill_rect(x0, y - t // 2, x1 - x0, t, c)

    def vline(self, x, y0, y1, c, t=1):
        self.fill_rect(x - t // 2, y0, t, y1 - y0, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.fill_rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            dy = (yy - cy) / ry
            if abs(dy) > 1:
                continue
            dx = int(rx * (1 - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, c)

    def circle_outline(self, cx, cy, r, c, t=2):
        for a in range(0, 360):
            import math
            rad = math.radians(a)
            x = int(cx + r * math.cos(rad))
            y = int(cy + r * math.sin(rad))
            self.fill_rect(x - t // 2, y - t // 2, t, t, c)

    # ------------------------------------------------------------ text
    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale

    def draw_text(self, x, y, text, scale, c, align="left"):
        """Draw text; (x, y) is the top-left, or the centre-top if align='center'."""
        text = text.upper()
        if align == "center":
            x -= self.text_width(text, scale) // 2
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, c)
            cx += 6 * scale
        return cx


# ------------------------------------------------------------- the notes
# Eight notes of this entry's melody: name, solfege, frequency (Hz).
NOTES = [
    ("C5", "DO",  "523 HZ"),
    ("E5", "MI",  "659 HZ"),
    ("G5", "SOL", "784 HZ"),
    ("A5", "LA",  "880 HZ"),
    ("G5", "SOL", "784 HZ"),
    ("E5", "MI",  "659 HZ"),
    ("D5", "RE",  "587 HZ"),
    ("C5", "DO",  "523 HZ"),
]
MELODY_NO = "4729"

# Staff geometry: five lines, 26 px apart; bottom line (E4) at y=534.
STAFF_TOP = 430
STAFF_GAP = 26
STAFF_BOTTOM = STAFF_TOP + 4 * STAFF_GAP  # 534
# Diatonic step of each note above the bottom line E4 (one step = 13 px).
STEP = {"C5": 5, "D5": 6, "E5": 7, "G5": 9, "A5": 10}


def note_y(name):
    return STAFF_BOTTOM - STEP[name] * (STAFF_GAP // 2)


def draw():
    cv = Canvas(W, H, IVORY)

    # ---- outer frame: navy band + gold inner line -------------------
    cv.fill_rect(0, 0, W, 12, NAVY)
    cv.fill_rect(0, H - 12, W, 12, NAVY)
    cv.fill_rect(0, 0, 12, H, NAVY)
    cv.fill_rect(W - 12, 0, 12, H, NAVY)
    cv.rect_outline(24, 24, W - 48, H - 48, GOLD, 3)

    # ---- header ------------------------------------------------------
    cv.draw_text(W // 2, 50, "YOUR MELODY", 8, NAVY, align="center")
    cv.draw_text(W // 2, 124, "SYMPHONY PRELUDE", 4, GOLD, align="center")
    # small gold diamonds flanking the subtitle
    for dx in (-260, 260):
        cx = W // 2 + dx
        cy = 136
        cv.fill_rect(cx - 6, cy - 6, 12, 12, GOLD)

    cv.hline(150, W - 150, 178, GOLD_LIGHT, 3)

    # ---- Melody No. --------------------------------------------------
    cv.draw_text(W // 2, 202, "MELODY No.", 5, NAVY_SOFT, align="center")
    # gold badge behind the number
    num_w = cv.text_width(MELODY_NO, 13)
    badge_x = W // 2 - num_w // 2 - 34
    badge_y = 244
    badge_w = num_w + 68
    badge_h = 108
    cv.fill_rect(badge_x, badge_y, badge_w, badge_h, PAPER)
    cv.rect_outline(badge_x, badge_y, badge_w, badge_h, GOLD, 4)
    cv.rect_outline(badge_x + 8, badge_y + 8, badge_w - 16, badge_h - 16,
                    GOLD_LIGHT, 2)
    cv.draw_text(W // 2, badge_y + 8, MELODY_NO, 13, NAVY, align="center")

    # ---- staff panel -------------------------------------------------
    panel_x, panel_y, panel_w, panel_h = 44, 396, W - 88, 208
    cv.fill_rect(panel_x, panel_y, panel_w, panel_h, PAPER)
    cv.rect_outline(panel_x, panel_y, panel_w, panel_h, NAVY, 3)
    cv.draw_text(panel_x + 18, panel_y + 12, "TREBLE STAFF", 3, GREY)

    staff_x0, staff_x1 = 150, 950
    for i in range(5):
        y = STAFF_TOP + i * STAFF_GAP
        cv.hline(staff_x0, staff_x1, y, NAVY_SOFT, 2)

    # ---- stylised treble clef ---------------------------------------
    cx = 108
    cv.vline(cx, 396, 566, NAVY, 5)
    cv.circle_outline(cx, 508, 21, NAVY, 4)   # spiral around the G line
    cv.circle_outline(cx, 452, 13, NAVY, 4)   # upper loop
    cv.fill_ellipse(cx, 508, 6, 6, NAVY)      # spiral centre
    cv.line(cx, 566, cx - 22, 592, NAVY, 4)   # tail sweep

    # ---- the eight notes on the staff --------------------------------
    n = len(NOTES)
    xs = [200 + i * (720 // (n - 1)) for i in range(n)]
    for i, (name, _sol, _hz) in enumerate(NOTES):
        x = xs[i]
        y = note_y(name)
        # ledger line for A5 (sits on a line above the staff)
        if name == "A5":
            cv.hline(x - 28, x + 28, y, NAVY_SOFT, 2)
        # note head + stem
        cv.fill_ellipse(x, y, 17, 12, INK)
        cv.fill_rect(x + 13, y - 48, 4, 48, INK)

    # ---- note cards ---------------------------------------------------
    card_y, card_h = 636, 178
    card_w = 108
    gap = 8
    total = 8 * card_w + 7 * gap
    x0 = (W - total) // 2
    for i, (name, sol, hz) in enumerate(NOTES):
        x = x0 + i * (card_w + gap)
        cv.fill_rect(x, card_y, card_w, card_h, PAPER)
        cv.rect_outline(x, card_y, card_w, card_h, NAVY_SOFT, 2)
        cv.fill_rect(x, card_y, card_w, 8, GOLD)
        # big note name
        cv.draw_text(x + card_w // 2, card_y + 26, name, 6, NAVY,
                     align="center")
        # solfege
        cv.draw_text(x + card_w // 2, card_y + 82, sol, 4, GOLD,
                     align="center")
        # frequency
        cv.draw_text(x + card_w // 2, card_y + 122, hz, 3, GREY,
                     align="center")
        # index dot
        cv.draw_text(x + card_w // 2, card_y + 150, str(i + 1), 3, NAVY_SOFT,
                     align="center")

    cv.draw_text(W // 2, 836, "EIGHT NOTES  *  ONE MELODY", 3, NAVY_SOFT,
                 align="center")

    # ---- footer -------------------------------------------------------
    cv.hline(150, W - 150, 884, GOLD_LIGHT, 3)
    cv.draw_text(W // 2, 906, "SYMPHONY PRELUDE PASS", 4, NAVY,
                 align="center")
    cv.draw_text(W // 2, 946, "BNB CHAIN  *  MELODY No. 4729", 3, GREY,
                 align="center")

    return cv


# ------------------------------------------------------------- PNG out
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(cv, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(draw(), path)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
