#!/usr/bin/env python3
"""news-image-20261205: Sum up 5 December's world news in one image.

Draws a one-page newspaper front page for Saturday, 5 December 2026:
six stories first reported that day, drawn with a hand-built 5x7 bitmap
font and simple vector icons. Python 3.13 standard library only, no
network, fully deterministic: two runs write byte-identical PNGs.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   ->  out/entry.png
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
PAPER = (251, 247, 236)   # warm newsprint
PAPER2 = (238, 230, 210)  # panel tint
INK = (17, 20, 24)        # near-black ink
NAVY = (20, 49, 92)       # masthead band
RED = (179, 38, 30)       # label red
GREY = (90, 92, 96)       # secondary ink
WHITE = (255, 255, 255)
ORANGE = (232, 116, 28)
GOLD = (214, 164, 32)
BROWN = (122, 84, 52)
GREEN = (46, 125, 62)
STEEL = (70, 96, 122)
DARKGREY = (58, 60, 64)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 characters, '#' = ink, '.' = empty.
FONT = {
    'A': ("..#..", ".#.#.", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", "..#..", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '&': (".###.", "#...#", "#.#..", ".#...", "##.#.", "#..#.", ".##.#"),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.###", "#..##"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}

BULLET = (".....", ".....", ".###.", ".###.", ".###.", ".....", ".....")


def text_width(text, scale):
    """Pixel width of text at the given scale (1px gap between glyphs)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def wrap_text(text, scale, max_w):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    lines = []
    cur = ""
    for word in text.split(" "):
        cand = word if not cur else cur + " " + word
        if text_width(cand, scale) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ canvas
buf = bytearray(W * H * 3)


def _set(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def fill(c):
    for y in range(H):
        for x in range(W):
            _set(x, y, c)


def rect(x, y, w, h, c):
    for yy in range(y, y + h):
        base = (yy * W + x) * 3
        for xx in range(w):
            i = base + xx * 3
            if 0 <= x + xx < W and 0 <= yy < H:
                buf[i], buf[i + 1], buf[i + 2] = c


def frame(x, y, w, h, c, t=2):
    rect(x, y, w, t, c)
    rect(x, y + h - t, w, t, c)
    rect(x, y, t, h, c)
    rect(x + w - t, y, t, h, c)


def hline(x0, x1, y, c):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        _set(x, y, c)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        _set(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def thick_line(x0, y0, x1, y1, w, c):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = w // 2
    for i in range(steps + 1):
        t = i / steps
        cx = round(x0 + (x1 - x0) * t)
        cy = round(y0 + (y1 - y0) * t)
        disc(cx, cy, r, c)


def disc(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(r * r - dy * dy, 0)))
        for x in range(cx - dx, cx + dx + 1):
            _set(x, cy + dy, c)


def triangle(x0, y0, x1, y1, x2, y2, c):
    ys = sorted([y0, y1, y2])
    for y in range(ys[0], ys[2] + 1):
        xs = []
        for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x2, y2),
                                 (x2, y2, x0, y0)):
            if ay == by:
                continue
            if min(ay, by) <= y <= max(ay, by):
                xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
        if len(xs) >= 2:
            hline(int(min(xs)), int(max(xs)), y, c)


def polyline(points, c, w=3):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        thick_line(x0, y0, x1, y1, w, c)


def draw_text(text, x, y, scale, c):
    """Draw uppercase text (lowercase is uppercased); returns end x."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch)
        if glyph is None:
            if ch == chr(8226):  # bullet
                glyph = BULLET
            else:
                cx += 6 * scale
                continue
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == '#':
                    rect(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def draw_centered(text, cx, y, scale, c):
    draw_text(text, cx - text_width(text, scale) // 2, y, scale, c)


# ------------------------------------------------------------------- icons
def icon_flame(cx, cy, s):
    """Simple flame: orange outer, gold middle, red core."""
    triangle(cx - 14 * s // 10, cy + 12 * s // 10, cx, cy - 18 * s // 10,
             cx + 14 * s // 10, cy + 12 * s // 10, ORANGE)
    disc(cx, cy + 4 * s // 10, 9 * s // 10, ORANGE)
    disc(cx, cy + 5 * s // 10, 6 * s // 10, GOLD)
    disc(cx, cy + 7 * s // 10, 3 * s // 10, RED)


def icon_burst(cx, cy, r, c):
    """Starburst: 8 spikes from a centre disc."""
    for k in range(8):
        a = math.pi * k / 4
        x1 = cx + int(math.cos(a) * r)
        y1 = cy + int(math.sin(a) * r)
        thick_line(cx, cy, x1, y1, 5, c)
    disc(cx, cy, r // 3, c)


def icon_mine(x, y, w, h):
    """Mountain with a dark mine entrance and a red blast above."""
    base = y + h - 12
    triangle(x + 6, base, x + w // 2 - 8, y + 18, x + w - 40, base, BROWN)
    triangle(x + w // 3, base, x + w // 2 + 22, y + 34, x + w - 6, base,
             (146, 102, 66))
    # mine entrance: dark arch
    ex, ey, ew, eh = x + w // 2 - 26, base - 46, 52, 46
    rect(ex, ey + 16, ew, eh - 16, INK)
    for dy in range(17):
        dx = int(26 * math.sqrt(max(1 - (dy / 17.0) ** 2, 0)))
        hline(ex + 26 - dx, ex + 26 + dx, ey + 16 - dy, INK)
    # rails
    line(x + 8, base + 4, x + w - 8, base + 4, GREY)
    # blast starburst
    icon_burst(x + w // 2, y + 22, 16, RED)
    disc(x + w // 2, y + 22, 6, GOLD)


def icon_ship(x, y, w, h):
    """Oil tanker on waves with flames on deck."""
    base = y + h - 26
    # hull
    poly = [(x + 8, base - 26), (x + w - 8, base - 26),
            (x + w - 22, base), (x + 22, base)]
    for yy in range(base - 26, base + 1):
        t = (yy - (base - 26)) / 26.0
        xa = int(poly[0][0] + (poly[3][0] - poly[0][0]) * t)
        xb = int(poly[1][0] + (poly[2][0] - poly[1][0]) * t)
        hline(xa, xb, yy, STEEL)
    # containers
    rect(x + 18, base - 48, 26, 22, RED)
    rect(x + 48, base - 48, 26, 22, GOLD)
    rect(x + 78, base - 40, 22, 14, WHITE)
    # funnel with flame
    rect(x + w - 34, base - 52, 14, 26, INK)
    icon_flame(x + w - 27, base - 62, 10)
    # waves
    for k in range(3):
        wy = base + 8 + k * 7
        for xx in range(x + 6, x + w - 6, 12):
            line(xx, wy, xx + 6, wy - 3, STEEL)
            line(xx + 6, wy - 3, xx + 12, wy, STEEL)


def icon_tunnel(x, y, w, h):
    """Highway tunnel mouth with fire and a truck inside."""
    base = y + h - 14
    # rock face
    rect(x + 4, y + 8, w - 8, h - 22, DARKGREY)
    # tunnel opening: dark arch (semicircle top, straight sides)
    cx = x + w // 2
    r = w // 2 - 14
    top = y + 30
    for yy in range(top, base + 1):
        if yy < top + r:
            dy = (top + r) - yy
            half = int(math.sqrt(max(r * r - dy * dy, 0)))
        else:
            half = r
        hline(cx - half, cx + half, yy, INK)
    # road
    line(x + 14, base, x + w - 14, base, GOLD)
    # truck silhouette
    rect(cx - 34, base - 26, 44, 22, WHITE)
    rect(cx + 12, base - 18, 22, 14, WHITE)
    disc(cx - 22, base - 2, 5, INK)
    disc(cx + 2, base - 2, 5, INK)
    disc(cx + 22, base - 2, 5, INK)
    # flame above truck
    icon_flame(cx, base - 40, 9)


def icon_gavel(x, y, w, h):
    """Gavel over a sounding block: justice / execution."""
    cx, cy = x + w // 2, y + h // 2
    # handle
    thick_line(cx - 34, cy + 30, cx + 26, cy - 26, 7, BROWN)
    # head: perpendicular to the handle, centred on its top end
    thick_line(cx + 7, cy - 47, cx + 45, cy - 5, 16, INK)
    # sounding block
    rect(cx - 30, cy + 34, 60, 10, BROWN)
    # star above (65 years)
    icon_burst(cx + 6, y + 16, 10, GOLD)


def icon_chart(x, y, w, h):
    """Falling market chart with a red down arrow."""
    ox, oy = x + 12, y + h - 16
    # axes
    line(ox, y + 10, ox, oy, INK)
    line(ox, oy, x + w - 10, oy, INK)
    # falling line
    pts = [(ox + 6, y + 22), (ox + 26, y + 30), (ox + 46, y + 28),
           (ox + 62, y + 48), (ox + 82, y + 66)]
    polyline(pts, RED, 5)
    # arrow head at the end
    ex, ey = pts[-1]
    triangle(ex, ey + 12, ex - 12, ey - 2, ex + 2, ey - 10, RED)


def icon_ballot(x, y, w, h):
    """Ballot box with a checked paper slip."""
    cx, cy = x + w // 2, y + h // 2
    # paper slip
    rect(cx - 26, y + 8, 34, 30, WHITE)
    frame(cx - 26, y + 8, 34, 30, INK, 2)
    # check mark on the paper
    thick_line(cx - 20, y + 24, cx - 12, y + 32, 4, GREEN)
    thick_line(cx - 12, y + 32, cx + 2, y + 12, 4, GREEN)
    # box
    rect(cx - 34, cy + 6, 68, 44, NAVY)
    rect(cx - 40, cy, 80, 8, NAVY)
    # slot
    rect(cx - 14, cy + 2, 28, 4, PAPER)
    # flag on the box
    line(cx + 30, cy - 26, cx + 30, cy, INK)
    triangle(cx + 30, cy - 26, cx + 52, cy - 20, cx + 30, cy - 14, RED)


ICONS = {
    'mine': icon_mine,
    'ship': icon_ship,
    'tunnel': icon_tunnel,
    'gavel': icon_gavel,
    'chart': icon_chart,
    'ballot': icon_ballot,
}

# ------------------------------------------------------------------ layout
def label_tag(x, y, text, scale=2):
    """Red label tag with white text; returns tag width."""
    tw = text_width(text, scale) + 20
    rect(x, y, tw, 14 * scale + 6, RED)
    draw_text(text, x + 10, y + 3, scale, WHITE)
    return tw


def card(x, y, w, h, label, headline, desc, icon, head_scale=3):
    """One story card: icon panel on the right, text on the left."""
    frame(x, y, w, h, INK, 2)
    ix = x + w - 118
    iy = y + 12
    rect(ix, iy, 106, h - 24, PAPER2)
    frame(ix, iy, 106, h - 24, GREY, 1)
    ICONS[icon](ix + 3, iy + 3, 100, h - 30)
    tx = x + 12
    tw = w - 142
    label_tag(tx, y + 12, label, 2)
    hy = y + 46
    for ln in wrap_text(headline, head_scale, tw):
        draw_text(ln, tx, hy, head_scale, INK)
        hy += 7 * head_scale + 6
    dy = hy + 4
    for ln in wrap_text(desc, 2, tw):
        draw_text(ln, tx, dy, 2, GREY)
        dy += 7 * 2 + 4


def draw_page():
    fill(PAPER)
    # thin outer frame
    frame(14, 14, W - 28, H - 28, INK, 3)

    # ---- masthead: navy band with the date big and prominent
    rect(28, 28, 968, 116, NAVY)
    draw_centered("WORLD NEWS  -  ONE DAY, SIX STORIES", 512, 44, 2, WHITE)
    draw_centered("SATURDAY, 5 DECEMBER 2026", 512, 74, 5, WHITE)
    rect(28, 150, 968, 6, RED)

    # ---- lead story: Reko Diq mine attack
    lx, ly, lw, lh = 28, 168, 968, 252
    frame(lx, ly, lw, lh, INK, 3)
    ix, iy = lx + 16, ly + 16
    rect(ix, iy, 272, 220, PAPER2)
    frame(ix, iy, 272, 220, GREY, 1)
    icon_mine(ix + 6, iy + 6, 260, 208)
    tx = lx + 308
    tw = 968 - 308 - 20
    label_tag(tx, ly + 18, "MINE ATTACK", 2)
    hy = ly + 58
    lead_head = ("GUNMEN STORM REKO DIQ MINE IN PAKISTAN - "
                 "9 KILLED, DOZENS TAKEN HOSTAGE")
    for ln in wrap_text(lead_head, 4, tw):
        draw_text(ln, tx, hy, 4, INK)
        hy += 7 * 4 + 6
    dy = hy + 8
    lead_desc = ("Gunmen attacked the Reko Diq copper-gold mine, killing "
                 "nine people and taking dozens hostage in one of the "
                 "deadliest assaults on the flagship project.")
    for ln in wrap_text(lead_desc, 2, tw):
        draw_text(ln, tx, dy, 2, GREY)
        dy += 7 * 2 + 4

    # ---- five more stories: two columns, last one full width
    y0 = 432
    ch = 168
    card(28, y0, 470, ch, "HORMUZ",
         "TWO TANKERS BURN AT HORMUZ",
         "Two tankers burned near the Strait of Hormuz; a US F-16 pilot "
         "was rescued.",
         'ship', 3)
    card(526, y0, 470, ch, "TUNNEL FIRE",
         "FUJIAN TUNNEL FIRE KILLS 26",
         "A truck fire inside a Fujian highway tunnel killed 26 people.",
         'tunnel', 3)
    card(28, y0 + 180, 470, ch, "EXECUTION",
         "FORT HOOD SHOOTER EXECUTED",
         "Nidal Hasan was executed by firing squad, the first in 65 years.",
         'gavel', 3)
    card(526, y0 + 180, 470, ch, "JOBS & MARKETS",
         "US JOBS FALL, STOCKS SLIDE",
         "US employers cut 6,000 jobs in November; stocks fell as AI "
         "worries hit Nvidia.",
         'chart', 3)
    card(28, y0 + 360, 968, ch, "ELECTION",
         "GAMBIANS VOTE AS BARROW SEEKS THIRD TERM",
         "Gambia held a presidential election, with President Adama "
         "Barrow seeking a third term in office.",
         'ballot', 3)

    # ---- footer
    draw_centered("FIRST REPORTED 5 DECEMBER 2026  -  SOURCES: AP  -  "
                  "REUTERS  -  AFP", 512, 978, 2, GREY)


# -------------------------------------------------------------- PNG writer
def _chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data +
            struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 6)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", comp) + _chunk(b"IEND", b""))


def main():
    os.umask(0o022)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    draw_page()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
