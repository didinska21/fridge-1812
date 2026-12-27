#!/usr/bin/env python3
"""The fridge at 3 a.m.: the pickles' poker game, one cake slice missing.

100% Python standard library (math/os/struct/zlib). Draws a 1024x1024 PNG
with a tiny scanline rasterizer and writes it to /output/entry.png
(override with the ENTRY_OUT environment variable for local tests).
Deterministic: every prop sits at fixed coordinates.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    if x1 <= x0:
        return
    row = bytes(c) * (x1 - x0)
    for y in range(max(0, int(y0)), min(H, int(y1))):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def blend_rect(x0, y0, x1, y1, c, a):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    for y in range(max(0, int(y0)), min(H, int(y1))):
        i = (y * W + x0) * 3
        for x in range(x0, x1):
            j = i + (x - x0) * 3
            buf[j] = int(buf[j] * (1 - a) + c[0] * a)
            buf[j + 1] = int(buf[j + 1] * (1 - a) + c[1] * a)
            buf[j + 2] = int(buf[j + 2] * (1 - a) + c[2] * a)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(cx - dx, y, cx + dx, y + 1, c)


def blend_ellipse(cx, cy, rx, ry, c, a):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        blend_rect(cx - dx, y, cx + dx, y + 1, c, a)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            if ay == by:
                continue
            if min(ay, by) <= y < max(ay, by):
                xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(xs[i], y, xs[i + 1], y + 1, c)


def line(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def eyes(cx, cy, gap, r, look_x=0, look_y=0):
    for s in (-1, 1):
        circle(cx + s * gap, cy, r, (250, 250, 245))
        circle(cx + s * gap + look_x, cy + look_y, r * 0.45, (25, 25, 35))


def card(cx, cy, w, h, ang, suit):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
           for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2),
                          (w / 2, h / 2), (-w / 2, h / 2))]
    poly([(x + 3, y + 4) for x, y in pts], (15, 40, 35))
    poly(pts, (252, 250, 240))
    circle(cx, cy, w * 0.16, suit)
    circle(cx - w * 0.3, cy - h * 0.32, w * 0.09, suit)


def pickle(cx, cy, rx, ry, look_x, mouth):
    ellipse(cx, cy, rx + 5, ry + 5, (28, 80, 38))
    ellipse(cx, cy, rx, ry, (74, 160, 72))
    ellipse(cx - rx * 0.35, cy - ry * 0.2, rx * 0.28, ry * 0.55, (105, 190, 95))
    for dx, dy in ((-0.5, -0.55), (0.45, -0.35), (-0.2, 0.05),
                   (0.55, 0.3), (-0.55, 0.45), (0.1, 0.65)):
        circle(cx + dx * rx, cy + dy * ry, rx * 0.13, (140, 210, 120))
    eyes(cx, cy - ry * 0.45, rx * 0.38, rx * 0.3, look_x, 2)
    if mouth == "grin":
        ellipse(cx, cy - ry * 0.18, rx * 0.34, ry * 0.1, (30, 60, 30))
        rect(cx - rx * 0.34, cy - ry * 0.28, cx + rx * 0.34, cy - ry * 0.18,
             (74, 160, 72))
    elif mouth == "o":
        circle(cx, cy - ry * 0.15, rx * 0.16, (30, 60, 30))
    else:  # flat poker face
        rect(cx - rx * 0.3, cy - ry * 0.16, cx + rx * 0.3, cy - ry * 0.12,
             (30, 60, 30))


def chips(cx, cy, colors):
    for i, c in enumerate(colors):
        ellipse(cx, cy - i * 11, 27, 10, c)
        ellipse(cx, cy - i * 11 - 3, 27, 9, tuple(min(255, v + 45) for v in c))


def draw():
    # night kitchen wall + floor
    for y in range(0, H, 8):
        t = y / H
        rect(0, y, W, y + 8, (int(16 + 14 * t), int(22 + 16 * t),
                              int(48 + 26 * t)))
    rect(0, 955, W, H, (24, 26, 52))
    # wall clock: exactly 3:00
    circle(82, 150, 54, (30, 34, 70))
    circle(82, 150, 47, (238, 240, 235))
    for k in range(12):
        a = k * math.pi / 6
        circle(82 + 38 * math.sin(a), 150 - 38 * math.cos(a), 3, (60, 64, 90))
    line(82, 150, 82, 118, 7, (35, 38, 60))   # minute hand up
    line(82, 150, 112, 150, 9, (35, 38, 60))  # hour hand at 3
    circle(82, 150, 6, (200, 60, 60))
    # crescent moon, top right
    circle(948, 120, 40, (245, 230, 170))
    circle(968, 108, 36, (22, 30, 64))

    # fridge shell + interior
    rrect(146, 56, 884, 974, 38, (90, 104, 116))
    rrect(156, 66, 874, 964, 34, (196, 208, 214))
    rrect(188, 96, 842, 934, 24, (20, 66, 78))
    for y in range(110, 934, 8):
        t = (y - 110) / 824
        rect(200, y, 830, y + 8, (int(26 + 10 * t), int(84 - 22 * t),
                                  int(98 - 24 * t)))
    # bulb glow
    blend_ellipse(515, 150, 330, 190, (255, 224, 140), 0.20)
    blend_ellipse(515, 150, 190, 120, (255, 232, 160), 0.22)
    rect(498, 96, 532, 122, (70, 78, 86))
    circle(515, 140, 24, (255, 240, 180))
    circle(515, 140, 15, (255, 250, 215))

    # top shelf (base y=302): milk guard, jam, cheese, eggs
    rect(200, 302, 830, 314, (150, 205, 215))
    poly([(238, 302), (238, 196), (282, 158), (326, 196), (326, 302)],
         (242, 244, 240))
    poly([(238, 196), (282, 158), (326, 196)], (70, 130, 200))
    rect(238, 238, 326, 302, (120, 180, 225))
    eyes(282, 222, 17, 11, 3, 3)
    line(240, 258, 206, 288, 11, (220, 226, 228))  # guard arm, palm out
    circle(203, 290, 13, (242, 244, 240))
    rrect(356, 206, 434, 302, 14, (196, 44, 58))   # jam jar
    rect(350, 188, 440, 210, (240, 190, 70))
    eyes(395, 248, 16, 10, -3, 2)
    poly([(462, 302), (462, 238), (580, 302)], (246, 196, 66))  # cheese wedge
    for hx, hy, hr in ((500, 278, 13), (540, 288, 10), (486, 256, 8)):
        circle(hx, hy, hr, (222, 160, 44))
    eyes(512, 262, 15, 9, 3, 2)
    rrect(618, 252, 806, 302, 10, (214, 196, 168))  # egg carton
    for ex in (656, 712, 768):
        ellipse(ex, 238, 27, 34, (250, 246, 232))
        eyes(ex, 232, 10, 7, -2, 2)

    # middle shelf (base y=524): ketchup, mustard, guilty cake
    rect(200, 524, 830, 536, (150, 205, 215))
    rrect(244, 392, 318, 524, 18, (208, 48, 44))    # ketchup
    poly([(262, 392), (300, 392), (290, 356), (272, 356)], (208, 48, 44))
    rect(268, 338, 294, 358, (245, 245, 240))
    eyes(281, 448, 15, 10, 4, 2)
    rrect(338, 412, 404, 524, 16, (240, 190, 52))   # mustard
    poly([(354, 412), (388, 412), (380, 380), (362, 380)], (240, 190, 52))
    eyes(371, 462, 14, 9, 4, 2)
    ellipse(706, 524, 118, 16, (226, 232, 234))     # cake plate
    rrect(612, 424, 714, 520, 12, (248, 214, 196))  # cake body, slice gone
    rect(612, 462, 714, 478, (238, 140, 160))
    rrect(612, 404, 714, 440, 14, (250, 160, 180))  # frosting
    for bx in (642, 688):
        circle(bx, 402, 13, (206, 40, 70))          # cherries
    # the missing slice: a conspicuous empty wedge, dashed pink outline
    # around bare shelf-dark space on the plate where the slice used to be
    wedge = [(714, 406), (790, 440), (790, 502), (714, 522)]
    poly(wedge, (31, 74, 87))
    ellipse(754, 514, 28, 7, (250, 160, 180))  # frosting smear on plate
    for dx, dy in ((724, 500), (748, 512), (700, 516), (770, 498)):
        circle(dx, dy, 7, (226, 188, 140))
    for (ax, ay), (bx, by) in zip(wedge, wedge[1:] + wedge[:1]):
        steps = max(2, int(math.hypot(bx - ax, by - ay) // 9))
        for i in range(steps + 1):
            if i % 2 == 0:
                circle(ax + (bx - ax) * i / steps,
                       ay + (by - ay) * i / steps, 6, (252, 170, 195))
    eyes(660, 452, 15, 10, 5, 0)                    # cake looks away, guilty
    line(596, 524, 640, 452, 8, (200, 208, 214))    # leaning fork
    for fx in (-9, 0, 9):
        line(640 + fx, 452, 646 + fx, 428, 5, (200, 208, 214))
    # crumb trail sneaking down toward the poker table
    for cx, cy, r in ((700, 560, 6), (668, 600, 5), (640, 644, 6),
                      (622, 690, 5), (612, 726, 4)):
        circle(cx, cy, r, (226, 188, 140))

    # dealer pickle behind the table, red visor
    pickle(515, 618, 52, 96, 0, "flat")
    ellipse(515, 548, 58, 20, (206, 48, 52))
    rect(457, 540, 573, 552, (206, 48, 52))
    # pink frosting smeared on the dealer's chin: the slice thief, caught
    ellipse(515, 630, 27, 14, (250, 160, 180))
    ellipse(496, 621, 15, 10, (252, 175, 195))
    ellipse(534, 623, 13, 9, (248, 148, 172))
    circle(523, 647, 8, (250, 160, 180))   # drip
    circle(504, 645, 6, (252, 175, 195))
    for dx, dy in ((508, 628), (526, 634), (516, 620)):
        circle(dx, dy, 3, (252, 226, 204))  # crumbs stuck in the frosting

    # poker table: a big plate with green felt
    ellipse(515, 786, 318, 128, (226, 232, 234))
    ellipse(515, 778, 300, 118, (34, 120, 76))
    ellipse(515, 772, 262, 96, (42, 140, 88))
    card(452, 768, 54, 76, -0.18, (206, 40, 60))
    card(515, 778, 54, 76, 0.05, (35, 35, 45))
    card(578, 768, 54, 76, 0.2, (206, 40, 60))
    chips(368, 812, [(206, 48, 52), (60, 110, 210), (240, 190, 52)])
    chips(662, 812, [(60, 110, 210), (240, 190, 52), (206, 48, 52),
                     (150, 80, 190)])
    chips(515, 848, [(240, 190, 52), (206, 48, 52)])
    for px, py in ((420, 826), (610, 826), (486, 716), (548, 716)):
        circle(px, py, 11, (120, 200, 90))          # pea chips scattered

    # the two players, cards in hand
    pickle(268, 700, 58, 118, 4, "grin")
    line(312, 716, 366, 742, 15, (74, 160, 72))
    card(384, 736, 50, 70, -0.35, (206, 40, 60))
    card(404, 744, 50, 70, -0.1, (35, 35, 45))
    pickle(762, 700, 58, 118, -4, "o")
    line(718, 716, 664, 742, 15, (74, 160, 72))
    card(646, 736, 50, 70, 0.35, (35, 35, 45))
    card(626, 744, 50, 70, 0.1, (206, 40, 60))

    # spectators: carrot + broccoli peeking from the crisper
    poly([(206, 934), (244, 934), (225, 846)], (240, 128, 44))
    for a in (-0.5, 0, 0.5):
        line(225, 850, 225 + 30 * math.sin(a), 850 - 38 * math.cos(a),
             9, (70, 170, 80))
    eyes(225, 890, 11, 8, 3, -2)
    rect(770, 892, 800, 934, (150, 200, 130))
    for bx, by, br in ((748, 872, 34), (792, 856, 40), (828, 876, 32),
                       (770, 838, 30), (812, 836, 28)):
        circle(bx, by, br, (52, 140, 70))
    eyes(788, 868, 14, 9, -3, -2)

    # warm light pool over the game
    blend_ellipse(515, 730, 340, 230, (255, 226, 150), 0.10)


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png_bytes())


if __name__ == "__main__":
    main()
