#!/usr/bin/env python3
"""Tiny sleepy owl barista pouring a hilariously crooked latte heart.

Pure-stdlib procedural illustration: renders at 2x, box-downsamples for
antialiasing, and writes a hand-encoded 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
px = bytearray(W * H * 3)


def C(r, g, b):
    return (r, g, b)


# ---- palette: warm storybook cafe ----
WALL_HI   = C(250, 232, 200)
WALL_LO   = C(238, 205, 160)
WAINSCOT  = C(196, 138, 96)
TABLE_HI  = C(172, 112, 70)
TABLE_LO  = C(138, 84, 48)
WOOD_DK   = C(104, 60, 34)
OUTLINE   = C(84, 48, 30)
OWL_BODY  = C(166, 110, 72)
OWL_DARK  = C(128, 80, 50)
OWL_DEEP  = C(104, 62, 38)
FACE      = C(246, 226, 190)
BELLY     = C(248, 232, 200)
APRON     = C(196, 92, 62)
APRON_DK  = C(162, 70, 46)
APRON_LT  = C(222, 128, 92)
CREAM     = C(255, 248, 232)
MUG       = C(64, 122, 128)
MUG_DK    = C(44, 92, 100)
MUG_LT    = C(96, 156, 160)
COFFEE    = C(92, 52, 30)
COFFEE_LT = C(128, 78, 44)
FOAM      = C(252, 240, 214)
FOAM_SH   = C(232, 205, 162)
METAL     = C(196, 202, 208)
METAL_DK  = C(140, 150, 160)
METAL_LT  = C(232, 238, 242)
BLUSH     = C(240, 150, 130)
BEAK      = C(238, 150, 60)
EYE_W     = C(255, 252, 244)
IRIS      = C(96, 54, 28)
PUPIL     = C(34, 20, 14)
LEAF      = C(96, 140, 84)
SKY       = C(255, 224, 168)
SKY2      = C(255, 196, 130)


def blend(dst, src, a):
    return (int(dst[0] + (src[0] - dst[0]) * a),
            int(dst[1] + (src[1] - dst[1]) * a),
            int(dst[2] + (src[2] - dst[2]) * a))


def put(x, y, col, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = col
        else:
            px[i]     = int(px[i]     + (col[0] - px[i]) * a)
            px[i + 1] = int(px[i + 1] + (col[1] - px[i + 1]) * a)
            px[i + 2] = int(px[i + 2] + (col[2] - px[i + 2]) * a)


def hspan(y, x0, x1, col, a=1.0):
    y = int(round(y))
    if y < 0 or y >= H:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(W - 1, int(round(x1)))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if a >= 1.0:
        px[i:i + n * 3] = bytes(col) * n
    else:
        for k in range(n):
            j = i + k * 3
            px[j]     = int(px[j]     + (col[0] - px[j]) * a)
            px[j + 1] = int(px[j + 1] + (col[1] - px[j + 1]) * a)
            px[j + 2] = int(px[j + 2] + (col[2] - px[j + 2]) * a)


def rect(x, y, w, h, col, a=1.0):
    for yy in range(int(y * S), int((y + h) * S)):
        hspan(yy, x * S, (x + w) * S - 1, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hspan(y, cx - dx, cx + dx, col, a)


def polygon(pts, col, a=1.0):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hspan(y, xs[i], xs[i + 1], col, a)


def disc(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def line(x1, y1, x2, y2, w, col, a=1.0):
    d = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(d / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, a)


def polyline(pts, w, col, a=1.0):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col, a)


def bez(p0, p1, p2, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def taper_curve(p0, p1, p2, w0, w1, col, a=1.0):
    pts = bez(p0, p1, p2, 190)
    for i, (x, y) in enumerate(pts):
        t = i / (len(pts) - 1)
        disc(x, y, (w0 + (w1 - w0) * t) / 2, col, a)


def arc_pts(cx, cy, rx, ry, a0, a1, n=40):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def hashnoise(x, y):
    v = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    v = (v ^ (v >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((v ^ (v >> 16)) % 1000) / 1000.0


# ================= background cafe =================
for y in range(1024):
    t = y / 1024
    col = blend(WALL_HI, WALL_LO, t)
    for yy in range(y * S, (y + 1) * S):
        hspan(yy, 0, W - 1, col)

# arched morning window, upper right
wx, wy, ww, wh = 668, 66, 272, 380
arch = [(wx, wy + wh), (wx, wy + ww / 2)]
arch += arc_pts(wx + ww / 2, wy + ww / 2, ww / 2, ww / 2, math.pi, 2 * math.pi, 36)
arch += [(wx + ww, wy + wh)]
polygon([(x - 10, y - 6) for x, y in arch], WOOD_DK)
polygon(arch, SKY)
# sunrise gradient bands + sun + rooftops inside window
for i in range(26):
    yy = wy + 30 + i * 13
    dy = yy - (wy + ww / 2)
    half = ww / 2 - 8 if dy > 0 else math.sqrt(max(0.0, (ww / 2 - 8) ** 2 - dy * dy))
    rect(wx + ww / 2 - half, yy, 2 * half, 7, blend(SKY, SKY2, i / 26), 0.55)
disc(wx + 186, wy + 168, 46, C(255, 240, 196))
disc(wx + 186, wy + 168, 60, C(255, 226, 160), 0.35)
polygon([(wx + 6, wy + wh), (wx + 6, wy + 300), (wx + 90, wy + 258),
         (wx + 150, wy + 300), (wx + 150, wy + wh)], C(214, 150, 110), 0.8)
polygon([(wx + 140, wy + wh), (wx + 140, wy + 318), (wx + 214, wy + 282),
         (wx + ww - 6, wy + 322), (wx + ww - 6, wy + wh)], C(196, 128, 96), 0.85)
line(wx + ww / 2, wy + 4, wx + ww / 2, wy + wh, 9, WOOD_DK)
line(wx + 4, wy + 212, wx + ww - 4, wy + 212, 9, WOOD_DK)
rect(wx - 16, wy + wh, ww + 32, 16, WOOD_DK)
# little plant on the sill
polygon([(wx + 26, wy + wh), (wx + 34, wy + wh - 34), (wx + 74, wy + wh - 34),
         (wx + 82, wy + wh)], APRON)
for ang, ln in ((-0.9, 44), (-0.4, 56), (0.1, 62), (0.55, 50), (1.0, 40)):
    ex = wx + 54 + math.sin(ang) * ln
    ey = wy + wh - 34 - math.cos(ang) * ln
    line(wx + 54, wy + wh - 34, ex, ey, 6, LEAF)
    ellipse(ex, ey, 13, 8, LEAF)

# shelf with cups, upper left
rect(56, 196, 300, 14, WOOD_DK)
rect(56, 196, 300, 5, TABLE_HI)
for i, (cx, col) in enumerate(((112, MUG), (196, APRON), (280, C(226, 178, 92)))):
    polygon([(cx - 30, 196), (cx - 25, 148), (cx + 25, 148), (cx + 30, 196)], col)
    ellipse(cx, 148, 25, 7, blend(col, CREAM, 0.45))
    polyline(arc_pts(cx + 34, 172, 13, 16, -1.2, 1.2, 14), 7, col)
    line(cx - 18, 162, cx - 14, 188, 5, CREAM, 0.35)
# hanging lamp
line(520, 0, 520, 92, 5, OUTLINE)
polygon([(462, 150), (494, 92), (546, 92), (578, 150)], C(70, 96, 92))
ellipse(520, 150, 58, 12, C(52, 74, 70))
disc(520, 162, 17, C(255, 226, 150))
disc(520, 170, 90, C(255, 214, 140), 0.13)
# menu board, far left
rect(48, 300, 128, 168, C(66, 74, 66))
rect(48, 300, 128, 168, WOOD_DK, 0.0)
for i, wln in enumerate((86, 64, 92, 52, 74)):
    line(66, 336 + i * 27, 66 + wln, 336 + i * 27, 6, CREAM, 0.75)
line(66, 316, 128, 316, 8, C(255, 214, 150), 0.9)
polygon([(42, 294), (182, 294), (182, 474), (42, 474),
         (42, 294), (54, 294), (54, 462), (170, 462), (170, 306), (42, 306)], WOOD_DK)

# wainscot + table
rect(0, 640, 1024, 122, WAINSCOT)
for x in range(40, 1024, 128):
    rect(x, 656, 96, 90, blend(WAINSCOT, WALL_LO, 0.25))
    rect(x, 656, 96, 6, blend(WAINSCOT, WOOD_DK, 0.4))
rect(0, 632, 1024, 12, WOOD_DK)
for y in range(762, 1024):
    t = (y - 762) / 262
    col = blend(TABLE_HI, TABLE_LO, t)
    for yy in range(y * S, (y + 1) * S):
        hspan(yy, 0, W - 1, col)
rect(0, 762, 1024, 8, blend(TABLE_HI, CREAM, 0.35))
# wood grain: long wavy strokes
for i in range(46):
    gy = 786 + i * 5.4 + hashnoise(i, 7) * 4
    amp = 2.5 + hashnoise(i, 11) * 3
    pts = [(x, gy + math.sin(x / 130 + i) * amp) for x in range(-10, 1040, 46)]
    polyline(pts, 2.2, WOOD_DK, 0.28)
for i in range(7):  # knots
    kx, ky = 90 + hashnoise(i, 21) * 850, 800 + hashnoise(i, 23) * 190
    for r in (16, 11, 6):
        polyline(arc_pts(kx, ky, r * 1.7, r, 0, 2 * math.pi, 30), 2.0, WOOD_DK, 0.3)
# saucer + spoon + beans scattered left of the mug
ellipse(196, 928, 128, 30, C(238, 226, 204))
ellipse(196, 922, 104, 23, C(252, 244, 226))
ellipse(196, 922, 62, 14, C(232, 216, 190))
line(300, 902, 392, 946, 9, METAL_DK)
ellipse(404, 952, 26, 15, METAL)
ellipse(404, 950, 19, 10, METAL_LT)
for i in range(16):
    bx = 420 + hashnoise(i, 31) * 130
    by = 918 + hashnoise(i, 37) * 76
    ellipse(bx, by, 11, 8, C(104, 62, 36))
    line(bx - 7, by, bx + 7, by, 2.4, C(66, 38, 22))

# ================= the giant mug (foreground right) =================
MX, MY = 714, 716          # rim centre
MRX, MRY = 226, 74
# handle behind body
polyline(arc_pts(MX + MRX - 6, MY + 118, 96, 108, -1.35, 1.35, 40), 44, MUG_DK)
polyline(arc_pts(MX + MRX - 6, MY + 118, 96, 108, -1.35, 1.35, 40), 32, MUG)
polyline(arc_pts(MX + MRX - 16, MY + 108, 92, 100, -1.1, 0.4, 24), 9, MUG_LT, 0.8)
# body: curved trapezoid
body = []
for i in range(21):
    t = i / 20
    body.append((MX - MRX + 34 * math.sin(t * math.pi * 0.62), MY + t * 238))
for i in range(20, -1, -1):
    t = i / 20
    body.append((MX + MRX - 34 * math.sin(t * math.pi * 0.62), MY + t * 238))
polygon([(x + (7 if x > MX else -7), y + 4) for x, y in body], OUTLINE)
polygon(body, MUG)
# glaze shading + speckles + stripe
polygon([(MX - MRX + 26, MY + 16), (MX - MRX + 92, MY + 10),
         (MX - MRX + 108, MY + 226), (MX - MRX + 52, MY + 232)], MUG_LT, 0.55)
polygon([(MX + MRX - 70, MY + 12), (MX + MRX - 18, MY + 20),
         (MX + MRX - 44, MY + 230), (MX + MRX - 92, MY + 226)], MUG_DK, 0.6)
for i in range(240):
    sx = MX - MRX + 30 + hashnoise(i, 41) * (2 * MRX - 60)
    sy = MY + 26 + hashnoise(i, 43) * 200
    disc(sx, sy, 2.4, CREAM, 0.35)
rect(MX - MRX + 40, MY + 196, 2 * MRX - 80, 10, C(255, 214, 150), 0.85)
ellipse(MX, MY + 246, 168, 20, WOOD_DK, 0.35)     # contact shadow
# rim + coffee surface
ellipse(MX, MY, MRX, MRY, MUG_DK)
ellipse(MX, MY - 4, MRX - 14, MRY - 10, MUG_LT)
ellipse(MX, MY - 2, MRX - 30, MRY - 18, COFFEE)
ellipse(MX - 40, MY - 12, MRX - 110, MRY - 34, COFFEE_LT, 0.55)
for i in range(90):                                # crema bubbles
    ang = hashnoise(i, 47) * 2 * math.pi
    rr = 0.72 + hashnoise(i, 53) * 0.26
    bx = MX + math.cos(ang) * (MRX - 38) * rr
    by = MY - 2 + math.sin(ang) * (MRY - 22) * rr
    disc(bx, by, 2 + hashnoise(i, 59) * 3.4, FOAM_SH, 0.8)

# ---- the hilariously crooked heart: one fat lobe, one shrivelled ----
def crooked_heart(cx, cy, scale, rot_deg):
    pts = []
    for i in range(90):
        t = i / 90 * 2 * math.pi
        hx = 16 * math.sin(t) ** 3
        hy = (13 * math.cos(t) - 5 * math.cos(2 * t)
              - 2 * math.cos(3 * t) - math.cos(4 * t))
        # squash the right half hard: that lobe never stood a chance
        if hx > 0:
            hx *= 0.34
            hy = hy * 0.72 - 3.2
        else:
            hx *= 1.22
            hy *= 1.12
        hx += hy * 0.16                            # drunken lean / skew
        a = math.radians(rot_deg)
        rx = hx * math.cos(a) - hy * math.sin(a)
        ry = hx * math.sin(a) + hy * math.cos(a)
        # wider than tall: a big readable heart that still fits the
        # elliptical coffee surface (fat left lobe, shrivelled right)
        pts.append((cx + rx * scale * 1.18, cy - ry * scale * 0.50))
    return pts

heart = crooked_heart(MX + 34, MY - 12, 7.2, 14)
polygon(crooked_heart(MX + 34, MY - 9, 7.85, 14), FOAM_SH)
polygon(heart, FOAM)
polygon(crooked_heart(MX + 30, MY - 16, 5.25, 14), CREAM, 0.95)
polyline(crooked_heart(MX + 30, MY - 16, 5.25, 14)
         + [crooked_heart(MX + 30, MY - 16, 5.25, 14)[0]], 5, FOAM_SH, 0.95)
disc(MX + 16, MY - 40, 14, COFFEE)          # carved notch between the lobes
disc(MX + 16, MY - 40, 9, COFFEE_LT, 0.6)
# the escapee droplets that fled to the rim
disc(MX + 122, MY - 28, 9, FOAM)
disc(MX + 148, MY - 34, 7, FOAM)
disc(MX + 170, MY - 36, 8.5, FOAM)
disc(MX + 120, MY + 26, 6, FOAM)
disc(MX - 168, MY + 18, 7, FOAM)
for i in range(46):                                # foam flecks
    fx = MX - 190 + hashnoise(i, 61) * 380
    fy = MY - 34 + hashnoise(i, 67) * 68
    if ((fx - MX) / 200) ** 2 + ((fy - MY) / 52) ** 2 < 1:
        disc(fx, fy, 1.8 + hashnoise(i, 71) * 2.2, FOAM, 0.75)

# steam: two soft, translucent curls rising from the coffee on the
# right side of the mug, well clear of the pitcher and milk stream
for sx, ph, rise in ((828, 0.0, 118), (884, 2.1, 96)):
    pts = [(sx + math.sin(ph + i / 7.5) * 15, 656 - i * rise / 22)
           for i in range(23)]
    for i in range(len(pts) - 1):
        fade = 1 - i / (len(pts) - 1)
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
             5 + 11 * fade, C(255, 250, 240), 0.10 + 0.20 * fade)

# ================= the tiny sleepy owl (left, big focus) =================
OX, OY = 348, 500
# feet on the table
for fx in (252, 428):
    for toe in (-26, 0, 26):
        line(fx, 748, fx + toe, 788, 15, BEAK)
        line(fx, 748, fx + toe, 788, 7, C(214, 118, 42))
# tail feathers peeking left: short, blunt, tucked to the silhouette
for i, ang in enumerate((2.62, 2.9, 3.18)):
    ex = OX + math.cos(ang) * 214
    ey = OY + 186 + math.sin(ang) * 104
    polygon([(OX - 148, OY + 146), (ex, ey - 12), (ex + 14, ey + 14),
             (OX - 106, OY + 212)], OWL_DARK)
# body with outline
ellipse(OX, OY + 6, 218, 262, OUTLINE)
ellipse(OX, OY, 210, 254, OWL_BODY)
ellipse(OX - 66, OY - 96, 128, 150, blend(OWL_BODY, CREAM, 0.20), 0.7)
ellipse(OX + 120, OY + 90, 104, 168, OWL_DARK, 0.45)
# ruffled ear tufts, leaning drunkenly: short layered feathers with
# blunt tips, so they read as a sleepy owl's tufts, not spikes
def tuft(bx, by, lean, flip):
    pts = [(bx, by)]
    for i, (dx, dy) in enumerate(((-4, -30), (14, -20), (10, -46), (30, -28),
                                  (32, -54), (50, -26), (58, -38), (56, -6))):
        pts.append((bx + flip * dx + lean * (-dy) / 60, by + dy))
    pts.append((bx + flip * 52, by + 16))
    polygon([(x, y + 5) for x, y in pts], OUTLINE)
    polygon(pts, OWL_DARK)
    # layered feather scallops inside the tuft instead of long strokes
    for row in range(3):
        for i in range(3):
            fx = bx + flip * (10 + i * 17) + lean * row / 3
            fy = by - 8 - row * 15
            polyline(arc_pts(fx, fy, 11, 7, 0.3, math.pi - 0.3, 10),
                     3.6, OWL_DEEP, 0.75)
            polyline(arc_pts(fx, fy - 3, 9, 5.5, 0.3, math.pi - 0.3, 10),
                     2.6, blend(OWL_DARK, CREAM, 0.30), 0.7)

tuft(OX - 168, OY - 196, -20, 1)
tuft(OX + 104, OY - 210, 26, 1)
# ruffled edge: short scallop feathers hugging the silhouette,
# barely breaking it, layered like real plumage
for i in range(30):
    ang = math.radians(140 + i * 9.5 + hashnoise(i, 73) * 6)
    bx = OX + math.cos(ang) * 196
    by = OY + math.sin(ang) * 238
    if by > OY + 150:
        continue
    if math.cos(ang) > 0.55 and math.sin(ang) > -0.25:
        continue                                    # pouring-wing side
    # a small blunt feather: wide base inside, tip just outside
    tx, ty = -math.sin(ang), math.cos(ang)          # tangent
    ex = bx + math.cos(ang) * 7
    ey = by + math.sin(ang) * 7 - 2
    polygon([(bx - tx * 16, by - ty * 16), (ex, ey),
             (bx + tx * 16, by + ty * 16)], blend(OWL_DARK, OWL_BODY, 0.45))
    polyline(arc_pts(bx, by, 12, 8, 0.3, math.pi - 0.3, 10),
             3.0, OWL_DEEP, 0.55)
# face disc: two pale lobes
ellipse(OX - 76, OY - 92, 104, 116, FACE)
ellipse(OX + 76, OY - 92, 104, 116, FACE)
ellipse(OX, OY - 30, 96, 92, FACE)
ellipse(OX - 76, OY - 92, 104, 116, OUTLINE, 0.0)
polyline(arc_pts(OX - 76, OY - 92, 104, 116, 2.5, 4.4, 24), 5, OWL_DARK, 0.55)
polyline(arc_pts(OX + 76, OY - 92, 104, 116, -1.3, 0.65, 24), 5, OWL_DARK, 0.55)
# belly
ellipse(OX - 6, OY + 150, 132, 128, BELLY)
for i in range(120):                               # belly scallop feathers
    ang = hashnoise(i, 83) * 2 * math.pi
    rr = math.sqrt(hashnoise(i, 89)) * 0.92
    fx = OX - 6 + math.cos(ang) * 124 * rr
    fy = OY + 150 + math.sin(ang) * 120 * rr
    polyline(arc_pts(fx, fy, 13, 9, 0.25, math.pi - 0.25, 10), 3.2,
             blend(BELLY, OWL_DARK, 0.45), 0.8)
# body feathers: short layered scallops kept well inside the
# silhouette, so the plumage reads soft rather than spiky
for i in range(340):
    ang = hashnoise(i, 97) * 2 * math.pi
    rr = 0.50 + hashnoise(i, 101) * 0.38
    fx = OX + math.cos(ang) * 202 * rr
    fy = OY + math.sin(ang) * 246 * rr
    if ((fx - OX) / 150) ** 2 + ((fy - (OY - 70)) / 150) ** 2 < 1.15:
        continue                                    # keep the face clean
    if fy > OY + 40 and abs(fx - OX) < 140:
        continue                                    # apron zone
    rw = 10 + hashnoise(i, 103) * 6
    polyline(arc_pts(fx, fy, rw, rw * 0.62, 0.25, math.pi - 0.25, 10),
             3.0, OWL_DEEP if i % 3 else blend(OWL_BODY, CREAM, 0.35), 0.55)

# ---- apron: terracotta, straps, pocket, stitching ----
apron = [(OX - 118, OY + 66), (OX + 112, OY + 66), (OX + 140, OY + 252),
         (OX + 96, OY + 276), (OX - 100, OY + 276), (OX - 142, OY + 250)]
polygon([(x, y + 6) for x, y in apron], OUTLINE)
polygon(apron, APRON)
polygon([(OX - 118, OY + 66), (OX - 52, OY + 66), (OX - 66, OY + 272),
         (OX - 100, OY + 276), (OX - 142, OY + 250)], APRON_LT, 0.55)
polygon([(OX + 66, OY + 66), (OX + 112, OY + 66), (OX + 140, OY + 252),
         (OX + 96, OY + 276), (OX + 58, OY + 274)], APRON_DK, 0.55)
# bib + neck straps + waist ties
polygon([(OX - 66, OY + 70), (OX + 62, OY + 70), (OX + 52, OY - 6),
         (OX - 56, OY - 6)], APRON)
line(OX - 52, OY - 4, OX - 88, OY - 58, 9, APRON_DK)
line(OX + 48, OY - 4, OX + 84, OY - 58, 9, APRON_DK)
line(OX - 128, OY + 118, OX - 196, OY + 150, 12, APRON_DK)
line(OX - 196, OY + 150, OX - 178, OY + 196, 12, APRON_DK)
disc(OX - 184, OY + 142, 13, APRON)
# pocket with a tiny spoon + stitch dashes
polygon([(OX - 58, OY + 168), (OX + 54, OY + 168), (OX + 46, OY + 244),
         (OX - 50, OY + 244)], APRON_DK)
polygon([(OX - 58, OY + 168), (OX + 54, OY + 168), (OX + 50, OY + 190),
         (OX - 54, OY + 190)], APRON_LT)
line(OX + 26, OY + 176, OX + 44, OY + 128, 8, METAL_DK)
ellipse(OX + 48, OY + 118, 13, 18, METAL)
for i in range(9):
    x = OX - 50 + i * 12.5
    line(x, OY + 198, x + 7, OY + 198, 3.4, CREAM, 0.9)
    line(x, OY + 236, x + 7, OY + 236, 3.4, CREAM, 0.9)
for i in range(11):                                 # hem stitching
    x = OX - 118 + i * 23
    line(x, OY + 258, x + 12, OY + 258, 3.6, CREAM, 0.85)
disc(OX - 40, OY + 92, 9, C(255, 214, 150))         # buttons
disc(OX + 36, OY + 92, 9, C(255, 214, 150))
# coffee splat on the apron: first-day evidence
disc(OX - 84, OY + 140, 13, COFFEE, 0.75)
disc(OX - 66, OY + 156, 7, COFFEE, 0.75)
disc(OX - 96, OY + 160, 5, COFFEE, 0.75)

# ---- left wing resting, droopy ----
wing_l = bez((OX - 178, OY + 30), (OX - 238, OY + 130), (OX - 176, OY + 238), 26)
wing_l += bez((OX - 176, OY + 238), (OX - 128, OY + 190), (OX - 128, OY + 60), 18)
polygon([(x - 4, y + 5) for x, y in wing_l], OUTLINE)
polygon(wing_l, OWL_DARK)
for i in range(7):
    yy = OY + 66 + i * 26
    polyline(bez((OX - 196, yy), (OX - 168, yy + 22), (OX - 140, yy + 6), 12),
             4, OWL_DEEP, 0.8)

# ---- face: one eye half-shut, one droopy, both watching the heart ----
def eye(cx, cy, lid_frac, look_x, look_y):
    ellipse(cx, cy, 57, 62, OUTLINE)
    ellipse(cx, cy, 52, 57, EYE_W)
    ellipse(cx + look_x, cy + look_y, 31, 34, IRIS)
    ellipse(cx + look_x, cy + look_y + 2, 17, 19, PUPIL)
    disc(cx + look_x - 9, cy + look_y - 11, 7.5, CREAM)
    disc(cx + look_x + 10, cy + look_y + 12, 3.6, CREAM, 0.85)
    # heavy lid sweeping down from the top
    chord = cy - 57 + lid_frac * 114
    lid = arc_pts(cx, cy, 54, 59, math.pi, 2 * math.pi, 30)
    lid = [(x, min(y, chord + 13 * math.cos((x - cx) / 54 * math.pi / 2)))
           for x, y in lid]
    lid += [(cx + 54, chord), (cx - 54, chord)]
    polygon(lid, OWL_BODY)
    polyline(bez((cx - 54, chord - 2), (cx, chord + 17), (cx + 54, chord - 2), 26),
             8, OUTLINE)
    for i in range(6):                              # sleepy lashes
        lx = cx - 40 + i * 16
        ly = chord + 13 * math.cos((lx - cx) / 54 * math.pi / 2)
        line(lx, ly + 3, lx - 3, ly + 11, 4.4, OUTLINE)
    for i in range(16):                             # lid feather ticks
        lx = cx - 44 + hashnoise(i, int(cx)) * 88
        ly = cy - 50 + hashnoise(i, int(cy)) * max(8, lid_frac * 90)
        line(lx, ly, lx + 7, ly + 9, 3, OWL_DEEP, 0.6)

eye(OX - 78, OY - 96, 0.72, 13, 15)                 # half-shut (the gag eye)
eye(OX + 78, OY - 96, 0.38, 15, 13)                 # droopy but trying
# earnest raised brow tufts
polyline(bez((OX - 132, OY - 168), (OX - 84, OY - 196), (OX - 34, OY - 172), 20),
         11, OWL_DEEP)
polyline(bez((OX + 30, OY - 176), (OX + 82, OY - 202), (OX + 130, OY - 174), 20),
         11, OWL_DEEP)
# beak: small, slightly open with effort
polygon([(OX - 24, OY - 34), (OX + 24, OY - 34), (OX + 3, OY + 6)], OUTLINE)
polygon([(OX - 19, OY - 35), (OX + 19, OY - 35), (OX + 2, OY + 1)], BEAK)
line(OX - 19, OY - 35, OX + 19, OY - 35, 4, C(196, 104, 36))
disc(OX + 2, OY - 8, 4.5, C(160, 78, 30))
# blush + freckles
ellipse(OX - 138, OY - 28, 34, 20, BLUSH, 0.55)
ellipse(OX + 138, OY - 28, 34, 20, BLUSH, 0.55)
for i in range(14):
    fx = OX - 120 + hashnoise(i, 109) * 240
    fy = OY - 44 + hashnoise(i, 113) * 34
    if abs(fx - OX) > 34:
        disc(fx, fy, 2.6, OWL_DARK, 0.7)

# ---- right wing + tilted milk pitcher over the mug ----
wing_r = bez((OX + 150, OY + 52), (OX + 268, OY + 6), (OX + 322, OY - 44), 24)
wing_r += bez((OX + 322, OY - 44), (OX + 262, OY + 66), (OX + 168, OY + 128), 18)
polygon([(x + 4, y + 5) for x, y in wing_r], OUTLINE)
polygon(wing_r, OWL_DARK)
for i in range(6):
    t = i / 5
    sx = OX + 196 + t * 104
    sy = OY + 96 - t * 104
    polyline(bez((sx, sy), (sx + 26, sy - 16), (sx + 52, sy - 8), 10),
             4, OWL_DEEP, 0.8)
# pitcher, tipped toward the mug; spout at lower right
PX, PY = 672, 418
pitch = [(PX - 74, PY - 66), (PX + 58, PY - 96), (PX + 96, PY - 58),
         (PX + 78, PY + 44), (PX + 30, PY + 84), (PX - 52, PY + 70),
         (PX - 84, PY + 6)]
polygon([(x + 5, y + 6) for x, y in pitch], OUTLINE)
polygon(pitch, METAL)
polygon([(PX - 74, PY - 66), (PX - 20, PY - 80), (PX - 6, PY + 76),
         (PX - 52, PY + 70), (PX - 84, PY + 6)], METAL_LT, 0.8)
polygon([(PX + 40, PY - 88), (PX + 96, PY - 58), (PX + 78, PY + 44),
         (PX + 30, PY + 84), (PX + 22, PY - 20)], METAL_DK, 0.65)
# milk surface visible in the tilted mouth + spout lip
ellipse(PX + 8, PY - 78, 66, 20, METAL_DK)
ellipse(PX + 14, PY - 76, 58, 16, CREAM)
polygon([(PX + 58, PY - 96), (PX + 118, PY - 66), (PX + 96, PY - 44),
         (PX + 62, PY - 62)], METAL)
line(PX + 62, PY - 88, PX + 112, PY - 64, 6, METAL_LT)
# handle + wing-tip feathers gripping it
polyline(arc_pts(PX - 88, PY - 6, 40, 52, 1.9, 4.4, 26), 17, METAL_DK)
polyline(arc_pts(PX - 88, PY - 6, 40, 52, 1.9, 4.4, 26), 9, METAL)
for i in range(4):
    fy = PY - 34 + i * 22
    polyline(bez((PX - 118, fy), (PX - 84, fy + 10), (PX - 58, fy - 2), 12),
             13, OWL_DARK)
    polyline(bez((PX - 118, fy), (PX - 84, fy + 10), (PX - 58, fy - 2), 12),
             5, OWL_BODY)
# a drip escaping down the pitcher side
taper_curve((PX + 84, PY + 30), (PX + 92, PY + 66), (PX + 84, PY + 96),
            11, 6, CREAM, 0.95)
disc(PX + 84, PY + 104, 7, CREAM)

# ---- the milk stream: one earnest white ribbon into the coffee ----
taper_curve((PX + 104, PY - 58), (PX + 150, PY + 90), (MX - 58, MY - 26),
            21, 12, FOAM_SH)
taper_curve((PX + 104, PY - 58), (PX + 148, PY + 88), (MX - 58, MY - 28),
            15, 8, CREAM)
taper_curve((PX + 100, PY - 60), (PX + 140, PY + 84), (MX - 62, MY - 30),
            6, 3.5, C(255, 255, 250))
ellipse(MX - 56, MY - 24, 30, 10, CREAM)            # splash where it lands
disc(MX - 92, MY - 38, 6, CREAM)
disc(MX - 22, MY - 44, 5, CREAM)
for i in range(9):                                  # stray droplets mid-air
    t = hashnoise(i, 127)
    dx = PX + 112 + t * 60 + (hashnoise(i, 131) - 0.5) * 44
    dy = PY - 30 + t * 240
    disc(dx, dy, 3.4 + hashnoise(i, 137) * 3.4, CREAM, 0.95)

# ================= grain + vignette (detail for the file) =================
for y in range(H):
    row = y * W * 3
    wy = y // S
    for x in range(W):
        n = hashnoise(x // 2, y // 2)
        d = int(round((n - 0.5) * 4.6))
        if d == 0:
            continue
        i = row + x * 3
        px[i]     = max(0, min(255, px[i] + d))
        px[i + 1] = max(0, min(255, px[i + 1] + d))
        px[i + 2] = max(0, min(255, px[i + 2] + int(d * 0.8)))

# warm vignette corners
for i in range(60):
    t = i / 60
    a = 0.028 * (1 - t)
    inset = i * 3
    rect(0, inset, 1024, 3, C(90, 50, 26), a)
    rect(0, 1024 - inset - 3, 1024, 3, C(90, 50, 26), a)
    rect(inset, 0, 3, 1024, C(90, 50, 26), a)
    rect(1024 - inset - 3, 0, 3, 1024, C(90, 50, 26), a)

# ================= downsample + PNG encode =================
out = bytearray(1024 * 1024 * 3)
for y in range(1024):
    r0 = (2 * y) * W * 3
    r1 = (2 * y + 1) * W * 3
    o = y * 1024 * 3
    for x in range(1024):
        i0 = r0 + 2 * x * 3
        i1 = r1 + 2 * x * 3
        j = o + x * 3
        out[j]     = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
        out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
        out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


raw = bytearray()
for y in range(1024):
    raw.append(0)
    raw += out[y * 1024 * 3:(y + 1) * 1024 * 3]
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))

os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", len(png), "bytes")
