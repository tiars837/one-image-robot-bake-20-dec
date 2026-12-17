#!/usr/bin/env python3
"""Tiny earnest kitchen robot, dusted in flour, proudly holding a
hilariously lopsided sourdough loaf. Drawn procedurally, stdlib only,
deterministic. Writes /output/entry.png (1024x1024)."""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i] = int(px[i] * (1 - a) + c[0] * a)
        px[i + 1] = int(px[i + 1] * (1 - a) + c[1] * a)
        px[i + 2] = int(px[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(c) * (x1 - x0)
    for y in range(max(0, y0), min(H, y1)):
        i = (y * W + max(0, x0)) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    # scanline fill: per row solve the rotated-ellipse quadratic for x span
    cosr, sinr = math.cos(rot), math.sin(rot)
    r = max(rx, ry)
    row_c = bytes(c)
    for yy in range(int((cy - r) * S), int((cy + r) * S) + 1):
        dy = yy / S - cy
        # u=(dx*cosr+dy*sinr)/rx, v=(-dx*sinr+dy*cosr)/ry, u^2+v^2<=1
        a = (cosr / rx) ** 2 + (sinr / ry) ** 2
        b = 2 * dy * (cosr * sinr / rx ** 2 - sinr * cosr / ry ** 2)
        cc = (dy * sinr / rx) ** 2 + (dy * cosr / ry) ** 2 - 1
        disc = b * b - 4 * a * cc
        if disc < 0 or yy < 0 or yy >= H:
            continue
        sq = math.sqrt(disc)
        x0 = max(0, int((cx + (-b - sq) / (2 * a)) * S))
        x1 = min(W, int((cx + (-b + sq) / (2 * a)) * S) + 1)
        if x1 > x0:
            i = (yy * W + x0) * 3
            px[i:i + (x1 - x0) * 3] = row_c * (x1 - x0)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rrect(x0, y0, x1, y1, rad, c):
    rect(x0 + rad, y0, x1 - rad, y1, c)
    rect(x0, y0 + rad, x1, y1 - rad, c)
    for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                   (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
        circle(cx, cy, rad, c)


def capsule(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        yy = y / S
        xs = []
        for i in range(len(pts)):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % len(pts)]
            if (ay <= yy < by) or (by <= yy < ay):
                xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(xs[i], yy, xs[i + 1], yy + 1.0 / S, c)


def ring(cx, cy, r, w, c):
    for y in range(int((cy - r - w) * S), int((cy + r + w) * S) + 1):
        for x in range(int((cx - r - w) * S), int((cx + r + w) * S) + 1):
            d = math.hypot(x / S - cx, y / S - cy)
            if abs(d - r) <= w / 2:
                put(x, y, c)


def arc(cx, cy, r, a0, a1, w, c):
    steps = 220
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, c)


# palette
CREAM = (252, 240, 214)
WALL = (250, 227, 190)
WALL2 = (244, 205, 155)
FLOOR = (196, 132, 84)
FLOOR2 = (170, 108, 66)
TEAL = (64, 145, 150)
TEAL_D = (42, 105, 112)
STEEL = (198, 214, 222)
STEEL_D = (140, 165, 178)
STEEL_L = (232, 242, 246)
INK = (52, 44, 48)
CRUST = (196, 116, 44)
CRUST_D = (150, 80, 30)
CRUST_L = (232, 164, 88)
SCORE = (250, 226, 178)
FLOUR = (255, 252, 244)
PINK = (248, 160, 150)
RED = (214, 84, 70)
YELLOW = (250, 196, 84)
GREEN = (110, 168, 96)
BROWN = (110, 72, 44)


def background():
    rect(0, 0, 1024, 1024, WALL)
    for i in range(9):  # soft wall stripes
        rect(i * 128, 0, i * 128 + 64, 800, WALL2 if i % 2 else WALL)
    # window with morning light, left
    rrect(70, 90, 330, 420, 26, BROWN)
    rrect(92, 112, 308, 398, 18, (190, 226, 240))
    circle(150, 180, 42, YELLOW)
    ellipse(240, 300, 90, 34, FLOUR)
    ellipse(160, 340, 80, 28, FLOUR)
    rect(192, 112, 208, 398, BROWN)
    rect(92, 246, 308, 262, BROWN)
    # shelf with jars, right
    rect(700, 300, 960, 322, BROWN)
    for jx, jc, jh in ((730, RED, 90), (800, TEAL, 120), (880, YELLOW, 80)):
        rrect(jx, 300 - jh, jx + 56, 300, 12, jc)
        rect(jx + 6, 300 - jh - 16, jx + 50, 300 - jh, BROWN)
    # hanging pans
    capsule(760, 90, 760, 150, 8, INK)
    circle(760, 196, 48, STEEL_D)
    circle(760, 196, 38, STEEL)
    capsule(880, 90, 880, 140, 8, INK)
    circle(880, 180, 40, STEEL_D)
    circle(880, 180, 31, STEEL)
    # bunting
    for i in range(7):
        bx = 90 + i * 140
        by = 52 + int(26 * math.sin(i * 1.1))
        poly([(bx, by), (bx + 84, by + 6), (bx + 42, by + 74)],
             [RED, TEAL, YELLOW, GREEN][i % 4])
    # floor + rug
    rect(0, 800, 1024, 1024, FLOOR)
    for i in range(6):
        rect(0, 800 + i * 38, 1024, 806 + i * 38, FLOOR2)
    ellipse(512, 920, 360, 74, RED)
    ellipse(512, 920, 316, 58, (226, 120, 96))
    ellipse(512, 920, 262, 42, CREAM)
    # flour sack left, bowl right
    poly([(120, 900), (150, 760), (250, 760), (286, 900)], (226, 200, 160))
    rect(150, 740, 252, 776, (206, 176, 132))
    ellipse(201, 752, 44, 16, FLOUR)
    ellipse(830, 880, 104, 30, TEAL_D)
    poly([(736, 862), (924, 862), (884, 946), (776, 946)], TEAL)
    ellipse(830, 856, 76, 24, FLOUR)
    capsule(880, 800, 930, 862, 16, BROWN)  # spoon


def loaf():
    """The star: a huge lopsided sourdough, bulging left, drooping right,
    held high above the robot's head. Centre ~ (512, 300)."""
    # soft shadow under loaf handled by robot layer order
    ellipse(425, 285, 225, 175, CRUST, rot=-0.12)      # big left bulge
    ellipse(655, 345, 145, 120, CRUST, rot=0.38)       # drooping right end
    ellipse(520, 320, 205, 150, CRUST, rot=0.04)
    ellipse(425, 240, 195, 128, CRUST_L, rot=-0.12)    # top light
    ellipse(628, 308, 112, 86, CRUST_L, rot=0.38)
    ellipse(512, 432, 210, 58, CRUST_D)                # baked underside
    ellipse(512, 416, 200, 54, CRUST)
    # flour dusting on top
    for fx, fy, fr in ((340, 232, 52), (470, 205, 64), (600, 252, 46),
                       (700, 322, 34), (405, 268, 40)):
        ellipse(fx, fy, fr, fr * 0.42, FLOUR, rot=-0.12)
    # scoring slashes (pale, opened)
    for sx, sy, ln, rot in ((360, 282, 120, -0.5), (500, 252, 140, -0.45),
                            (632, 300, 105, -0.35)):
        ellipse(sx, sy, ln / 2, 17, SCORE, rot=rot)
        ellipse(sx, sy, ln / 2 - 14, 9, (255, 240, 205), rot=rot)
    # one brave ear sticking up
    poly([(438, 150), (512, 92), (548, 172), (478, 196)], CRUST_D)
    poly([(458, 154), (512, 110), (534, 172), (486, 186)], CRUST_L)
    # steam curls
    for sx in (360, 512, 656):
        for i in range(26):
            t = i / 25
            circle(sx + 20 * math.sin(t * 5.2), 150 - t * 92,
                   7 - t * 3, (255, 255, 255))


def robot():
    cx = 512
    # stubby legs + shoes
    capsule(cx - 62, 806, cx - 70, 876, 44, STEEL_D)
    capsule(cx + 62, 806, cx + 70, 876, 44, STEEL_D)
    ellipse(cx - 82, 892, 62, 26, RED)
    ellipse(cx + 82, 892, 62, 26, RED)
    rect(cx - 144, 902, cx - 20, 918, INK)
    rect(cx + 20, 902, cx + 144, 918, INK)
    # arms raised high, hands pressed under the loaf
    capsule(cx - 118, 690, cx - 172, 478, 46, STEEL_D)
    capsule(cx + 118, 690, cx + 188, 492, 46, STEEL_D)
    capsule(cx - 118, 690, cx - 172, 478, 34, STEEL)
    capsule(cx + 118, 690, cx + 188, 492, 34, STEEL)
    # body: round teal belly with apron
    ellipse(cx, 712, 148, 132, TEAL)
    ellipse(cx, 700, 148, 126, TEAL)
    ellipse(cx - 44, 656, 62, 46, (96, 178, 182))
    poly([(cx - 96, 640), (cx + 96, 640), (cx + 118, 828), (cx - 118, 828)],
         CREAM)
    rect(cx - 96, 640, cx + 96, 664, RED)
    rrect(cx - 52, 740, cx + 52, 806, 14, (240, 222, 190))  # apron pocket
    circle(cx, 712, 17, YELLOW)                              # heart light
    circle(cx - 6, 706, 6, FLOUR)
    # neck + head
    rect(cx - 30, 560, cx + 30, 606, STEEL_D)
    rrect(cx - 128, 428, cx + 128, 586, 62, STEEL)
    rrect(cx - 128, 428, cx + 128, 500, 62, STEEL_L)
    # ear knobs
    circle(cx - 138, 508, 26, RED)
    circle(cx + 138, 508, 26, RED)
    circle(cx - 138, 508, 12, YELLOW)
    circle(cx + 138, 508, 12, YELLOW)
    # face screen
    rrect(cx - 104, 452, cx + 104, 566, 48, (38, 52, 64))
    # big earnest eyes looking UP at the loaf
    for ex in (cx - 48, cx + 48):
        ellipse(ex, 496, 30, 38, FLOUR)
        circle(ex, 480, 17, INK)
        circle(ex - 6, 472, 6, FLOUR)
    # raised brows
    arc(cx - 48, 470, 34, math.pi * 1.15, math.pi * 1.85, 9, YELLOW)
    arc(cx + 48, 470, 34, math.pi * 1.15, math.pi * 1.85, 9, YELLOW)
    # open proud smile
    ellipse(cx, 540, 30, 20, (120, 52, 48))
    ellipse(cx, 550, 20, 11, PINK)
    rect(cx - 30, 522, cx + 30, 534, (38, 52, 64))
    # rosy cheeks
    ellipse(cx - 82, 534, 20, 13, PINK)
    ellipse(cx + 82, 534, 20, 13, PINK)
    # chef hat, tilted, flour-dusted (squashed under the loaf)
    ellipse(cx + 58, 420, 96, 44, FLOUR, rot=0.18)
    circle(cx + 6, 398, 52, FLOUR)
    circle(cx + 76, 388, 58, FLOUR)
    circle(cx + 132, 412, 42, FLOUR)
    rrect(cx - 34, 416, cx + 168, 452, 16, (240, 234, 222))
    # hands gripping loaf underside
    for hx, hy in ((cx - 182, 462), (cx + 198, 476)):
        circle(hx, hy, 34, STEEL)
        for f in (-22, 0, 22):
            capsule(hx + f, hy - 8, hx + f * 1.25, hy - 44, 17, STEEL)
    # flour dust all over: head, shoulders, apron, shoes
    for fx, fy, fr in ((cx - 96, 448, 26), (cx + 104, 470, 20),
                       (cx - 128, 640, 30), (cx + 122, 668, 24),
                       (cx - 60, 790, 34), (cx + 74, 762, 26),
                       (cx - 84, 884, 22), (cx + 90, 888, 18),
                       (cx - 170, 580, 18), (cx + 182, 596, 16)):
        ellipse(fx, fy, fr, fr * 0.55, FLOUR)
    # flour handprints on apron
    for hx, hy in ((cx - 66, 700), (cx + 70, 716)):
        circle(hx, hy, 15, FLOUR)
        for f in (-14, -5, 5, 14):
            capsule(hx + f, hy - 6, hx + f * 1.3, hy - 26, 8, FLOUR)


def sparkles():
    for sx, sy, sr in ((196, 470, 26), (828, 470, 30), (250, 640, 20),
                       (786, 648, 22), (150, 330, 18), (880, 340, 18)):
        poly([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
              (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
              (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
              (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)], YELLOW)


def flour_clouds():
    seed = 7
    for i in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        fx = 180 + seed % 660
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        fy = 380 + seed % 520
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        fr = 3 + seed % 9
        for y in range(int((fy - fr) * S), int((fy + fr) * S) + 1):
            for x in range(int((fx - fr) * S), int((fx + fr) * S) + 1):
                if (x / S - fx) ** 2 + (y / S - fy) ** 2 <= fr * fr:
                    blend(x, y, FLOUR, 0.75)


def downscale():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            o = (y * 1024 + x) * 3
            n = S * S
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * 3072:(y + 1) * 3072]
                   for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    loaf()
    robot()
    flour_clouds()
    sparkles()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        p = os.path.join(out_dir, name)
        if os.path.isfile(p):
            os.remove(p)
    write_png(os.path.join(out_dir, "entry.png"), downscale())


if __name__ == "__main__":
    main()
