"""Sum up Saturday 5 December 2026's world news in one image.

Renders a 1024x1024 PNG infographic and writes it to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png, or argv[1] when given).

Python standard library only: no network, no third-party packages, no
system font files. Text is drawn with a small 5x7 bitmap font defined in
this file, where each glyph is seven 5-bit rows stored as integers, so
the output is identical on any machine. Running the program twice
produces byte-identical output: no timestamps, no randomness, and
nothing in the image depends on the environment.

The six stories are the day's news as reported on 5 December 2026:
Reuters, AP, the Wall Street Journal and the BBC.
"""

import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

W, H = 1024, 1024

PAPER = (246, 241, 227)
INK = (22, 33, 48)
NAVY = (28, 48, 74)
MUTED = (110, 104, 90)
BODY = (40, 50, 64)
CARD = (255, 255, 255)
EDGE = (214, 208, 194)
RED = (169, 50, 38)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------------------
# 5x7 bitmap font. One glyph is a tuple of seven integers; each integer
# holds one row of five pixels, most significant bit on the left. Only
# printable ASCII is covered. Lowercase letters use rows 2..6, with
# ascenders reaching row 0.
# ---------------------------------------------------------------------------

def _g(*rows):
    return rows

FONT = {
    "A": _g(0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": _g(0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": _g(0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": _g(0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": _g(0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": _g(0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": _g(0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": _g(0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": _g(0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": _g(0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": _g(0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": _g(0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": _g(0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": _g(0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": _g(0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": _g(0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": _g(0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": _g(0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": _g(0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": _g(0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": _g(0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": _g(0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": _g(0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": _g(0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": _g(0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": _g(0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "a": _g(0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F),
    "b": _g(0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x1E),
    "c": _g(0x00, 0x00, 0x0E, 0x10, 0x10, 0x11, 0x0E),
    "d": _g(0x01, 0x01, 0x0D, 0x13, 0x11, 0x11, 0x0F),
    "e": _g(0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    "f": _g(0x06, 0x08, 0x08, 0x1E, 0x08, 0x08, 0x08),
    "g": _g(0x00, 0x00, 0x0E, 0x11, 0x11, 0x0F, 0x0C),
    "h": _g(0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x11),
    "i": _g(0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E),
    "j": _g(0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C),
    "k": _g(0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    "l": _g(0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "m": _g(0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    "n": _g(0x00, 0x00, 0x16, 0x19, 0x11, 0x11, 0x11),
    "o": _g(0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    "p": _g(0x00, 0x00, 0x16, 0x19, 0x11, 0x1E, 0x10),
    "q": _g(0x00, 0x00, 0x0D, 0x13, 0x11, 0x0F, 0x01),
    "r": _g(0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    "s": _g(0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    "t": _g(0x04, 0x04, 0x0E, 0x04, 0x04, 0x04, 0x02),
    "u": _g(0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    "v": _g(0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "w": _g(0x00, 0x00, 0x11, 0x15, 0x15, 0x15, 0x0A),
    "x": _g(0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11),
    "y": _g(0x00, 0x00, 0x11, 0x11, 0x0A, 0x04, 0x04),
    "z": _g(0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    "0": _g(0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": _g(0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": _g(0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": _g(0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    "4": _g(0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": _g(0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": _g(0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": _g(0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": _g(0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": _g(0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": _g(0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": _g(0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": _g(0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    "'": _g(0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    "-": _g(0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    ":": _g(0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ";": _g(0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x04, 0x08),
    "!": _g(0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": _g(0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "%": _g(0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "$": _g(0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "(": _g(0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": _g(0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": _g(0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "&": _g(0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "+": _g(0x00, 0x04, 0x04, 0x0E, 0x04, 0x04, 0x00),
    "=": _g(0x00, 0x00, 0x0E, 0x00, 0x0E, 0x00, 0x00),
    '"': _g(0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00),
    "*": _g(0x00, 0x15, 0x0E, 0x15, 0x00, 0x00, 0x00),
    "#": _g(0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "|": _g(0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
}

CELL_W, CELL_H = 6, 7  # glyph advance in font units


def measure(text, scale):
    """Pixel width of text drawn at the given integer scale."""
    return len(text) * CELL_W * scale - scale if text else 0


def check_chars(text, what):
    missing = sorted({c for c in text if c not in FONT})
    if missing:
        raise SystemExit(f"{what} uses glyph(s) missing from the font: {missing}")


def fit_words(text, max_w, scale):
    """Greedy word wrap; returns lines that fit max_w at this scale."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if measure(trial, scale) <= max_w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        while measure(word, scale) > max_w:
            cut = 0
            for i in range(1, len(word) + 1):
                if measure(word[:i], scale) > max_w:
                    break
                cut = i
            if cut == 0:
                cut = 1  # a single character wider than the column
            lines.append(word[:cut])
            word = word[cut:]
        cur = word
    if cur:
        lines.append(cur)
    return lines


class Sheet:
    """An RGB pixel buffer with small drawing helpers."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bg * (w * h))

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            self.buf[base:base + len(row)] = row

    def frame(self, x, y, w, h, color, t=1):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def segment(self, x0, y0, x1, y1, color, t=1):
        """Bresenham line with square thickness t."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0, y0, t, t, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.rect(cx - half, yy, 2 * half + 1, 1, color)

    def ring(self, cx, cy, r, color, t=2):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if abs(d - r) <= t / 2.0 and 0 <= xx < self.w and 0 <= yy < self.h:
                    idx = (yy * self.w + xx) * 3
                    self.buf[idx:idx + 3] = bytes(color)

    def text(self, x, top, s, scale, color, bold=False):
        """Draw text with its top at y=top."""
        cx = x
        for ch in s:
            rows = FONT[ch]
            for r in range(CELL_H):
                bits = rows[r]
                for c in range(5):
                    if bits >> (4 - c) & 1:
                        self.rect(cx + c * scale, top + r * scale,
                                  scale, scale, color)
                        if bold:
                            self.rect(cx + c * scale + 1, top + r * scale,
                                      scale, scale, color)
            cx += CELL_W * scale
        return cx


def encode_png(sheet):
    """Encode RGB bytes as a PNG with no ancillary chunks, so it is stable."""
    raw = bytearray()
    stride = sheet.w * 3
    for y in range(sheet.h):
        raw.append(0)  # filter: None
        raw += sheet.buf[y * stride:(y + 1) * stride]
    packed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", sheet.w, sheet.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", packed)
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# The day's news. Every story was reported on Saturday 5 December 2026.
# ---------------------------------------------------------------------------

TITLE = "THE WORLD IN ONE PAGE"
DATELINE = "Saturday 5 December 2026"
SUBTITLE = "Six stories that defined the day, from Fort Hood to Paris."
FOOTER = "Sources: Reuters, AP, WSJ, BBC  |  All stories reported on 5 December 2026"

STORIES = [
    {
        "tag": "UNITED STATES",
        "color": (169, 50, 38),
        "icon": "scales",
        "headline": "Firing squad set for Fort Hood",
        "body": "The Supreme Court clears the way for Nidal Hasan to die by firing squad at 1 p.m. on Saturday at Fort Hood. It would be the first US military execution since 1961, for the 2009 attack that killed 13.",
    },
    {
        "tag": "INDONESIA",
        "color": (17, 122, 101),
        "icon": "alert",
        "headline": "Papua unrest toll reaches 64",
        "body": "Police say 64 people have died in unrest across Papua and Kendari, 69 are hurt and 11,000 displaced. The violence followed rallies for the Dec. 1 anniversary of Papua's 1961 independence declaration.",
    },
    {
        "tag": "UNITED KINGDOM",
        "color": (31, 97, 141),
        "icon": "crown",
        "headline": "King sets out AI principles",
        "body": "King Charles III hosts tech leaders at Buckingham Palace to unveil ten Dumfries House principles for human-centred AI, saying humans must stay in charge of decisions and share the benefits fairly.",
    },
    {
        "tag": "INDIA",
        "color": (108, 52, 131),
        "icon": "bars",
        "headline": "RBI surprises with big rate hike",
        "body": "The Reserve Bank of India lifts its repo rate by 50 basis points to 6 percent, its biggest rise since September 2022, as inflation stays above its 6 percent limit. Markets had expected only 25 points.",
    },
    {
        "tag": "RUSSIA",
        "color": (93, 109, 126),
        "icon": "blast",
        "headline": "Five die in Sarov blast",
        "body": "Five people are killed in an explosion at Russia's main nuclear weapons research centre in Sarov. Officials blame a gunpowder charge in a conventional arms shop and say radiation levels are normal.",
    },
    {
        "tag": "EUROPE",
        "color": (125, 102, 8),
        "icon": "tanker",
        "headline": "Europe tightens shadow fleet net",
        "body": "About 40 nations meeting in Paris agree to step up boardings and sanctions against Russia's shadow fleet of oil tankers, which Moscow uses to dodge sanctions and fund its war in Ukraine.",
    },
]


def draw_pictogram(sh, kind, x, y, size, color):
    """A simple white pictogram inside a coloured square at (x, y)."""
    cx, cy = x + size // 2, y + size // 2
    if kind == "scales":
        # Balance: post, crossbar, two pans, base.
        sh.rect(cx - 2, y + 16, 4, 42, color)
        sh.rect(x + 14, y + 20, 56, 4, color)
        sh.segment(x + 16, y + 24, x + 10, y + 42, color, 3)
        sh.segment(x + 16, y + 24, x + 22, y + 42, color, 3)
        sh.rect(x + 8, y + 42, 16, 3, color)
        sh.segment(x + 68, y + 24, x + 62, y + 42, color, 3)
        sh.segment(x + 68, y + 24, x + 74, y + 42, color, 3)
        sh.rect(x + 60, y + 42, 16, 3, color)
        sh.rect(cx - 14, y + 58, 28, 4, color)
        sh.disc(cx, y + 14, 4, color)
    elif kind == "alert":
        # Warning triangle with an exclamation mark.
        sh.segment(cx, y + 12, x + 12, y + 68, color, 4)
        sh.segment(cx, y + 12, x + 72, y + 68, color, 4)
        sh.segment(x + 12, y + 68, x + 72, y + 68, color, 4)
        sh.rect(cx - 2, y + 30, 4, 20, color)
        sh.rect(cx - 2, y + 54, 4, 4, color)
    elif kind == "crown":
        # Three-point crown over a band.
        sh.segment(x + 14, y + 56, x + 14, y + 26, color, 4)
        sh.segment(x + 14, y + 56, cx, y + 38, color, 4)
        sh.segment(cx, y + 38, x + 70, y + 56, color, 4)
        sh.segment(x + 70, y + 56, x + 70, y + 26, color, 4)
        sh.segment(cx, y + 38, cx, y + 22, color, 4)
        sh.disc(x + 14, y + 22, 4, color)
        sh.disc(cx, y + 18, 4, color)
        sh.disc(x + 70, y + 22, 4, color)
        sh.rect(x + 14, y + 58, 56, 6, color)
    elif kind == "bars":
        # Rising bars with an arrow.
        sh.rect(x + 14, y + 52, 12, 22, color)
        sh.rect(x + 32, y + 42, 12, 32, color)
        sh.rect(x + 50, y + 30, 12, 44, color)
        sh.segment(x + 12, y + 32, x + 74, y + 14, color, 3)
        sh.segment(x + 74, y + 14, x + 62, y + 14, color, 3)
        sh.segment(x + 74, y + 14, x + 74, y + 26, color, 3)
    elif kind == "blast":
        # Starburst: eight rays from a centre disc.
        sh.disc(cx, cy, 8, color)
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0),
                       (-1, -1), (1, -1), (-1, 1), (1, 1)):
            sh.segment(cx + dx * 10, cy + dy * 10,
                       cx + dx * 30, cy + dy * 30, color, 4)
    elif kind == "tanker":
        # Oil tanker: bridge tower, long hull, waves.
        sh.rect(x + 52, y + 22, 16, 26, color)
        sh.rect(x + 46, y + 30, 28, 4, color)
        sh.rect(x + 10, y + 48, 64, 12, color)
        sh.segment(x + 10, y + 48, x + 22, y + 60, color, 3)
        sh.segment(x + 74, y + 48, x + 62, y + 60, color, 3)
        sh.segment(x + 12, y + 68, x + 28, y + 68, color, 3)
        sh.segment(x + 36, y + 68, x + 52, y + 68, color, 3)
        sh.segment(x + 60, y + 68, x + 76, y + 68, color, 3)


def render():
    if len(STORIES) != 6:
        raise SystemExit(f"expected 6 stories, got {len(STORIES)}")
    for s, what in ((TITLE, "title"), (DATELINE, "dateline"),
                    (SUBTITLE, "subtitle"), (FOOTER, "footer")):
        check_chars(s, what)
    for st in STORIES:
        check_chars(st["tag"], "tag")
        check_chars(st["headline"], "headline")
        check_chars(st["body"], "body")

    sh = Sheet(W, H, PAPER)
    margin = 32
    inner = W - 2 * margin

    # ---- Masthead: navy band with the title, date and subtitle ----------
    sh.rect(0, 0, W, 148, NAVY)
    sh.text(margin, 22, TITLE, 5, WHITE, bold=True)
    sh.text(margin, 78, DATELINE, 3, (232, 196, 122), bold=True)
    sh.text(margin, 116, SUBTITLE, 2, (200, 205, 214))
    sh.rect(0, 148, W, 5, RED)

    # ---- Story cards: 2 columns x 3 rows -------------------------------
    gap_x, gap_y = 24, 20
    card_w = (inner - gap_x) // 2
    card_h = 240
    top = 173
    for i, st in enumerate(STORIES):
        col, row = i % 2, i // 2
        x = margin + col * (card_w + gap_x)
        y = top + row * (card_h + gap_y)
        sh.rect(x, y, card_w, card_h, CARD)
        sh.frame(x, y, card_w, card_h, EDGE, 1)
        sh.rect(x, y, card_w, 6, st["color"])

        # Icon square, top left.
        ix, iy, isize = x + 14, y + 18, 84
        sh.rect(ix, iy, isize, isize, st["color"])
        draw_pictogram(sh, st["icon"], ix, iy, isize, WHITE)

        # Tag, right of the icon.
        sh.text(x + 112, y + 22, st["tag"], 2, st["color"], bold=True)

        # Headline, right of the icon, at most 2 lines.
        head = fit_words(st["headline"], card_w - 112 - 14, 3)
        if len(head) > 2:
            raise SystemExit(f"headline too long: {st['headline']!r}")
        hy = y + 50
        for line in head:
            sh.text(x + 112, hy, line, 3, INK, bold=True)
            hy += 26

        # Body, full card width below the icon, at most 6 lines.
        body = fit_words(st["body"], card_w - 28, 2)
        if len(body) > 6:
            raise SystemExit(f"body too long: {st['headline']!r}")
        by = y + 116
        for line in body:
            sh.text(x + 14, by, line, 2, BODY)
            by += 18

    # ---- Footer ---------------------------------------------------------
    fw = measure(FOOTER, 2)
    sh.text((W - fw) // 2, H - 32, FOOTER, 2, MUTED)

    return encode_png(sh)


def main(argv):
    if len(argv) > 1:
        out = Path(argv[1])
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        out = Path(os.environ["MAKEFUN_OUTPUT_DIR"]) / "entry.png"
    else:
        out = Path("/output/entry.png")
    data = render()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {out} ({len(data)} bytes, sha256 {digest})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
