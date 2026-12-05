#!/usr/bin/env python3
"""Draw the Cutest Puppy — a programmatic portrait of a golden puppy.

Renders one 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default
/output/entry.png). Python 3 standard library only; the PNG encoder is
written by hand because the grader sandbox has no imaging libraries.

The picture: "Milo", a golden-cream puppy, face forward, huge glossy eyes,
floppy caramel ears, a pink tongue peeking out, tiny front paws — drawn to
make the viewer say "aww" at first glance. Deterministic: fixed seed, no
network, no file reads, no time dependence.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
OUT = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.umask(0o022)

buf = bytearray(W * H * 3)
rng = random.Random(20261206)

GOLD = (238, 193, 122)
GOLD_DEEP = (219, 164, 92)
CARAMEL = (196, 132, 66)
CARAMEL_DEEP = (168, 108, 52)
CREAM = (251, 240, 216)
CREAM_DEEP = (244, 224, 188)
DARK = (52, 36, 26)
NOSE = (46, 30, 24)
PINK = (240, 150, 150)
PINK_DEEP = (228, 120, 130)
TONGUE = (244, 140, 150)
HEART = (235, 90, 100)
WHITE = (255, 255, 255)
INK = (74, 52, 36)
SHADOW = (120, 80, 40)


def put(x, y, r, g, b, a):
    """Alpha-blend one pixel."""
    if 0 <= x < W and 0 <= y < H and a > 0:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
        else:
            na = 255 - a
            buf[i] = (r * a + buf[i] * na) // 255
            buf[i + 1] = (g * a + buf[i + 1] * na) // 255
            buf[i + 2] = (b * a + buf[i + 2] * na) // 255


def _row_span(cx, cy, rx, ry, y, q, ca, sa):
    """x-range (float) of a rotated ellipse at row y for level q; None if empty."""
    dy = y - cy
    a = (ca * ca) / (rx * rx) + (sa * sa) / (ry * ry)
    b = 2.0 * dy * (ca * sa / (rx * rx) - sa * ca / (ry * ry))
    c = dy * dy * ((sa * sa) / (rx * rx) + (ca * ca) / (ry * ry)) - q
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    return ((-b - sq) / (2.0 * a) + cx, (-b + sq) / (2.0 * a) + cx)


def ellipse(cx, cy, rx, ry, color, alpha=255, feather=2.0, rot=0.0):
    """Filled (possibly rotated) ellipse with a soft feathered edge.

    Interior is filled fast (slice assignment when opaque); only the thin
    feather band is blended per pixel, so big shapes stay quick.
    """
    r, g, b = color
    ca, sa = math.cos(rot), math.sin(rot)
    ex = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
    ey = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
    y0 = max(0, int(cy - ey) - 1)
    y1 = min(H - 1, int(cy + ey) + 1)
    f = min(0.45, feather / max(rx, ry))
    inner_q = (1.0 - f) ** 2
    edge_span = 1.0 - inner_q
    for y in range(y0, y1 + 1):
        outer = _row_span(cx, cy, rx, ry, y, 1.0, ca, sa)
        if outer is None:
            continue
        xa, xb = outer
        x0 = max(0, int(math.ceil(xa)))
        x1 = min(W - 1, int(math.floor(xb)))
        if x1 < x0:
            continue
        inner = _row_span(cx, cy, rx, ry, y, inner_q, ca, sa)
        if inner is not None:
            ia, ib = inner
            xi0 = max(x0, int(math.ceil(ia)))
            xi1 = min(x1, int(math.floor(ib)))
        else:
            xi0, xi1 = x0, x0 - 1
        dy = y - cy
        # Left feather band.
        for x in range(x0, xi0):
            dx = x - cx
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            q = u * u + v * v
            fac = (1.0 - q) / edge_span
            if fac <= 0.0:
                continue
            put(x, y, r, g, b, int(alpha * min(1.0, fac)))
        # Interior run.
        if xi1 >= xi0:
            i0 = (y * W + xi0) * 3
            i1 = (y * W + xi1 + 1) * 3
            if alpha >= 255:
                buf[i0:i1] = bytes((r, g, b)) * (xi1 - xi0 + 1)
            else:
                na = 255 - alpha
                for i in range(i0, i1, 3):
                    buf[i] = (r * alpha + buf[i] * na) // 255
                    buf[i + 1] = (g * alpha + buf[i + 1] * na) // 255
                    buf[i + 2] = (b * alpha + buf[i + 2] * na) // 255
        # Right feather band.
        for x in range(xi1 + 1, x1 + 1):
            dx = x - cx
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            q = u * u + v * v
            fac = (1.0 - q) / edge_span
            if fac <= 0.0:
                continue
            put(x, y, r, g, b, int(alpha * min(1.0, fac)))


def disc(cx, cy, rad, color, alpha=255, feather=2.0):
    ellipse(cx, cy, rad, rad, color, alpha, feather)


def dot_chain(points, rad, color, alpha=255):
    """Draw small discs along a polyline (mouth curves, eyelids, toes)."""
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / max(1.0, rad * 0.8)))
        for s in range(steps + 1):
            t = s / steps
            disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, rad, color, alpha, 1.0)


def bezier(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        pts.append((
            mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
            mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1],
        ))
    return pts


def triangle(p0, p1, p2, color, alpha=255):
    """Scanline-filled triangle (the heart's point)."""
    ys = sorted([p0, p1, p2], key=lambda p: p[1])
    (ax, ay), (bx, by), (cx, cy) = ys
    r, g, b = color
    for y in range(max(0, int(ay)), min(H - 1, int(cy)) + 1):
        if y < by:
            t1 = (y - ay) / max(1.0, by - ay)
            xa = ax + (bx - ax) * t1
        else:
            t1 = (y - by) / max(1.0, cy - by)
            xa = bx + (cx - bx) * t1
        t2 = (y - ay) / max(1.0, cy - ay)
        xb = ax + (cx - ax) * t2
        x0 = max(0, int(math.ceil(min(xa, xb))))
        x1 = min(W - 1, int(math.floor(max(xa, xb))))
        for x in range(x0, x1 + 1):
            put(x, y, r, g, b, alpha)


def gradient(top, bottom):
    """Warm vertical background gradient, one fast row-slice per line."""
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        buf[y * W * 3:(y + 1) * W * 3] = bytes(c) * W


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def paw_print(cx, cy, scale, color, alpha):
    """One tiny paw print: pad + three toes."""
    disc(cx, cy, 24 * scale, color, alpha, 2.0)
    for dx, dy in ((-26, -26), (0, -34), (26, -26)):
        disc(cx + dx * scale, cy + dy * scale, 11 * scale, color, alpha, 2.0)


def heart(cx, cy, size, color, alpha=255):
    disc(cx - size * 0.45, cy - size * 0.25, size * 0.48, color, alpha, 2.0)
    disc(cx + size * 0.45, cy - size * 0.25, size * 0.48, color, alpha, 2.0)
    triangle((cx - size * 0.92, cy), (cx + size * 0.92, cy),
             (cx, cy + size * 1.05), color, alpha)


def eye(cx, cy, mirror):
    """One huge glossy puppy eye: white rim, dark iris, two highlights,
    fur eyelid fold on top and three tiny lashes at the outer corner."""
    disc(cx, cy, 66, WHITE, 255, 3.0)
    ellipse(cx, cy + 2, 54, 62, DARK, 255, 3.0)
    ellipse(cx, cy + 2, 30, 36, (84, 58, 40), 255, 3.0)
    disc(cx - 20, cy - 24, 19, WHITE, 255, 2.0)
    disc(cx + 24, cy + 26, 9, WHITE, 230, 2.0)
    # Eyelid fold: fur-coloured dots arcing over the top of the eye.
    pts = []
    for k in range(13):
        t = k / 12.0
        ang = math.pi * (0.15 + 0.70 * t)
        pts.append((cx + 62 * math.cos(ang), cy - 8 - 66 * math.sin(ang) * 0.92))
    dot_chain(pts, 7, GOLD, 255)
    # Lashes at the outer upper corner.
    ox = cx + (52 if mirror else -52)
    for dx, dy in ((0, -14), (12 if mirror else -12, -8), (20 if mirror else -20, 2)):
        dot_chain([(ox, cy - 52), (ox + dx, cy - 52 + dy)], 3.5, INK, 220)


def draw_scene():
    # --- backdrop: warm cream-to-peach gradient, bokeh, vignette corners.
    gradient((255, 236, 205), (250, 203, 168))
    for _ in range(16):
        bx = rng.uniform(40, W - 40)
        by = rng.uniform(40, H - 40)
        br = rng.uniform(22, 88)
        disc(bx, by, br, WHITE, rng.randint(22, 48), 14.0)
    for cx, cy in ((-70, -70), (W + 70, -70), (-70, H + 70), (W + 70, H + 70)):
        ellipse(cx, cy, 430, 430, SHADOW, 20, 70.0)
    paw_print(105, 150, 0.9, CARAMEL, 42)
    paw_print(935, 850, 1.0, CARAMEL, 42)
    paw_print(120, 890, 0.8, CARAMEL, 36)
    heart(885, 135, 52, HEART, 255)
    heart(885, 135, 40, (248, 130, 138), 255)

    # --- soft ground shadow, then the puppy.
    ellipse(512, 968, 310, 36, SHADOW, 26, 16.0)

    # Floppy caramel ears (behind the head), with lighter inner ears.
    ellipse(268, 470, 92, 195, CARAMEL, 255, 3.0, rot=-0.42)
    ellipse(756, 470, 92, 195, CARAMEL, 255, 3.0, rot=0.42)
    ellipse(280, 482, 54, 138, (226, 178, 128), 255, 3.0, rot=-0.42)
    ellipse(744, 482, 54, 138, (226, 178, 128), 255, 3.0, rot=0.42)

    # Head + forehead light + tuft.
    ellipse(512, 470, 295, 275, GOLD, 255, 3.0)
    ellipse(512, 385, 190, 110, CREAM, 70, 22.0)
    ellipse(470, 208, 22, 40, GOLD_DEEP, 255, 3.0, rot=-0.30)
    ellipse(512, 196, 22, 44, GOLD_DEEP, 255, 3.0)
    ellipse(554, 208, 22, 40, GOLD_DEEP, 255, 3.0, rot=0.30)

    # Chest, then muzzle and chin.
    ellipse(512, 872, 265, 185, CREAM, 255, 4.0)
    ellipse(512, 575, 195, 125, CREAM, 255, 3.0)
    ellipse(512, 645, 130, 70, CREAM, 255, 3.0)

    # Tongue peeking out (drawn before the nose/mouth lines overlay it).
    ellipse(512, 668, 52, 62, TONGUE, 255, 3.0)
    dot_chain([(512, 645), (512, 705)], 3.0, PINK_DEEP, 180)

    # Nose with shine.
    ellipse(512, 520, 64, 44, NOSE, 255, 2.0)
    ellipse(490, 505, 18, 10, WHITE, 200, 2.0)
    ellipse(535, 535, 7, 5, WHITE, 160, 1.5)

    # Mouth: philtrum line + two smile curves.
    dot_chain([(512, 562), (512, 588)], 4.5, INK, 220)
    dot_chain(bezier((512, 588), (480, 612), (452, 600)), 4.5, INK, 220)
    dot_chain(bezier((512, 588), (544, 612), (572, 600)), 4.5, INK, 220)

    # Eyes, brows, blush.
    eye(398, 425, mirror=False)
    eye(626, 425, mirror=True)
    dot_chain(bezier((358, 332), (398, 318), (438, 330)), 6.0, CREAM_DEEP, 220)
    dot_chain(bezier((586, 330), (626, 318), (666, 332)), 6.0, CREAM_DEEP, 220)
    ellipse(350, 545, 58, 32, PINK, 80, 12.0)
    ellipse(674, 545, 58, 32, PINK, 80, 12.0)

    # Fur speckles along the head and ear edges (deterministic seed).
    for _ in range(420):
        ang = rng.uniform(0, 2 * math.pi)
        inset = rng.uniform(0, 14)
        px = 512 + (295 - inset) * math.cos(ang)
        py = 470 + (275 - inset) * math.sin(ang)
        disc(px, py, rng.uniform(1.0, 2.2),
             GOLD_DEEP if rng.random() < 0.6 else CREAM,
             rng.randint(90, 160), 1.0)

    # Front paws with toe lines: a thin gold rim so each paw reads
    # against the cream chest.
    for cx in (395, 629):
        ellipse(cx, 905, 122, 79, GOLD, 255, 3.0)
        ellipse(cx, 905, 115, 72, CREAM, 255, 3.0)
    for cx in (395, 629):
        for dx in (-32, 32):
            dot_chain([(cx + dx, 878), (cx + dx, 928)], 3.5, INK, 200)


def main():
    draw_scene()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
