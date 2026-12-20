#!/usr/bin/env python3
"""Wordless comedy image: the world's worst guard dog helps a raccoon raid snacks.

Pure Python standard library only. Hand-written PNG encoder (zlib + struct)
and a small scanline rasterizer, rendered at 2x and downscaled for
anti-aliasing. No text, letters or signage anywhere in the picture.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)


# ---------------------------------------------------------------- rasterizer
def _row(y, x0, x1, color):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0))
    x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    start = (y * SW + x0) * 3
    buf[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _row(y, x0 * SS, x1 * SS, color)


def rrect(x0, y0, x1, y1, r, color):
    for yy in range(int(y0 * SS), int(y1 * SS) + 1):
        y = yy / SS
        inset = 0.0
        if y < y0 + r:
            d = (y0 + r) - y
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        elif y > y1 - r:
            d = y - (y1 - r)
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        _row(yy, (x0 + inset) * SS, (x1 - inset) * SS, color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    """Filled ellipse, optionally rotated (radians). Row-extent via quadratic."""
    c, s = math.cos(rot), math.sin(rot)
    reach = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
    reach_y = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    a = (c / rx) ** 2 + (s / ry) ** 2
    for yy in range(int((cy - reach_y) * SS), int((cy + reach_y) * SS) + 1):
        dy = yy / SS - cy
        b = 2.0 * dy * c * s * (1.0 / rx ** 2 - 1.0 / ry ** 2)
        cc = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1.0
        disc = b * b - 4.0 * a * cc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        dx0 = (-b - root) / (2.0 * a)
        dx1 = (-b + root) / (2.0 * a)
        _row(yy, (cx + dx0) * SS, (cx + dx1) * SS, color)
    _ = reach


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def poly(points, color):
    ys = [p[1] for p in points]
    n = len(points)
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        nodes = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _row(yy, nodes[i] * SS, nodes[i + 1] * SS, color)


def line(p1, p2, width, color):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(2, int(dist / max(2.0, width / 3.0)))
    for i in range(steps + 1):
        t = i / steps
        circle(p1[0] + (p2[0] - p1[0]) * t,
               p1[1] + (p2[1] - p1[1]) * t, width / 2.0, color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        line(points[i], points[i + 1], width, color)


def arc(cx, cy, r, a0, a1, width, color):
    pts = []
    steps = 40
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(pts, width, color)


def heart(cx, cy, s, color):
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.52, color)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.52, color)
    poly([(cx - s * 0.92, cy - s * 0.05), (cx + s * 0.92, cy - s * 0.05),
          (cx, cy + s * 1.05)], color)


def sparkle(cx, cy, s, color):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        r = s if i % 2 == 0 else s * 0.28
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(pts, color)


def star(cx, cy, s, color, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        a = rot + math.pi / 5 * i
        r = s if i % 2 == 0 else s * 0.45
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(pts, color)


# ------------------------------------------------------------------- palette
CREAM = (252, 238, 205)
WALL_TOP = (250, 226, 178)
WALL_BOT = (243, 199, 138)
FLOOR = (176, 116, 72)
FLOOR_D = (150, 94, 56)
NIGHT = (38, 52, 96)
MOON = (252, 236, 170)
WHITE = (255, 253, 248)
TEAL = (64, 145, 150)
TEAL_D = (46, 112, 118)
WOOD = (196, 138, 84)
WOOD_D = (160, 104, 60)
MINT = (168, 216, 200)
MINT_D = (128, 184, 168)
DOG = (240, 178, 92)
DOG_D = (214, 144, 62)
DOG_EAR = (166, 104, 52)
BELLY = (255, 240, 210)
INK = (52, 36, 28)
PINK = (244, 120, 140)
RED = (216, 64, 64)
NAVY = (52, 72, 140)
GOLD = (252, 200, 64)
GREY = (140, 146, 156)
GREY_D = (92, 98, 110)
GREY_L = (214, 218, 224)
COOKIE = (206, 150, 88)
COOKIE_D = (150, 96, 48)
CHIP = (92, 54, 32)
GLASS = (196, 228, 238)
GLASS_D = (150, 198, 214)


def cookie(cx, cy, r):
    circle(cx, cy + r * 0.08, r, COOKIE_D)
    circle(cx, cy, r, COOKIE)
    for dx, dy in ((-0.4, -0.3), (0.25, -0.45), (0.45, 0.2),
                   (-0.15, 0.35), (-0.55, 0.25), (0.1, 0.05)):
        circle(cx + dx * r, cy + dy * r, r * 0.14, CHIP)


def eye(cx, cy, r, look_x=0.35, look_y=-0.4, happy=False):
    if happy:
        arc(cx, cy + r * 0.4, r * 0.85, math.pi * 1.08, math.pi * 1.92,
            r * 0.34, INK)
        return
    ellipse(cx, cy, r * 0.82, r, WHITE)
    circle(cx + look_x * r * 0.4, cy + look_y * r * 0.4, r * 0.52, INK)
    circle(cx + look_x * r * 0.4 + r * 0.18,
           cy + look_y * r * 0.4 - r * 0.2, r * 0.17, WHITE)


# --------------------------------------------------------------------- scene
def draw():
    # wall gradient + floor
    for y in range(0, 836):
        t = y / 836.0
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        rect(0, y, W, y + 1, col)
    rect(0, 836, W, H, FLOOR)
    for x in range(0, W + 1, 128):
        line((x, 836), (x - 60, H), 5, FLOOR_D)
    rect(0, 830, W, 842, WOOD_D)
    ellipse(430, 946, 330, 56, (206, 92, 84))          # rug
    ellipse(430, 946, 280, 42, (226, 124, 104))
    ellipse(430, 946, 210, 30, (206, 92, 84))

    # window with moonlight (top left)
    rrect(52, 52, 316, 336, 18, WHITE)
    rrect(72, 72, 296, 316, 12, NIGHT)
    rect(178, 72, 190, 316, WHITE)
    rect(72, 186, 296, 198, WHITE)
    circle(238, 128, 34, MOON)
    circle(256, 116, 30, NIGHT)
    for sx, sy, sr in ((110, 110, 5), (140, 150, 4), (105, 245, 5),
                       (250, 250, 4), (140, 285, 4), (265, 175, 4)):
        sparkle(sx, sy, sr * 2.2, MOON)
    poly([(52, 52), (118, 52), (96, 220), (52, 260)], RED)      # curtains
    poly([(316, 52), (250, 52), (272, 220), (316, 260)], RED)
    rect(40, 330, 328, 348, WOOD)

    # hanging pans (top right of window)
    line((430, 60), (760, 60), 8, WOOD_D)
    for px, pr, pc in ((480, 40, GREY), (580, 32, (200, 110, 80)),
                       (675, 44, GREY_D)):
        line((px, 60), (px, 92), 7, INK)
        circle(px, 92 + pr, pr, pc)
        circle(px, 92 + pr, pr * 0.72, GREY_L)

    # fridge (right)
    rrect(806, 176, 978, 838, 22, MINT_D)
    rrect(818, 188, 966, 826, 18, MINT)
    rect(818, 420, 966, 432, MINT_D)
    rrect(936, 250, 948, 380, 6, GREY_D)
    rrect(936, 460, 948, 600, 6, GREY_D)
    for mx, my, mc in ((855, 250, RED), (895, 290, GOLD), (850, 340, TEAL),
                       (900, 520, PINK), (855, 600, NAVY)):
        circle(mx, my, 13, mc)
    heart(892, 660, 20, RED)

    # counter + cabinets
    rrect(36, 566, 796, 618, 10, WOOD_D)
    rrect(36, 560, 796, 596, 10, WOOD)
    rect(58, 618, 774, 838, TEAL_D)
    for i in range(3):
        x0 = 76 + i * 234
        rrect(x0, 640, x0 + 202, 818, 12, TEAL)
        circle(x0 + 101, 668, 11, GOLD)
    ellipse(420, 850, 300, 26, (140, 84, 48))           # soft shadow

    # snack bags + fruit bowl on the counter (left)
    for bx, bc in ((96, RED), (158, (240, 160, 48))):
        poly([(bx, 566), (bx + 8, 452), (bx + 30, 468), (bx + 52, 452),
              (bx + 60, 566)], bc)
        rect(bx + 7, 498, bx + 53, 534, CREAM)
        cookie(bx + 30, 516, 13)

    # open cookie jar (right of raccoon), lid tipped beside it
    rrect(662, 408, 782, 566, 26, GLASS_D)
    rrect(672, 418, 772, 556, 22, GLASS)
    cookie(706, 520, 30)
    cookie(742, 478, 28)
    cookie(702, 462, 26)
    ellipse(722, 414, 62, 14, GLASS_D)
    ellipse(722, 410, 52, 11, NIGHT)
    ellipse(640, 552, 34, 12, RED)
    circle(640, 544, 10, RED)
    cookie(612, 556, 17)
    cookie(770, 560, 14)

    # ---------------- dog tail (behind body), wagging hard out to the left
    polyline([(262, 806), (196, 800), (150, 756), (132, 696), (146, 646)],
             44, DOG_D)
    circle(148, 640, 26, BELLY)
    arc(150, 700, 78, math.pi * 0.92, math.pi * 1.32, 9, DOG_D)
    arc(150, 700, 108, math.pi * 0.95, math.pi * 1.28, 9, DOG_D)

    # ---------------- dog body, standing on hind legs, boosting
    ellipse(300, 902, 74, 30, DOG_D)                    # hind feet
    ellipse(478, 902, 74, 30, DOG_D)
    ellipse(318, 830, 52, 84, DOG)                      # legs
    ellipse(462, 830, 52, 84, DOG)
    ellipse(390, 724, 158, 176, DOG_D)                  # body outline-ish
    ellipse(390, 718, 150, 168, DOG)
    ellipse(390, 756, 96, 118, BELLY)                  # belly
    star(390, 712, 27, GOLD)                            # guard badge on belly
    star(390, 712, 17, (255, 226, 130))

    # ---------------- dog head: dopey, proud, tongue out
    ellipse(252, 452, 52, 118, DOG_EAR, rot=0.28)       # floppy ears
    ellipse(528, 452, 52, 118, DOG_EAR, rot=-0.28)
    ellipse(390, 466, 156, 142, DOG_D)
    ellipse(390, 460, 148, 134, DOG)
    ellipse(390, 392, 96, 62, (248, 196, 120))          # forehead shine
    # tilted guard cap
    ellipse(362, 336, 108, 52, NAVY, rot=-0.16)
    ellipse(362, 322, 84, 40, (72, 96, 168), rot=-0.16)
    ellipse(452, 356, 62, 16, NAVY, rot=-0.16)          # brim
    circle(362, 292, 15, GOLD)
    star(362, 330, 17, GOLD)
    # eyes looking up at the raccoon, brows raised
    eye(330, 442, 34, look_x=0.8, look_y=-0.8)
    eye(448, 442, 34, look_x=0.8, look_y=-0.8)
    arc(330, 404, 34, math.pi * 1.15, math.pi * 1.85, 10, DOG_EAR)
    arc(448, 404, 34, math.pi * 1.15, math.pi * 1.85, 10, DOG_EAR)
    ellipse(282, 510, 30, 18, PINK)                     # blush
    ellipse(498, 510, 30, 18, PINK)
    ellipse(390, 532, 88, 58, BELLY)                    # muzzle
    ellipse(390, 502, 34, 24, INK)                      # nose
    ellipse(378, 494, 12, 7, (120, 100, 92))
    arc(390, 516, 52, math.pi * 0.15, math.pi * 0.85, 9, INK)   # big grin
    rrect(358, 552, 422, 612, 28, PINK)                 # tongue lolling out
    line((390, 568), (390, 600), 6, (222, 92, 116))
    # collar
    arc(390, 548, 112, math.pi * 0.16, math.pi * 0.84, 22, RED)
    # raised arms in front of the body, clearly boosting the raccoon aloft
    line((272, 738), (506, 548), 62, DOG_D)
    line((272, 738), (506, 548), 48, DOG)
    line((502, 724), (600, 540), 62, DOG_D)
    line((502, 724), (600, 540), 48, DOG)
    ellipse(512, 542, 40, 26, BELLY, rot=-0.35)         # paws under its feet
    ellipse(606, 534, 40, 26, BELLY, rot=0.3)

    # ---------------- raccoon, boosted up, clutching the loot
    # striped tail hanging down in front of the cabinets
    tail_pts = [(624, 452), (646, 482), (660, 514), (662, 546),
                (650, 578), (632, 604)]
    for i in range(len(tail_pts) - 1):
        line(tail_pts[i], tail_pts[i + 1], 38,
             GREY if i % 2 == 0 else GREY_D)
    circle(626, 616, 20, GREY_L)
    ellipse(566, 462, 76, 84, GREY_D)                   # body
    ellipse(566, 458, 69, 77, GREY)
    ellipse(566, 490, 44, 50, GREY_L)                   # belly
    ellipse(528, 534, 30, 16, GREY_D, rot=-0.3)         # feet on dog paws
    ellipse(604, 528, 30, 16, GREY_D, rot=0.3)
    # head with bandit mask
    poly([(512, 342), (524, 288), (556, 326)], GREY_D)  # ears
    poly([(620, 342), (608, 288), (576, 326)], GREY_D)
    poly([(522, 330), (530, 302), (546, 324)], PINK)
    poly([(610, 330), (602, 302), (586, 324)], PINK)
    circle(566, 368, 66, GREY)
    ellipse(566, 362, 62, 30, GREY_D)                   # mask band
    eye(540, 362, 17, happy=True)
    eye(592, 362, 17, happy=True)
    ellipse(566, 406, 36, 26, GREY_L)                   # snout
    ellipse(566, 394, 13, 9, INK)
    arc(566, 400, 24, math.pi * 0.2, math.pi * 0.8, 7, INK)
    ellipse(512, 398, 15, 9, PINK)
    ellipse(620, 398, 15, 9, PINK)
    # arms hugging a stack of cookies low against its belly
    cookie(566, 478, 32)
    cookie(538, 452, 24)
    cookie(594, 452, 24)
    line((508, 446), (540, 488), 30, GREY)
    line((624, 446), (592, 488), 30, GREY)
    circle(542, 490, 16, GREY_D)
    circle(590, 490, 16, GREY_D)

    # crumbs + a dropped cookie trail
    for cx, cy in ((520, 600), (560, 624), (612, 606), (470, 640),
                   (660, 630)):
        circle(cx, cy, 6, COOKIE_D)
    cookie(648, 668, 20)

    # hearts + sparkles: pure pride, zero guarding
    heart(210, 330, 26, PINK)
    heart(668, 330, 22, RED)
    heart(596, 250, 17, PINK)
    sparkle(150, 420, 22, GOLD)
    sparkle(724, 300, 20, GOLD)
    sparkle(500, 268, 18, GOLD)
    sparkle(300, 240, 15, (255, 226, 130))

    # empty dog bowl + bone toy on the floor
    ellipse(150, 920, 72, 24, NAVY)
    ellipse(150, 908, 72, 22, (84, 108, 186))
    ellipse(150, 908, 52, 14, (52, 72, 140))
    line((700, 928), (772, 900), 26, CREAM)
    for bx, by in ((694, 916), (694, 942), (778, 888), (778, 914)):
        circle(bx, by, 17, CREAM)


# ----------------------------------------------------------------- PNG output
def downscale():
    out = bytearray(W * H * 3)
    stride = SW * 3
    for y in range(H):
        src = (2 * y) * stride
        dst = y * W * 3
        for x in range(W):
            i = src + x * 6
            j = dst + x * 3
            out[j] = (buf[i] + buf[i + 3] + buf[i + stride]
                      + buf[i + stride + 3]) >> 2
            out[j + 1] = (buf[i + 1] + buf[i + 4] + buf[i + stride + 1]
                          + buf[i + stride + 4]) >> 2
            out[j + 2] = (buf[i + 2] + buf[i + 5] + buf[i + stride + 2]
                          + buf[i + stride + 5]) >> 2
    return out


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, pixels):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += pixels[y * W * 3:(y + 1) * W * 3]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downscale())
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
