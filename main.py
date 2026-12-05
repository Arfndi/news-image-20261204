#!/usr/bin/env python3
"""Deterministic one-image summary of Friday 4 December 2026 world news.

Python 3.13 standard library only. Writes /output/entry.png (or the path in
ENTRY_OUTPUT) as a 1024x1024 PNG. No network, no randomness: two runs write
identical bytes.
"""

import os
import struct
import zlib

W = 1024
H = 1024

# Colours (RGB)
BG = (247, 243, 234)
INK = (24, 24, 28)
HEADER = (18, 32, 54)
HEADER_TEXT = (250, 248, 240)
ACCENT = (178, 34, 52)
CARD = (255, 255, 255)
CARD_LINE = (210, 202, 186)
TAG = (18, 32, 54)
TAG_TEXT = (250, 248, 240)
MUTED = (58, 54, 48)

# 5x7 bitmap glyphs, rows as 5-bit values (16 = leftmost pixel).
GLYPHS = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14), "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10), "X": (17, 10, 4, 4, 4, 10, 17),
    "Y": (17, 10, 4, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31), "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0), ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8), "'": (4, 4, 8, 0, 0, 0, 0),
    "-": (0, 0, 0, 31, 0, 0, 0), ":": (0, 12, 12, 0, 12, 12, 0),
    "/": (1, 2, 2, 4, 8, 8, 16), "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8), "&": (14, 17, 17, 10, 21, 18, 13),
    "%": (24, 25, 2, 4, 8, 19, 3), "+": (0, 4, 4, 31, 4, 4, 0),
    "!": (4, 4, 4, 4, 4, 0, 4), "?": (14, 17, 1, 2, 4, 0, 4),
}

STORIES = [
    ("RUSSIA", "SAROV BLAST KILLS FIVE",
     "Explosion at the Sarov nuclear research centre. Officials say no radiation leaked."),
    ("PAPUA", "UNREST TOLL RISES TO 62",
     "The death toll from the unrest climbs, with 39 deaths reported in Wamena."),
    ("GAZA", "FORCE COULD ENTER IN A MONTH",
     "The Board of Peace head tells AP an international stabilisation force could enter within about a month."),
    ("UK + FRANCE", "'FAKE' TRANSCRIPT DENOUNCED",
     "London and Paris denounce a Kremlin-circulated purported Burnham-Macron transcript as fake."),
    ("VENEZUELA", "GONZALEZ RETURNS FROM EXILE",
     "Edmundo Gonzalez returns home after exile."),
    ("UNITED NATIONS", "KEEP HUMANS IN CONTROL",
     "A UN conference urges human control of nuclear weapons amid AI concerns."),
]


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)
        for i in range(W * H):
            self.px[i * 3:i * 3 + 3] = bytes(BG)

    def rect(self, x, y, w, h, colour):
        row = bytes(colour) * w
        for yy in range(max(0, y), min(H, y + h)):
            start = (yy * W + x) * 3
            self.px[start:start + w * 3] = row

    def text(self, x, y, s, scale, colour):
        cx = x
        for ch in s.upper():
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for gy, bits in enumerate(glyph):
                for gx in range(5):
                    if bits & (16 >> gx):
                        self.rect(cx + gx * scale, y + gy * scale, scale, scale, colour)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def centred(self, y, s, scale, colour):
        self.text((W - self.text_width(s, scale)) // 2, y, s, scale, colour)


def wrap(s, max_chars):
    lines = []
    current = ""
    for word in s.split():
        trial = word if not current else current + " " + word
        if len(trial) <= max_chars:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw():
    c = Canvas()
    # Header band
    c.rect(0, 0, W, 150, HEADER)
    c.rect(0, 150, W, 8, ACCENT)
    c.centred(34, "THE WORLD IN ONE DAY", 6, HEADER_TEXT)
    c.centred(104, "FRIDAY 4 DECEMBER 2026", 3, (200, 210, 228))

    # Story cards: 2 columns x 3 rows
    margin = 36
    gap = 24
    card_w = (W - 2 * margin - gap) // 2
    card_h = 246
    top = 182
    for idx, (region, headline, body) in enumerate(STORIES):
        col = idx % 2
        row = idx // 2
        x = margin + col * (card_w + gap)
        y = top + row * (card_h + gap)
        c.rect(x, y, card_w, card_h, CARD)
        c.rect(x, y, card_w, 3, CARD_LINE)
        c.rect(x, y + card_h - 3, card_w, 3, CARD_LINE)
        c.rect(x, y, 3, card_h, CARD_LINE)
        c.rect(x + card_w - 3, y, 3, card_h, CARD_LINE)
        c.rect(x, y, 10, card_h, ACCENT)
        # Region tag
        tag_w = c.text_width(region, 2) + 20
        c.rect(x + 24, y + 20, tag_w, 30, TAG)
        c.text(x + 34, y + 28, region, 2, TAG_TEXT)
        # Headline
        hy = y + 66
        for line in wrap(headline, 24):
            c.text(x + 24, hy, line, 3, INK)
            hy += 30
        # Body
        by = hy + 10
        for line in wrap(body, 36):
            c.text(x + 24, by, line, 2, MUTED)
            by += 22

    footer_y = top + 3 * card_h + 2 * gap + 22
    c.centred(footer_y, "SOURCES: JUST SECURITY + OPEN CHRONICLE, 4 DEC 2026", 2, MUTED)
    return c


def png_bytes(canvas):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def main():
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png_bytes(draw()))


if __name__ == "__main__":
    main()
