#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A serene, haloed cat raises one paw as if swearing its innocence while its
other front paw is still inside the goldfish bowl. Pure-stdlib rasterizer:
draws bold flat shapes into an RGB buffer and writes a PNG to
/output/entry.png (override with ENTRY_OUT for local tests).
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        else:
            for c in range(3):
                buf[i + c] = int(buf[i + c] * (1 - alpha) + color[c] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
            blend(x, y, color, alpha)


def ellipse_ring(cx, cy, rx, ry, thick, color, alpha=1.0):
    for y in range(max(0, int(cy - ry - thick)), min(H, int(cy + ry + thick) + 1)):
        for x in range(max(0, int(cx - rx - thick)), min(W, int(cx + rx + thick) + 1)):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) <= thick / 2:
                blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, alpha)


def capsule(x1, y1, x2, y2, r, color, alpha=1.0):
    lo_x, hi_x = int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 2)
    lo_y, hi_y = int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 2)
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1
    for y in range(max(0, lo_y), min(H, hi_y)):
        for x in range(max(0, lo_x), min(W, hi_x)):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
            px, py = x1 + t * dx, y1 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                blend(x, y, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, r, color, alpha=1.0):
    steps = 60
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], r, color, alpha)
        prev = p


# Palette
CREAM = (250, 238, 214)
WALL = (246, 226, 188)
FLOOR = (222, 178, 128)
RUG = (196, 90, 74)
RUG_IN = (214, 116, 94)
CAT = (74, 74, 92)        # slate-grey cat: silhouette reads at thumbnail
CAT_DARK = (52, 52, 70)
BELLY = (238, 232, 222)
PINK = (242, 150, 160)
GOLD = (245, 190, 60)
WATER = (86, 178, 224)
GLASS = (190, 228, 246)
FISH = (248, 138, 44)
INK = (38, 36, 48)
WHITE = (255, 252, 246)


def draw():
    # Room: wall, floor, rug.
    rect(0, 0, W, 760, WALL)
    rect(0, 760, W, H, FLOOR)
    rect(0, 752, W, 764, (200, 156, 106))
    ellipse(512, 905, 470, 105, RUG)
    ellipse(512, 905, 400, 82, RUG_IN)

    # Tail curling around the cat's right side (viewer right of body base).
    arc(430, 800, 215, 95, math.radians(-15), math.radians(150), 34, CAT)
    arc(430, 800, 215, 95, math.radians(-15), math.radians(38), 34, CAT_DARK)

    # Body: sitting, upright, prim.
    ellipse(405, 660, 185, 235, CAT)
    polygon([(255, 520), (555, 520), (600, 880), (210, 880)], CAT)
    ellipse(405, 720, 105, 165, BELLY)
    # Haunches + hind feet.
    ellipse(262, 838, 88, 62, CAT)
    ellipse(548, 838, 88, 62, CAT)
    ellipse(268, 884, 72, 30, CAT_DARK)
    ellipse(542, 884, 72, 30, CAT_DARK)

    # Raised oath paw (viewer left): arm up beside the head, beans showing.
    capsule(300, 600, 205, 420, 44, CAT)
    ellipse(198, 392, 56, 66, CAT)
    ellipse(198, 412, 30, 26, PINK)                       # main pad
    for tx, ty in [(162, 362), (190, 348), (218, 348), (240, 366)]:
        ellipse(tx, ty, 13, 16, PINK)                     # toe beans

    # Guilty arm reaching right and down into the fishbowl.
    capsule(505, 610, 700, 665, 42, CAT)

    # Head.
    polygon([(272, 330), (300, 168), (398, 262)], CAT)    # left ear
    polygon([(538, 330), (510, 168), (412, 262)], CAT)    # right ear
    polygon([(296, 308), (312, 212), (372, 266)], PINK)
    polygon([(514, 308), (498, 212), (438, 266)], PINK)
    ellipse(405, 378, 168, 148, CAT)
    ellipse(405, 438, 92, 66, BELLY)                      # muzzle patch
    # Serene closed eyes (gentle downward arcs) + calm brows.
    arc(332, 372, 42, 26, math.radians(15), math.radians(165), 8, WHITE)
    arc(478, 372, 42, 26, math.radians(15), math.radians(165), 8, WHITE)
    # Nose + tiny blameless smile.
    polygon([(388, 420), (422, 420), (405, 440)], PINK)
    arc(388, 438, 20, 14, math.radians(10), math.radians(140), 6, INK)
    arc(422, 438, 20, 14, math.radians(40), math.radians(170), 6, INK)
    # Whiskers.
    for (x1, y1, x2, y2) in [(300, 430, 238, 418), (302, 452, 244, 456),
                             (510, 430, 614, 414), (508, 452, 606, 458)]:
        capsule(x1, y1, x2, y2, 4, WHITE, 0.85)
    # Blush of innocence.
    ellipse(300, 448, 30, 16, PINK, 0.55)
    ellipse(510, 448, 30, 16, PINK, 0.55)

    # Halo, slightly tilted by offsetting a second faint ring.
    ellipse_ring(405, 150, 118, 34, 17, GOLD)
    ellipse_ring(405, 150, 118, 34, 7, (255, 222, 120))

    # Fishbowl (viewer right): glass bowl, water, paw inside, fish staring.
    ellipse(762, 902, 150, 26, (160, 110, 78))            # stand shadow/base
    # Water body first (lower bowl), then submerged paw, then fish.
    ellipse(762, 735, 168, 158, WATER)
    rect(594, 560, 930, 712, WALL)                        # flatten top of water
    ellipse(762, 712, 168, 34, (120, 200, 238))           # water surface
    # Guilty arm again over the flattened backdrop, so it visibly connects
    # the cat's shoulder to the paw in the water.
    capsule(520, 618, 712, 678, 42, CAT)
    # Submerged guilty paw (drawn over water, under glass sheen).
    capsule(700, 665, 748, 770, 40, CAT)
    ellipse(752, 788, 52, 44, CAT)
    for tx in (722, 750, 778):
        ellipse(tx, 820, 12, 14, PINK)
    # Goldfish fleeing to the far side, eye wide at the viewer.
    ellipse(845, 790, 56, 38, FISH)
    polygon([(800, 790), (756, 752), (762, 828)], FISH)   # tail
    polygon([(838, 756), (866, 726), (884, 762)], FISH)   # top fin
    ellipse(872, 782, 13, 13, WHITE)
    ellipse(875, 782, 7, 7, INK)
    arc(896, 798, 10, 8, math.radians(90), math.radians(270), 4, INK)
    # Bubbles rising from the paw.
    for bx, by, br in [(712, 700, 11), (736, 664, 8), (706, 640, 6)]:
        ellipse_ring(bx, by, br, br, 4, WHITE, 0.9)
    # Glass: rim + translucent body + highlight.
    ellipse_ring(762, 735, 172, 162, 10, GLASS, 0.9)
    ellipse(762, 735, 172, 162, GLASS, 0.16)
    ellipse_ring(762, 712, 172, 36, 9, GLASS, 0.95)
    arc(700, 740, 130, 120, math.radians(120), math.radians(205), 10, WHITE, 0.5)
    # Splash droplets above the bowl where the paw went in.
    for dx, dy, dr in [(668, 648, 10), (700, 622, 8), (648, 612, 7), (728, 640, 6)]:
        ellipse(dx, dy, dr, dr + 4, WATER)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * W * 3:(y + 1) * W * 3])
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    size = write_png(out)
    assert size <= 1_048_576, size
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
