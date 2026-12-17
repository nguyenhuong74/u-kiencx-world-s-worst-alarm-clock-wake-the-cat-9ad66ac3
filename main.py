#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Draws one caption-free cartoon (1024x1024 PNG) with nothing but the
Python standard library: a tiny hand-rolled rasteriser paints ellipses,
polygons and thick strokes into a bytearray, then zlib+struct encode
the PNG.  No text, no numerals -- the clock face carries tick marks.

Scene: a frantic red alarm clock rings its bells, shouts, waves a
feather and hauls on the blanket with both feet braced, while an
enormous orange cat sprawls blissfully asleep on a pillow, sleep
bubbles drifting up, utterly unmoved.
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
INK = (58, 38, 32)          # warm near-black for outlines / features
WALL_TOP = (250, 222, 178)
WALL_BOT = (244, 190, 138)
FLOOR = (176, 106, 62)
FLOOR_LINE = (146, 84, 46)
RUG = (38, 116, 118)
RUG_IN = (52, 140, 140)
PILLOW = (255, 244, 222)
PILLOW_SH = (240, 216, 184)
CAT = (242, 140, 40)
CAT_DARK = (214, 104, 24)
CAT_CREAM = (255, 226, 188)
PINK = (244, 150, 160)
BLANKET = (31, 138, 140)
BLANKET_DK = (24, 108, 112)
BLANKET_DOT = (250, 214, 120)
CLOCK_RED = (216, 52, 52)
CLOCK_RED_DK = (178, 36, 40)
FACE = (255, 248, 230)
GOLD = (246, 184, 64)
GOLD_DK = (214, 148, 36)
MOUTH = (120, 32, 40)
TONGUE = (238, 120, 132)
SWEAT = (110, 190, 235)
BUBBLE = (196, 228, 248)
BUBBLE_RIM = (140, 196, 232)
BURST = (252, 204, 72)
FEATHER = (250, 250, 246)
CHEEK = (250, 170, 150)


class Canvas:
    """A tiny RGB rasteriser over a bytearray."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def put(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def fill_all(self, colour):
        self.px[:] = bytes(colour) * (self.w * self.h)

    def v_gradient(self, y0, y1, top, bottom):
        for y in range(max(0, y0), min(self.h, y1)):
            t = (y - y0) / max(1, (y1 - y0 - 1))
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            row = bytes(c) * self.w
            i = y * self.w * 3
            self.px[i:i + self.w * 3] = row

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(max(0, y0), min(self.h, y1)):
            i = (y * self.w + max(0, x0)) * 3
            n = min(self.w, x1) - max(0, x0)
            if n > 0:
                self.px[i:i + n * 3] = bytes(colour) * n

    def ellipse(self, cx, cy, rx, ry, colour, angle=0.0):
        """Filled ellipse, optionally rotated by `angle` degrees."""
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        reach = int(max(rx, ry)) + 2
        for y in range(int(cy) - reach, int(cy) + reach + 1):
            for x in range(int(cx) - reach, int(cx) + reach + 1):
                dx, dy = x - cx, y - cy
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    self.put(x, y, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def ring(self, cx, cy, r, width, colour):
        reach = int(r + width) + 2
        for y in range(int(cy) - reach, int(cy) + reach + 1):
            for x in range(int(cx) - reach, int(cx) + reach + 1):
                d = math.hypot(x - cx, y - cy)
                if r - width / 2 <= d <= r + width / 2:
                    self.put(x, y, colour)

    def polygon(self, points, colour):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            for x in range(int(min(xs)), int(max(xs)) + 1):
                inside = False
                j = len(points) - 1
                for i in range(len(points)):
                    xi, yi = points[i]
                    xj, yj = points[j]
                    if (yi > y) != (yj > y):
                        if x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                            inside = not inside
                    j = i
                if inside:
                    self.put(x, y, colour)

    def line(self, x0, y0, x1, y1, width, colour):
        """Thick line: stamp discs along the segment (round caps)."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * 2))
        r = width / 2
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, colour)

    def polyline(self, points, width, colour):
        for i in range(len(points) - 1):
            self.line(points[i][0], points[i][1],
                      points[i + 1][0], points[i + 1][1], width, colour)

    def bezier(self, p0, p1, p2, width, colour):
        """Quadratic Bezier stroke."""
        steps = 90
        prev = p0
        for s in range(1, steps + 1):
            t = s / steps
            mt = 1 - t
            x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
            y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
            self.line(prev[0], prev[1], x, y, width, colour)
            prev = (x, y)

    def arc(self, cx, cy, r, start_deg, end_deg, width, colour):
        steps = max(8, int(abs(end_deg - start_deg) * 1.5))
        prev = None
        for s in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * s / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, colour)
            prev = p

    def star_burst(self, cx, cy, r_out, r_in, spikes, colour, rot=0.0):
        pts = []
        for i in range(spikes * 2):
            r = r_out if i % 2 == 0 else r_in
            a = math.radians(rot + i * 180.0 / spikes)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, colour)

    def teardrop(self, cx, cy, size, colour, tilt=0.0):
        """A sweat drop: circle with a pointy top, tilted sideways."""
        a = math.radians(tilt)
        tip = (cx + size * 1.7 * math.sin(a), cy - size * 1.7 * math.cos(a))
        left = (cx - size * 0.85 * math.cos(a), cy - size * 0.1)
        right = (cx + size * 0.85 * math.cos(a), cy - size * 0.1)
        self.polygon([tip, left, right], colour)
        self.circle(cx, cy, size, colour)


# ------------------------------------------------------------------- scene
def draw_room(c):
    c.v_gradient(0, 800, WALL_TOP, WALL_BOT)
    # faint wallpaper dots, kept sparse so the gag stays uncluttered
    for row, y in enumerate(range(70, 760, 150)):
        for x in range(70 + (75 if row % 2 else 0), 1024, 150):
            c.circle(x, y, 9, (248, 208, 158))
    c.rect(0, 800, W, H, FLOOR)
    for x in range(-200, 1200, 190):          # floorboard seams
        c.line(x, 800, x - 90, H, 5, FLOOR_LINE)
    c.line(0, 800, W, 800, 6, FLOOR_LINE)
    # oval rug under the whole struggle
    c.ellipse(520, 895, 470, 105, RUG)
    c.ellipse(520, 895, 400, 82, RUG_IN)
    c.ellipse(520, 895, 320, 60, RUG)


def draw_cat(c):
    """The immovable object: a huge orange cat, dead to the world."""
    # pillow the cat has completely taken over
    c.ellipse(715, 745, 330, 140, PILLOW_SH)
    c.ellipse(715, 725, 330, 140, PILLOW)
    c.ellipse(430, 700, 90, 80, PILLOW)       # pillow corner poking out

    # tail curling up at the far end, tip twitching in a dream
    c.bezier((935, 680), (1010, 560), (940, 430), 62, CAT)
    c.bezier((940, 520), (985, 470), (945, 430), 62, CAT_DARK)
    c.circle(940, 428, 34, CAT_CREAM)

    # sprawling body and cream belly
    c.ellipse(720, 615, 305, 195, CAT, angle=-6)
    c.ellipse(745, 672, 215, 122, CAT_CREAM, angle=-6)
    # body stripes along the back
    for x, y, tilt in ((760, 445, 18), (845, 470, 30), (915, 525, 45)):
        c.line(x, y, x - 26, y + 62, 20, CAT_DARK)
        c.line(x + 34, y + 6, x + 8, y + 68, 16, CAT_DARK)

    # hind paw flopped out to the right, toe beans on show
    c.ellipse(925, 745, 95, 52, CAT, angle=18)
    for dx, dy in ((-38, -14), (0, -24), (38, -14)):
        c.circle(925 + dx, 745 + dy, 15, PINK)
    c.ellipse(925, 758, 30, 20, PINK)

    # ears (behind the head), inner ear pink
    c.polygon([(448, 392), (492, 252), (566, 352)], CAT)
    c.polygon([(596, 340), (688, 238), (712, 386)], CAT)
    c.polygon([(478, 362), (500, 292), (540, 348)], PINK)
    c.polygon([(624, 338), (676, 282), (688, 362)], PINK)

    # big round head sunk into the pillow
    c.circle(575, 478, 158, CAT)
    c.ellipse(575, 545, 108, 78, CAT_CREAM)   # muzzle / chin patch
    # forehead stripes
    for dx in (-52, 0, 52):
        c.line(575 + dx, 338, 575 + dx, 392, 17, CAT_DARK)
    # cheek stripes
    c.line(432, 500, 478, 512, 14, CAT_DARK)
    c.line(718, 500, 672, 512, 14, CAT_DARK)

    # blissfully shut eyes: two deep downward curves
    c.bezier((462, 478), (505, 518), (548, 478), 13, INK)
    c.bezier((602, 478), (645, 518), (688, 478), 13, INK)
    # nose and a smug little smile
    c.polygon([(556, 522), (594, 522), (575, 546)], PINK)
    c.bezier((575, 546), (552, 576), (520, 570), 10, INK)
    c.bezier((575, 546), (598, 576), (630, 570), 10, INK)
    # whiskers, utterly relaxed
    for dy, droop in ((-16, 6), (4, 16), (24, 30)):
        c.line(478, 532 + dy, 382, 522 + dy + droop, 6, (255, 255, 255))
        c.line(672, 532 + dy, 768, 522 + dy + droop, 6, (255, 255, 255))
    # rosy cheeks
    c.ellipse(472, 548, 30, 18, CHEEK)
    c.ellipse(678, 548, 30, 18, CHEEK)

    # one front paw raised in sleep, beans up, begging to be tickled
    c.bezier((640, 640), (700, 540), (742, 478), 74, CAT)
    c.circle(748, 468, 52, CAT)
    for dx, dy in ((-30, -20), (2, -30), (32, -18)):
        c.circle(748 + dx, 468 + dy, 13, PINK)
    c.ellipse(748, 482, 24, 17, PINK)
    # the other front paw draped over the pillow edge
    c.ellipse(520, 742, 88, 44, CAT, angle=24)
    for dx in (-34, 0, 34):
        c.line(520 + dx, 722, 520 + dx, 748, 7, CAT_DARK)

    # sleep bubbles drifting up instead of any letters
    for x, y, r in ((742, 300, 17), (806, 232, 26), (888, 148, 40)):
        c.circle(x, y, r, BUBBLE)
        c.ring(x, y, r, 5, BUBBLE_RIM)
        c.circle(x - r * 0.35, y - r * 0.35, max(4, r * 0.22), (255, 255, 255))


def draw_blanket(c):
    """Teal blanket over the cat's middle, corner stretched by the clock."""
    # stretched corner reaching toward the clock's gripping hand
    c.polygon([(452, 648), (600, 596), (596, 724)], BLANKET)
    # main drape with a wavy lower edge
    pts = [(560, 600), (700, 566), (838, 592), (862, 700),
           (800, 782), (700, 752), (606, 788), (548, 712)]
    c.polygon(pts, BLANKET)
    c.polyline([(560, 600), (700, 566), (838, 592)], 14, BLANKET_DK)
    # polka dots on the blanket
    for x, y in ((640, 640), (730, 622), (806, 656), (676, 706),
                 (772, 716), (600, 700)):
        c.circle(x, y, 15, BLANKET_DOT)
    # fold lines showing the strain
    c.line(470, 650, 620, 636, 7, BLANKET_DK)
    c.line(478, 668, 626, 684, 7, BLANKET_DK)


def draw_clock(c):
    """The unstoppable force that isn't: a frantic little alarm clock."""
    cx, cy = 255, 505

    # sound bursts and ringing motion arcs around the bells
    c.star_burst(52, 300, 40, 17, 8, BURST, rot=12)
    c.star_burst(462, 292, 44, 19, 8, BURST, rot=-8)
    c.star_burst(430, 168, 30, 13, 8, BURST, rot=20)
    c.arc(150, 348, 112, 118, 238, 10, INK)
    c.arc(150, 348, 138, 132, 224, 8, INK)
    c.arc(362, 348, 112, -58, 62, 10, INK)
    c.arc(362, 348, 138, -44, 48, 8, INK)

    # left arm waving a big white feather (tickling was plan B)
    c.bezier((112, 540), (48, 470), (66, 386), 26, CLOCK_RED_DK)
    c.ellipse(74, 282, 36, 100, FEATHER, angle=-16)
    c.line(88, 372, 60, 196, 7, (196, 204, 214))
    for t in (0.25, 0.45, 0.65, 0.82):
        bx = 88 + (60 - 88) * t
        by = 372 + (196 - 372) * t
        c.line(bx, by, bx - 30, by - 26, 5, (214, 222, 232))
        c.line(bx, by, bx + 28, by - 30, 5, (214, 222, 232))
    c.circle(70, 382, 27, GOLD)               # gloved hand gripping it
    c.line(52, 372, 88, 392, 6, GOLD_DK)

    # braced legs, leaning back with the effort
    c.line(192, 648, 148, 764, 28, CLOCK_RED_DK)
    c.line(326, 648, 376, 756, 28, CLOCK_RED_DK)
    c.ellipse(138, 778, 52, 24, INK, angle=-8)   # shoes dug into the rug
    c.ellipse(392, 770, 52, 24, INK, angle=8)

    # bells on their stems, plus the hammer between them
    c.line(178, 392, 150, 348, 18, INK)
    c.line(334, 392, 362, 348, 18, INK)
    c.ellipse(150, 340, 82, 54, GOLD, angle=-32)
    c.ellipse(362, 340, 82, 54, GOLD, angle=32)
    c.ellipse(132, 322, 40, 22, (252, 214, 120), angle=-32)
    c.ellipse(344, 322, 40, 22, (252, 214, 120), angle=32)
    c.line(cx, 348, cx, 292, 14, INK)
    c.circle(cx, 276, 26, GOLD)
    c.circle(cx - 8, 268, 9, (252, 214, 120))

    # round red body and cream face
    c.circle(cx, cy, 178, CLOCK_RED)
    c.circle(cx, cy, 150, FACE)
    c.ring(cx, cy, 164, 7, CLOCK_RED_DK)
    c.ellipse(cx - 118, cy - 122, 34, 18, (232, 96, 92), angle=-38)

    # tick marks only -- no numerals anywhere
    for i in range(12):
        a = math.radians(i * 30 - 90)
        long_tick = (i % 3 == 0)
        r0 = 118 if long_tick else 128
        c.line(cx + r0 * math.cos(a), cy + r0 * math.sin(a),
               cx + 142 * math.cos(a), cy + 142 * math.sin(a),
               11 if long_tick else 7, INK)

    # clock hands frozen at wake-up o'clock, between eyes and mouth
    c.line(cx, cy, cx - 58, cy + 44, 15, INK)    # hour hand, down-left
    c.line(cx, cy, cx + 8, cy - 84, 11, INK)     # minute hand, straight up
    c.circle(cx, cy, 15, CLOCK_RED)

    # wide panicked eyes staring at the cat
    c.ellipse(202, 452, 36, 45, (255, 255, 255))
    c.ellipse(308, 452, 36, 45, (255, 255, 255))
    c.circle(217, 460, 15, INK)
    c.circle(323, 460, 15, INK)
    c.circle(222, 454, 5, (255, 255, 255))
    c.circle(328, 454, 5, (255, 255, 255))
    # straining angled eyebrows, kept clear of the tick marks
    c.line(172, 402, 234, 426, 14, INK)
    c.line(338, 402, 276, 426, 14, INK)
    # cheeks puffed with shouting
    c.ellipse(158, 548, 28, 18, CHEEK)
    c.ellipse(352, 548, 28, 18, CHEEK)
    # huge open shouting mouth with tongue
    c.ellipse(cx, 582, 50, 56, MOUTH)
    c.ellipse(cx, 612, 33, 24, TONGUE)
    c.line(cx, 612, cx, 632, 5, (214, 92, 108))

    # right arm hauling on the blanket corner, glove gripping tight
    c.bezier((408, 552), (448, 596), (456, 646), 27, CLOCK_RED_DK)
    c.circle(458, 652, 29, GOLD)
    for dx, dy in ((-16, -12), (2, -18), (18, -8)):
        c.line(458 + dx, 652 + dy, 458 + dx + 12, 652 + dy + 20, 7, GOLD_DK)

    # sweat flying off in every direction
    c.teardrop(84, 478, 17, SWEAT, tilt=-38)
    c.teardrop(438, 438, 16, SWEAT, tilt=36)
    c.teardrop(402, 214, 14, SWEAT, tilt=24)
    c.teardrop(112, 196, 13, SWEAT, tilt=-24)
    c.teardrop(452, 596, 12, SWEAT, tilt=48)


# ---------------------------------------------------------------- PNG out
def encode_png(canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)                          # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    canvas = Canvas(W, H)
    draw_room(canvas)
    draw_cat(canvas)
    draw_blanket(canvas)
    draw_clock(canvas)

    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(encode_png(canvas))


if __name__ == "__main__":
    main()
