#!/usr/bin/env python3
"""
PANDA PLAYTIME v5  -  a pseudo-3D mini-game arcade built on Python's turtle module.

  1. Munch Catch   - move the panda (arrows / A D) and catch falling snacks. Rocks hurt!
  2. Rock Hop      - SPACE / UP to jump over angry rolling rocks, grab snacks
  3. Munch Memory  - watch the snack sequence, repeat it (arrows, 1-4 or click)
  4. Panda Pop     - click hungry pandas (or Q W E / A S D), never the sleepy ones
  5. Honey Pairs   - flip cards (click, or arrows + SPACE) and match the snacks
  6. Panda Racer   - 3D oval track, 1-3 random laps, rival pandas, obstacles that get harder.
                     Tap LEFT/RIGHT alternately to run, SPACE to jump
  7. Playtime      - sandbox: pet, tickle & feed the panda, dress it up, dance, play ball

Every 5th level (5, 10, 15 ...) in Munch Catch and Rock Hop the world changes:
Bamboo Forest -> Sunset Meadow -> Snowy Peaks -> Starry Night -> ...

Pick your panda (Giant, Qinling or Red) with UP / DOWN in the menu - it is used in every game.

Menu: arrows + SPACE, number keys 1-7, or click.  ESC returns to the menu.

Speed notes: the window, timers and input come from turtle; for speed the scenery is
pre-rendered once into a single image and every frame is drawn straight onto turtle's
own Tk canvas (no per-frame turtle stamping).
"""
import math
import random
import time
import tkinter
import turtle

W, H = 900, 650
TOP, BOT = H // 2, -H // 2
HZ = -105            # horizon line
GY = -215            # panda ground contact line
SPEED = 540          # catch-mode panda speed (px/s)
VAL = {"bamboo": (10, 10), "apple": (7, 15), "cookie": (14, 20)}   # (belly, score)
FOODS = ["bamboo", "apple", "cookie", "honey", "peach", "berry"]
GAMES = [
    ("catch", "Munch Catch", "Catch falling\nsnacks. Rocks hurt!", "bamboo"),
    ("hop", "Rock Hop", "Jump over the\nangry rocks", "rock"),
    ("simon", "Munch Memory", "Repeat the snack\nsequence", "honey"),
    ("pop", "Panda Pop", "Feed hungry pandas,\nlet sleepy ones nap", "apple"),
    ("pairs", "Honey Pairs", "Flip cards and\nmatch the snacks", "peach"),
    ("race", "Panda Racer", "Race 3 rival pandas!\nTap LEFT / RIGHT", "flag"),
    ("play", "Playtime", "Pet, feed and\ndress up the panda", "cupcake"),
]
BEST = {g[0]: 0 for g in GAMES}
ROCK_PENALTY = 30    # Munch Catch: belly lost when a rock is eaten

screen = turtle.Screen()
screen.setup(W, H)
screen.title("Panda Playtime")
screen.bgcolor("#87ceeb")
screen.tracer(0)
cv = screen.getcanvas()      # turtle's own Tk canvas - we draw fast items straight onto it
TAG = "dyn"


# --------------------------------------------------------------------------- #
#  Colour helpers
# --------------------------------------------------------------------------- #
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, k):
    k = clamp(k, 0, 1)
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(int(ra[i] + (rb[i] - ra[i]) * k) for i in range(3))


_RAMPS = {}


def _ramp(col, steps, hi, dk):
    key = (col, steps, hi, dk)
    r = _RAMPS.get(key)
    if r is None:
        dark, light = mix(col, "#000000", dk), mix(col, "#ffffff", hi)
        r = []
        for i in range(steps):
            k = i / (steps - 1)
            r.append(mix(dark, col, k * 2) if k < 0.5 else mix(col, light, (k - 0.5) * 2))
        _RAMPS[key] = r
    return r


# --------------------------------------------------------------------------- #
#  Fast per-frame drawing (world coords: x right, y up; canvas wants (x, -y))
# --------------------------------------------------------------------------- #
UN = [(math.cos(math.tau * i / 28), math.sin(math.tau * i / 28)) for i in range(28)]


def ell(x, y, w, h, col, ang=0):
    """Filled ellipse (w along its axis, h across), rotated ang degrees."""
    w, h = max(w, 1), max(h, 1)
    if ang % 180 == 0:
        cv.create_oval(x - w / 2, -y - h / 2, x + w / 2, -y + h / 2, fill=col, outline="", tags=TAG)
        return
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    hw, hh = w / 2, h / 2
    pts = []
    for u, v in UN:
        px, py = hw * u, hh * v
        pts.append(x + px * ca - py * sa)
        pts.append(-(y + px * sa + py * ca))
    cv.create_polygon(pts, fill=col, outline="", tags=TAG)


def dot(x, y, d, col):
    d = max(d, 1) / 2
    cv.create_oval(x - d, -y - d, x + d, -y + d, fill=col, outline="", tags=TAG)


def ell3d(x, y, w, h, col, ang=0, steps=8, hi=0.55, dk=0.3):
    """Shaded ellipse: nested layers shifted up-left fake a lit sphere."""
    ramp = _ramp(col, steps, hi, dk)
    circ = abs(w - h) < 0.6
    for i in range(steps):
        k = i / (steps - 1)
        sc = 1 - 0.55 * k
        px, py = x - w * 0.17 * k, y + h * 0.17 * k
        if circ:
            dot(px, py, w * sc, ramp[i])
        else:
            ell(px, py, w * sc, h * sc, ramp[i], ang)


def line(pts, col, w=3):
    flat = []
    for p in pts:
        flat.append(p[0])
        flat.append(-p[1])
    cv.create_line(flat, fill=col, width=max(w, 1), capstyle="round", joinstyle="round", tags=TAG)


def poly(pts, col):
    flat = []
    for p in pts:
        flat.append(p[0])
        flat.append(-p[1])
    cv.create_polygon(flat, fill=col, outline="", tags=TAG)


def rect(x, y, w, h, col):
    cv.create_rectangle(x, -y - h, x + w, -y, fill=col, outline="", tags=TAG)


def rrect(cx, cy, w, h, r, col, sx=1.0):
    """Rounded rectangle centred on (cx, cy); sx squeezes it horizontally (card flips)."""
    r = max(1, min(r, h / 2, w / 2))
    pts = []
    for ccx, ccy, a0 in ((w / 2 - r, h / 2 - r, 0), (-(w / 2 - r), h / 2 - r, 90),
                         (-(w / 2 - r), -(h / 2 - r), 180), (w / 2 - r, -(h / 2 - r), 270)):
        for i in range(6):
            a = math.radians(a0 + 90 * i / 5)
            pts.append((cx + (ccx + r * math.cos(a)) * sx, cy + ccy + r * math.sin(a)))
    poly(pts, col)


def rrect3d(cx, cy, w, h, r, col, sx=1.0):
    rrect(cx + 3, cy - 6, w, h, r, mix(col, "#000000", 0.55), sx)
    rrect(cx, cy, w, h, r, mix(col, "#000000", 0.25), sx)
    rrect(cx, cy + 2, w - 6, h - 8, r - 2, col, sx)
    rrect(cx, cy + h * 0.2, w - 16, h * 0.4, r - 5, mix(col, "#ffffff", 0.14), sx)


def board(cx, cy, w, h, col="#8b5a33"):
    rrect3d(cx, cy, w, h, 22, col)
    for i in range(1, 4):
        yy = cy - h / 2 + h * i / 4
        line([(cx - w / 2 + 22, yy), (cx + w / 2 - 22, yy)], mix(col, "#000000", 0.25), 2)


_ANCH = {"left": "sw", "center": "s", "right": "se"}


def say(x, y, s, size=16, col="#ffffff", align="center", shadow=True):
    if not s:
        return
    font = ("Arial", int(size), "bold")
    if shadow:
        cv.create_text(x + 2, -y + 2, text=s, anchor=_ANCH[align], fill="#0b1d12", font=font,
                       justify=align, tags=TAG)
    cv.create_text(x, -y, text=s, anchor=_ANCH[align], fill=col, font=font, justify=align, tags=TAG)


def heart(x, y, s, col):
    dot(x - 4 * s, y + 3 * s, 9 * s, col)
    dot(x + 4 * s, y + 3 * s, 9 * s, col)
    poly([(x - 8.2 * s, y + 1.5 * s), (x + 8.2 * s, y + 1.5 * s), (x, y - 9 * s)], col)
    dot(x - 5 * s, y + 5 * s, 3 * s, mix(col, "#ffffff", 0.6))


def note(x, y, col="#ffffff"):
    dot(x, y, 10, col)
    line([(x + 4, y), (x + 4, y + 20)], col, 2.5)
    line([(x + 4, y + 20), (x + 12, y + 12)], col, 3)


def bar(x, y, w, h, v, lo, hi, label):
    v = clamp(v, 0, 1)
    rect(x - 4, y - 4, w + 8, h + 8, "#0f2217")
    rect(x, y, w, h, "#2a3a2f")
    col = mix(lo, hi, v * 1.2)
    fw = (w - 8) * v
    if fw > 0:
        rect(x + 4, y + 4, fw, h - 8, mix(col, "#000000", 0.2))
        rect(x + 4, y + 12, fw, h - 16, col)
        rect(x + 4, y + 19, fw, 5, mix(col, "#ffffff", 0.5))
    say(x + w / 2, y + 3, label, 13, "#ffffff")


# --------------------------------------------------------------------------- #
#  Background: rendered ONCE into a pixel buffer, shown as a single image item
# --------------------------------------------------------------------------- #
BG = [["#87ceeb"] * W for _ in range(H)]
_BGIMG = []


def _span(row, a, b, col):
    a, b = max(0, int(round(a))), min(W, int(round(b)))
    if b > a:
        BG[row][a:b] = [col] * (b - a)


def bg_rect(x0, y0, x1, y1, col):
    for r in range(max(0, int(H / 2 - y1)), min(H, int(H / 2 - y0) + 1)):
        _span(r, x0 + W / 2, x1 + W / 2, col)


def bg_ell(x, y, w, h, col, ang=0):
    cx, cy, a, b = x + W / 2, H / 2 - y, max(w, 1) / 2, max(h, 1) / 2
    th = math.radians(-ang)
    c, s = math.cos(th), math.sin(th)
    ext = math.sqrt((a * s) ** 2 + (b * c) ** 2)
    p = c * c / (a * a) + s * s / (b * b)
    q = 2 * s * c * (1 / (a * a) - 1 / (b * b))
    r2 = s * s / (a * a) + c * c / (b * b)
    for row in range(max(0, int(cy - ext)), min(H, int(cy + ext) + 1)):
        dy = row + 0.5 - cy
        disc = (q * dy) ** 2 - 4 * p * (r2 * dy * dy - 1)
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        _span(row, cx + (-q * dy - sq) / (2 * p), cx + (-q * dy + sq) / (2 * p), col)


def bg_circle(x, y, d, col):
    bg_ell(x, y, d, d, col)


def bg_ell3d(x, y, w, h, col, ang=0, steps=8, hi=0.55, dk=0.3):
    ramp = _ramp(col, steps, hi, dk)
    for i in range(steps):
        k = i / (steps - 1)
        sc = 1 - 0.55 * k
        bg_ell(x - w * 0.17 * k, y + h * 0.17 * k, w * sc, h * sc, ramp[i], ang)


def bg_poly(pts, col):
    P = [(x + W / 2, H / 2 - y) for x, y in pts]
    n = len(P)
    for row in range(max(0, int(min(p[1] for p in P))), min(H, int(max(p[1] for p in P)) + 1)):
        yy = row + 0.5
        xl, xr = 1e9, -1e9
        for i in range(n):
            xa, ya = P[i]
            xb, yb = P[(i + 1) % n]
            if (ya <= yy <= yb or yb <= yy <= ya) and ya != yb:
                x = xa + (xb - xa) * (yy - ya) / (yb - ya)
                xl, xr = min(xl, x), max(xr, x)
        if xr >= xl:
            _span(row, xl, xr, col)


def bg_line(p0, p1, col, w):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    bg_poly([(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny),
             (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)], col)


THEMES = [
    dict(name="Bamboo Forest", seed=7, sky=("#3b9cff", "#ffe6b0"), skypow=1.3,
         sun=(-270, 185, 96, "#ffc933"), glow="#fff6d6", cloud=("#ffffff", "#c9d8ee"),
         cpos=[(-60, 250, 1.0), (230, 215, 1.3), (-380, 120, 0.7)],
         mt=(("#9ab2d6", "#7a93bd"), ("#a6bcdc", "#869fc6")), snow=("#f4f8ff", "#c9d6ea"),
         far=("bamboo", [("#8fd68a", "#6bb86a", 60, 125, 17, 4), ("#5cb85a", "#3f9a46", 90, 195, 26, 6)]),
         ground=("#8fdc86", "#2c8a3c", "#1d6b2c"), flowers=["#ffffff", "#ffd1e3", "#fff3a0"],
         fg=("#2f8a3a", "#4fb04a", "#a6e79b", "#1f6a2c", "#7ccf70", "#3a9f44", "#4cb84e")),
    dict(name="Sunset Meadow", seed=11, sky=("#2c1f5e", "#ff9a5a"), skypow=1.1,
         sun=(150, -62, 170, "#ffd27a"), glow="#ffb36b", cloud=("#ffb0a0", "#d9708a"),
         cpos=[(-200, 200, 1.1), (120, 160, 0.9), (330, 230, 1.2), (-380, 90, 0.7)],
         mt=(("#8a5fa8", "#6a4585"), ("#9a6fb5", "#7a5595")), snow=("#ffd9b0", "#d9a0a8"),
         far=("bamboo", [("#6a8a5a", "#4f7048", 60, 125, 17, 4), ("#3f6a46", "#2f5538", 90, 195, 26, 6)]),
         ground=("#c9d77a", "#5f8a3a", "#3f6a28"), flowers=["#ffd1e3", "#ffb36b", "#fff3a0"],
         fg=("#2a5a3a", "#3f7a4a", "#b6e3a0", "#1d4a2c", "#6fbf70", "#2f7a44", "#3f9a50")),
    dict(name="Snowy Peaks", seed=21, sky=("#7ab8f5", "#eaf6ff"), skypow=1.2,
         sun=(-270, 185, 80, "#fff3b0"), glow="#ffffff", cloud=("#ffffff", "#d5e3f5"),
         cpos=[(-60, 250, 1.0), (230, 215, 1.3), (-380, 120, 0.7)],
         mt=(("#b9cfe8", "#92aacb"), ("#c9dbf0", "#a3b9d8")), snow=("#ffffff", "#dce8f7"),
         far=("pine", [("#2f6a52", "#3f8a6a", 60, 120, 30, 40), ("#1f5a45", "#2f7a5a", 90, 170, 44, 60)]),
         ground=("#f4faff", "#b7d1ec", "#9ab8da"), flowers=None, sparkle=True,
         fg=("#7fa8c0", "#a9cfe0", "#f2fbff", "#5f88a0", "#e6f4fa", "#9fc8d8", "#c2e2ee")),
    dict(name="Starry Night", seed=33, sky=("#04061c", "#2a2a6e"), skypow=1.0, stars=True,
         sun=(-270, 185, 84, "#f4f1d0"), glow="#6a7ac0", cloud=("#2c3a6e", "#1c2650"),
         cpos=[(-60, 250, 1.0), (230, 215, 1.3), (-380, 120, 0.7)],
         mt=(("#1e2a5a", "#141c42"), ("#26346a", "#1a2550")), snow=("#8a9ad0", "#5a6aa0"),
         far=("bamboo", [("#1f4a4a", "#16393a", 60, 125, 17, 4), ("#143a3a", "#0f2c2e", 90, 195, 26, 6)]),
         ground=("#1f5a4a", "#0c2f2a", "#061a18"), flowers=["#aef0ff", "#e8ff7a"], fireflies=True,
         fg=("#0f3a30", "#1c5a48", "#4fb09a", "#0a2a22", "#2f7a66", "#1a5a4a", "#2a7a62")),
]
_BGIMGS = []
_BGITEM = []
_ARENA = {}
TH = dict(sh1="#2a7a38", sh2="#1f6a2e", tuft1="#2a7a38", tuft2="#3f9a46")


def set_theme(idx, arena=False):
    """Swap the pre-rendered scenery + the ground-shadow colours."""
    th = THEMES[idx]
    G["theme"] = idx
    mid = mix(th["ground"][0], th["ground"][1], 0.6)
    TH.update(sh1=mix(mid, "#000000", 0.22), sh2=mix(mid, "#000000", 0.4),
              tuft1=mix(mid, "#000000", 0.2), tuft2=mix(mid, "#000000", 0.08))
    if _BGIMGS:
        if arena:
            if idx not in _ARENA:
                _ARENA[idx] = render_arena(th)
            cv.itemconfig(_BGITEM[0], image=_ARENA[idx])
        else:
            cv.itemconfig(_BGITEM[0], image=_BGIMGS[idx])


def render_theme(th):
    random.seed(th["seed"])
    hzr = int(H / 2 - HZ)
    top, bot = th["sky"]
    for r in range(H):
        BG[r] = ["#000000"] * W
    for r in range(hzr):
        BG[r] = [mix(top, bot, (r / hzr) ** th["skypow"])] * W
    if th.get("stars"):
        for _ in range(140):
            bg_circle(random.uniform(-445, 445), random.uniform(HZ + 30, TOP - 5),
                      random.choice((1.5, 2, 2, 3)), random.choice(("#ffffff", "#fff3b0", "#cfe3ff")))

    sx, sy, sd, scol = th["sun"]
    skyc = mix(top, bot, clamp((H / 2 - sy) / hzr, 0, 1) ** th["skypow"])
    for d, f in ((300, 0.2), (255, 0.35), (215, 0.5), (180, 0.65), (150, 0.8), (122, 0.95)):
        bg_circle(sx, sy, d * sd / 96, mix(skyc, th["glow"], f))
    bg_ell3d(sx, sy, sd, sd, scol, steps=12, hi=0.7, dk=0.15)

    cc, cs = th["cloud"]
    for cx, cy, k in th["cpos"]:
        puffs = [(0, 0, 62), (-40, -8, 46), (42, -8, 50), (18, 14, 46), (-20, 12, 42)]
        for dx, dy, d in puffs:
            bg_circle(cx + dx * k, cy + (dy - 6) * k, d * k, cs)
        for dx, dy, d in puffs:
            bg_circle(cx + dx * k, cy + dy * k, d * k, cc)

    def along(a, b, f):
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)

    def mountain(cx, py, w, lc, dc):
        L, R, P = (cx - w, HZ - 2), (cx + w, HZ - 2), (cx, py)
        M = (cx + w * 0.12, HZ - 2)
        bg_poly([P, L, M], lc)
        bg_poly([P, M, R], dc)
        A, B, C = along(P, L, 0.3), along(P, R, 0.3), along(P, M, 0.3)
        bg_poly([P, A, C], th["snow"][0])
        bg_poly([P, C, B], th["snow"][1])

    back, side = th["mt"]
    mountain(-130, 75, 260, *back)
    mountain(190, 55, 250, *back)
    mountain(-340, 20, 230, *side)
    mountain(400, 25, 210, *side)

    kind, layers = th["far"]
    for lay in layers:
        if kind == "bamboo":
            col, dk, hmin, hmax, step, w = lay
            x = -470 + random.uniform(0, 10)
            while x < 470:
                h = random.uniform(hmin, hmax)
                xt = x + random.uniform(-3, 3)
                bg_line((x, HZ - 4), (xt, HZ + h), col, w)
                yy = HZ + 22
                while yy < HZ + h - 8:
                    xx = x + (xt - x) * (yy - HZ) / h
                    bg_rect(xx - w / 2 - 1, yy - 0.8, xx + w / 2 + 1, yy + 0.8, dk)
                    yy += 24
                for _ in range(3):
                    bg_ell(xt + random.uniform(-14, 14), HZ + h - random.uniform(0, 30), 24, 7, dk,
                           random.choice((30, -30, 150, 210)))
                x += step + random.uniform(-4, 6)
        else:   # snowy pines
            c1, c2, hmin, hmax, step, w = lay
            x = -470 + random.uniform(0, 20)
            while x < 480:
                h = random.uniform(hmin, hmax)
                bg_rect(x - 2, HZ - 4, x + 2, HZ + h * 0.18, "#5a3b1e")
                for i in range(3):
                    yb = HZ + h * (0.12 + 0.26 * i)
                    yt = yb + h * 0.4
                    ww = w * (1 - 0.25 * i)
                    bg_poly([(x - ww / 2, yb), (x + ww / 2, yb), (x, yt)], c1)
                    bg_poly([(x, yt), (x, yb), (x + ww / 2, yb)], c2)
                    bg_poly([(x - ww * 0.2, yb + (yt - yb) * 0.6), (x + ww * 0.2, yb + (yt - yb) * 0.6), (x, yt)], "#ffffff")
                x += step + random.uniform(-6, 10)

    g0, g1, galt = th["ground"]
    for r in range(hzr, H):
        y = H / 2 - r - 0.5
        u = clamp((HZ - y) / (HZ - BOT), 0, 1)
        base = mix(g0, g1, u ** 0.8)
        alt = mix(base, galt, 0.14)
        spread = 100 + 150 * u
        for i in range(-6, 6):
            _span(r, i * spread + W / 2, (i + 1) * spread + W / 2 + 1, base if i % 2 == 0 else alt)

    if th.get("flowers"):
        for _ in range(26):
            y = random.uniform(HZ - 12, BOT + 25)
            x = random.uniform(-440, 440)
            s = 0.35 + 0.9 * (HZ - y) / (HZ - BOT)
            pc = random.choice(th["flowers"])
            for dx, dy in ((-3, 0), (3, 0), (0, 3), (0, -3)):
                bg_circle(x + dx * s, y + dy * s, 4.5 * s, pc)
            bg_circle(x, y, 4 * s, "#ffb703")
    if th.get("sparkle"):
        for _ in range(70):
            y = random.uniform(HZ - 12, BOT + 10)
            bg_circle(random.uniform(-445, 445), y, random.uniform(2, 5) * (0.5 + (HZ - y) / (HZ - BOT)), "#ffffff")
    if th.get("fireflies"):
        for _ in range(40):
            x, y = random.uniform(-440, 440), random.uniform(HZ - 60, BOT + 10)
            bg_circle(x, y, 11, "#3f8a5a")
            bg_circle(x, y, 4.5, "#f4ff7a")

    fm, fh, fl, fr, frh, l1, l2 = th["fg"]

    def big_stalk(x, w, d):
        bg_rect(x - w / 2, BOT - 10, x + w / 2, TOP + 10, fm)
        bg_rect(x - w * 0.18 - w * 0.275, BOT - 10, x - w * 0.18 + w * 0.275, TOP + 10, fh)
        bg_rect(x - w * 0.28 - w * 0.08, BOT - 10, x - w * 0.28 + w * 0.08, TOP + 10, fl)
        yy = BOT + 60 + (abs(x) * 7) % 40
        while yy < TOP:
            bg_ell(x, yy, w + 3, 8, fr)
            bg_ell(x - w * 0.2, yy + 2, w * 0.5, 3, frh)
            yy += 95
        for ly in (-40, 70, 175, 255):
            bg_ell3d(x + d * 36, ly + (abs(x) % 17), 78, 20, l1, ang=d * 24, steps=6)
            bg_ell3d(x + d * 26, ly + 28 + (abs(x) % 11), 60, 16, l2, ang=-d * 20, steps=6)

    for x, w, d in ((-428, 18, 1), (-398, 12, 1), (-436, 10, 1), (424, 18, -1), (396, 12, -1)):
        big_stalk(x, w, d)
    random.seed()

    img = tkinter.PhotoImage(master=cv, width=W, height=H)
    img.put(" ".join("{" + " ".join(row) + "}" for row in BG))
    return img


# ---- oval race track geometry (fake-perspective: the far side is narrower/smaller) ----
CY, YTOP, YBOT = -170, -30, -310
INA, INB, OUTA, OUTB = 250, 70, 410, 140       # inner / outer track ellipse radii (x, depth)
TRACK_COL = {"Bamboo Forest": "#c8794a", "Sunset Meadow": "#c4703f",
             "Snowy Peaks": "#b9c9dc", "Starry Night": "#7a5a7a"}


def proj(y):
    return 1 - 0.36 * clamp((y - YBOT) / (YTOP - YBOT), 0, 1)


def _rpt(a, b, p):
    y = CY + b * math.sin(p)
    return (a * math.cos(p) * proj(y), y)


def _ring(a, b, n=56):
    return [_rpt(a, b, math.tau * i / n) for i in range(n)]


def _ring_quads(a0, b0, a1, b1, n, c0, c1):
    for i in range(n):
        p0, p1 = math.tau * i / n, math.tau * (i + 1) / n + 0.004
        bg_poly([_rpt(a0, b0, p0), _rpt(a0, b0, p1), _rpt(a1, b1, p1), _rpt(a1, b1, p0)],
                c0 if i % 2 == 0 else c1)


def render_arena(th):
    """Stadium + 3D-looking oval running track, baked into one image."""
    random.seed(th["seed"] + 5)
    hz = 40
    hzr = int(H / 2 - hz)
    top, bot = th["sky"]
    for r in range(H):
        BG[r] = ["#000000"] * W
    for r in range(hzr):
        BG[r] = [mix(top, bot, (r / hzr) ** th["skypow"])] * W
    if th.get("stars"):
        for _ in range(110):
            bg_circle(random.uniform(-445, 445), random.uniform(hz + 110, TOP - 5),
                      random.choice((1.5, 2, 3)), random.choice(("#ffffff", "#fff3b0", "#cfe3ff")))
    sd, scol = 70, th["sun"][3]
    skyc = mix(top, bot, 0.3)
    for d, f in ((210, 0.25), (160, 0.45), (118, 0.7)):
        bg_circle(-300, 235, d, mix(skyc, th["glow"], f))
    bg_ell3d(-300, 235, sd, sd, scol, steps=10, hi=0.7, dk=0.15)
    cc, cs = th["cloud"]
    for cx, cy, k in ((-90, 262, 0.8), (210, 240, 1.0), (380, 285, 0.6)):
        for dx, dy, d in ((0, 0, 62), (-40, -8, 46), (42, -8, 50), (18, 14, 46)):
            bg_circle(cx + dx * k, cy + (dy - 6) * k, d * k, cs)
        for dx, dy, d in ((0, 0, 62), (-40, -8, 46), (42, -8, 50), (18, 14, 46)):
            bg_circle(cx + dx * k, cy + dy * k, d * k, cc)

    # grandstands with a cheering crowd
    bg_rect(-460, hz - 2, 460, hz + 92, "#7d8794")
    pal = ["#e04a3c", "#3da5ff", "#ffcc33", "#ff8fc1", "#5ec46a", "#b57edc", "#ffffff", "#ff8a3d"]
    for ri in range(3):
        y0 = hz + 4 + ri * 28
        bg_rect(-460, y0, 460, y0 + 26, mix("#c3ccd8", "#98a3b2", ri / 2))
        for xi in range(-455, 460, 14):
            col = random.choice(pal)
            xx = xi + random.uniform(-3, 3)
            bg_ell(xx, y0 + 8, 14, 12, mix(col, "#000000", 0.25))
            bg_circle(xx, y0 + 17, 9, "#f4d3b3")
    bg_rect(-460, hz + 92, 460, hz + 106, "#c0392b")
    for i in range(0, 66, 2):
        bg_rect(-460 + i * 14, hz + 92, -460 + (i + 1) * 14, hz + 106, "#ffffff")
    for i in range(8):
        bg_rect(-420 + i * 120 - 20, hz + 54, -420 + i * 120 + 20, hz + 90, random.choice(pal[:5]))

    g0, g1, galt = th["ground"]
    for r in range(hzr, H):
        y = H / 2 - r - 0.5
        u = clamp((hz - y) / (hz - BOT), 0, 1)
        base = mix(g0, g1, u ** 0.8)
        alt = mix(base, galt, 0.14)
        spread = 100 + 150 * u
        for i in range(-6, 6):
            _span(r, i * spread + W / 2, (i + 1) * spread + W / 2 + 1, base if i % 2 == 0 else alt)

    # outer curb, track lanes, inner curb, infield
    _ring_quads(OUTA, OUTB, OUTA + 22, OUTB + 12, 56, "#d83a3a", "#ffffff")
    trk = TRACK_COL.get(th["name"], "#c8794a")
    for i in range(3, -1, -1):
        t = (i + 1) / 4
        a, b = INA + (OUTA - INA) * t, INB + (OUTB - INB) * t
        bg_poly(_ring(a, b), "#ffffff")
        bg_poly(_ring(a - 2.5, b - 1.6), mix(trk, "#000000", 0.07 * (i % 2)))
    _ring_quads(INA - 14, INB - 8, INA, INB, 40, "#d83a3a", "#ffffff")
    bg_poly(_ring(INA - 14, INB - 8), mix(g0, g1, 0.45))
    bg_ell(0, CY + 6, 170, 38, "#4f9fd8")
    bg_ell(0, CY + 9, 150, 28, "#7cc2f0")
    for _ in range(14):
        fx = random.uniform(-190, 190)
        fy = CY + random.uniform(-40, 50)
        for dx, dy in ((-3, 0), (3, 0), (0, 3), (0, -3)):
            bg_circle(fx + dx, fy + dy, 4, random.choice(("#ffffff", "#ffd1e3", "#fff3a0")))
    # start / finish line (front centre)
    for j in range(7):
        for i in range(2):
            bg_rect(-12 + i * 12, CY - OUTB + 1 + j * 10, i * 12, CY - OUTB + 11 + j * 10,
                    "#111111" if (i + j) % 2 == 0 else "#ffffff")
    random.seed()

    img = tkinter.PhotoImage(master=cv, width=W, height=H)
    img.put(" ".join("{" + " ".join(row) + "}" for row in BG))
    return img


def build_background():
    for th in THEMES:
        _BGIMGS.append(render_theme(th))
    _BGITEM.append(cv.create_image(0, 0, image=_BGIMGS[0], tags="bg"))


# --------------------------------------------------------------------------- #
#  Snacks
# --------------------------------------------------------------------------- #
def draw_item(kind, x, y, a=0.0, k=1.0):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))

    def P(dx, dy):
        return x + dx * c - dy * s, y + dx * s + dy * c

    if kind == "apple":
        ell3d(x, y, 42 * k, 40 * k, "#d9261c", steps=9)
        dot(x - 9 * k, y + 9 * k, 8 * k, "#ffc9c4")
        line([(x, y + 18 * k), (x + 3 * k, y + 30 * k)], "#5a3b1e", 3 * k)
        ell3d(x + 11 * k, y + 28 * k, 16 * k, 8 * k, "#3fae3c", ang=25, steps=4)
    elif kind == "cookie":
        ell3d(x, y, 42 * k, 42 * k, "#d9a45b", steps=9)
        for dx, dy in ((-8, 6), (7, 9), (0, -5), (10, -4), (-10, -7)):
            dot(x + dx * k, y + dy * k, 6 * k, "#3b2314")
        dot(x - 10 * k, y + 11 * k, 6 * k, "#f3d9a6")
    elif kind == "bamboo":
        for i in (-1, 0, 1):
            ell3d(*P(0, i * 21 * k), 26 * k, 22 * k, "#63c24c", ang=90 + a, steps=6)
        for r in (-10.5, 10.5):
            ell(*P(0, r * k), 24 * k, 5 * k, "#2e7d32", a)
        ell3d(*P(13 * k, 34 * k), 28 * k, 9 * k, "#4cb849", ang=30 + a, steps=4)
        ell3d(*P(-12 * k, 28 * k), 22 * k, 8 * k, "#3ea63f", ang=150 + a, steps=4)
    elif kind == "honey":
        ell3d(x, y - 2 * k, 36 * k, 40 * k, "#f2a516", steps=8)
        ell3d(x, y + 19 * k, 30 * k, 11 * k, "#8b5a2b", steps=4)
        ell(x, y - 2 * k, 22 * k, 16 * k, "#fff1c9")
        dot(x, y - 2 * k, 7 * k, "#f2a516")
        dot(x - 10 * k, y + 8 * k, 6 * k, "#ffe29a")
    elif kind == "peach":
        ell3d(x, y, 42 * k, 40 * k, "#ff9e7a", steps=9)
        line([(x, y + 17 * k), (x + 4 * k, y + 5 * k), (x + 3 * k, y - 10 * k)], "#e0735a", 2 * k)
        ell3d(x + 8 * k, y + 22 * k, 18 * k, 9 * k, "#4cae4f", ang=30, steps=4)
        dot(x - 9 * k, y + 8 * k, 8 * k, "#ffe0d3")
    elif kind == "berry":
        for dx, dy in ((-9, -6), (9, -6), (0, 8)):
            ell3d(x + dx * k, y + dy * k, 22 * k, 22 * k, "#7b3fa0", steps=6)
            dot(x + (dx - 3) * k, y + (dy + 4) * k, 5 * k, "#d9b8ee")
        ell3d(x + 6 * k, y + 22 * k, 18 * k, 8 * k, "#4cae4f", ang=25, steps=4)
    elif kind == "cupcake":
        poly([(x - 15 * k, y - 2 * k), (x + 15 * k, y - 2 * k), (x + 10 * k, y - 20 * k),
              (x - 10 * k, y - 20 * k)], "#e58fb0")
        for dx in (-8, 0, 8):
            line([(x + dx * k, y - 3 * k), (x + dx * 0.7 * k, y - 19 * k)], "#c9709a", 1.5 * k)
        ell3d(x, y + 4 * k, 36 * k, 22 * k, "#fff0f5", steps=6)
        ell3d(x, y + 15 * k, 26 * k, 18 * k, "#ffd1e3", steps=5)
        dot(x, y + 27 * k, 9 * k, "#e0245e")
        dot(x - 2 * k, y + 29 * k, 3 * k, "#ffb3c6")
    elif kind == "watermelon":
        arc = [(x + 24 * k * math.cos(math.radians(a2)), y + 14 * k + 24 * k * math.sin(math.radians(a2)))
               for a2 in range(180, 361, 15)]
        poly(arc, "#2f8f46")
        arc2 = [(x + 20 * k * math.cos(math.radians(a2)), y + 14 * k + 20 * k * math.sin(math.radians(a2)))
                for a2 in range(180, 361, 15)]
        poly(arc2, "#ff4f68")
        poly([(x - 20 * k, y + 14 * k), (x + 20 * k, y + 14 * k), (x + 16 * k, y + 8 * k),
              (x - 16 * k, y + 8 * k)], "#ff7388")
        for dx, dy in ((-9, 2), (0, -4), (9, 2), (-4, -10), (5, -11)):
            ell(x + dx * k, y + dy * k + 4 * k, 4 * k, 7 * k, "#2b1a1a", 15)
    elif kind == "flag":
        line([(x - 16 * k, y - 26 * k), (x - 16 * k, y + 28 * k)], "#8b5a2b", 3 * k)
        for i in range(3):
            for j in range(2):
                rect(x - 14 * k + i * 12 * k, y + 4 * k + j * 12 * k, 12 * k, 12 * k,
                     "#222222" if (i + j) % 2 == 0 else "#ffffff")
        dot(x - 16 * k, y + 29 * k, 6 * k, "#ffd23f")
    elif kind == "chili":
        ell3d(x, y, 18 * k, 48 * k, "#e8261c", ang=-20, steps=7)
        ell(x + 8 * k, y + 22 * k, 12 * k, 8 * k, "#3fae3c", 35)
        dot(x - 3 * k, y + 8 * k, 4 * k, "#ffb3a7")
    else:  # angry rock
        ell3d(x, y, 52 * k, 42 * k, "#858b94", ang=a, steps=8)
        ell3d(*P(11 * k, -8 * k), 22 * k, 17 * k, "#767c85", ang=a, steps=4)
        line([P(-8 * k, 14 * k), P(-3 * k, 4 * k), P(-11 * k, -4 * k)], "#4d5259", 2 * k)
        dot(*P(-9 * k, 3 * k), 7 * k, "#ff3b30")
        dot(*P(9 * k, 3 * k), 7 * k, "#ff3b30")
        line([P(-15 * k, 12 * k), P(-4 * k, 8 * k)], "#2b2f33", 3 * k)
        line([P(15 * k, 12 * k), P(4 * k, 8 * k)], "#2b2f33", 3 * k)


# --------------------------------------------------------------------------- #
#  Panda (face reused by every game)
# --------------------------------------------------------------------------- #
SPECIES = [
    dict(name="Giant Panda", short="Giant", red=False, sclera=True, body="#f6f6f6", belly="#ffffff",
         head="#f9f9f9", limb="#2a2a30", limb_hi="#5b606a", patch="#2a2a30", ear="#2a2a30",
         ear_in="#5b606a", nose="#222222", muzzle="#f1f1f1", eyeline="#ffffff"),
    dict(name="Qinling Panda", short="Qinling", red=False, sclera=True, body="#efdcb5", belly="#f8ecd0",
         head="#f3e4c2", limb="#6b4426", limb_hi="#a47a52", patch="#6b4426", ear="#6b4426",
         ear_in="#b08a62", nose="#3a2414", muzzle="#fbf1da", eyeline="#fff4dc"),
    dict(name="Red Panda", short="Red", red=True, sclera=False, body="#c9561f", belly="#e07b3c",
         head="#d4602a", limb="#2b1b14", limb_hi="#5a3a2c", patch="#3a2016", ear="#c9561f",
         ear_in="#ffffff", nose="#1a1a1a", muzzle="#ffffff", eyeline="#2b1b14"),
]
HATS = [None, "party", "crown", "bow", "glasses", "flower"]


def draw_hat(x, y, s, hat):
    if hat == "party":
        bx = x + 8 * s
        b0, b1, tip = (bx - 17 * s, y + 34 * s), (bx + 17 * s, y + 34 * s), (bx + 14 * s, y + 90 * s)

        def L(f):
            return (b0[0] + (tip[0] - b0[0]) * f, b0[1] + (tip[1] - b0[1]) * f)

        def R(f):
            return (b1[0] + (tip[0] - b1[0]) * f, b1[1] + (tip[1] - b1[1]) * f)

        poly([b0, b1, tip], "#ff5fa2")
        poly([L(0.22), R(0.22), R(0.4), L(0.4)], "#ffe27a")
        poly([L(0.55), R(0.55), R(0.72), L(0.72)], "#5fc3ff")
        ell3d(tip[0], tip[1], 11 * s, 11 * s, "#ffe27a", steps=4)
    elif hat == "crown":
        gold = "#ffcc33"
        poly([(x - 25 * s, y + 36 * s), (x + 25 * s, y + 36 * s), (x + 27 * s, y + 52 * s), (x - 27 * s, y + 52 * s)], gold)
        poly([(x - 27 * s, y + 52 * s), (x - 19 * s, y + 72 * s), (x - 9 * s, y + 52 * s)], gold)
        poly([(x - 11 * s, y + 52 * s), (x, y + 80 * s), (x + 11 * s, y + 52 * s)], gold)
        poly([(x + 9 * s, y + 52 * s), (x + 19 * s, y + 72 * s), (x + 27 * s, y + 52 * s)], gold)
        line([(x - 24 * s, y + 49 * s), (x + 24 * s, y + 49 * s)], "#fff0a8", 1.5 * s)
        for dx, c in ((-16, "#3da5ff"), (0, "#e0245e"), (16, "#3da5ff")):
            dot(x + dx * s, y + 43 * s, 7 * s, c)
        for dx, dy in ((-19, 72), (0, 80), (19, 72)):
            dot(x + dx * s, y + dy * s, 5 * s, "#fff6c0")
    elif hat == "bow":
        cx, cy = x + 31 * s, y + 46 * s
        poly([(cx, cy), (cx - 20 * s, cy + 11 * s), (cx - 20 * s, cy - 11 * s)], "#ff3b6b")
        poly([(cx, cy), (cx + 20 * s, cy + 11 * s), (cx + 20 * s, cy - 11 * s)], "#ff3b6b")
        ell3d(cx, cy, 11 * s, 11 * s, "#d81e4f", steps=4)
    elif hat == "glasses":
        for sg in (-1, 1):
            ex, ey = x + sg * 19 * s, y + 3.6 * s
            dot(ex, ey, 21 * s, "#ffffff")
            dot(ex, ey, 17.5 * s, "#10203a")
            dot(ex - 3.5 * s, ey + 3.5 * s, 5.5 * s, "#7fb8ff")
            line([(ex + sg * 10 * s, ey + 1 * s), (ex + sg * 19 * s, ey + 3 * s)], "#ffffff", 2 * s)
        line([(x - 9 * s, y + 4 * s), (x + 9 * s, y + 4 * s)], "#ffffff", 2.2 * s)
    elif hat == "flower":
        cx, cy = x - 31 * s, y + 46 * s
        for i in range(6):
            a = math.radians(i * 60)
            dot(cx + math.cos(a) * 8 * s, cy + math.sin(a) * 8 * s, 10 * s, "#ff8fc1")
        dot(cx, cy, 9 * s, "#ffd23f")


def panda_face(x, y, s, mood="normal", m=0.0, look=(0, 0), cheeks=True, hat=None, sp=None):
    """Panda head. mood: normal | happy | hurt | sad | sleep | spicy.  s=1.65 is full size."""
    sp = sp or SPECIES[G["species"]]
    t = G["t"]
    r = s / 1.65
    red = sp["red"]
    if red:   # pointed ears with white insides
        for sg in (-1, 1):
            poly([(x + sg * 22 * s, y + 30 * s), (x + sg * 54 * s, y + 24 * s), (x + sg * 45 * s, y + 62 * s)], sp["ear"])
            poly([(x + sg * 30 * s, y + 33 * s), (x + sg * 48 * s, y + 30 * s), (x + sg * 44 * s, y + 53 * s)], sp["ear_in"])
    else:
        for sg in (-1, 1):
            ell3d(x + sg * 39 * s, y + 33 * s, 28 * s, 28 * s, sp["ear"], steps=5, hi=0.3)
            dot(x + sg * 39 * s, y + 32 * s, 13 * s, sp["ear_in"])
    ell3d(x, y, 92 * s, 78 * s, sp["head"], steps=11, dk=0.2)
    if red:   # white cheek tufts + lighter forehead
        for sg in (-1, 1):
            ell3d(x + sg * 29 * s, y - 10 * s, 36 * s, 27 * s, "#ffffff", ang=-sg * 25, steps=4, hi=0.0, dk=0.12)
        ell(x, y + 22 * s, 22 * s, 14 * s, "#e8935a")
    else:
        for sg in (-1, 1):
            ell3d(x + sg * 20 * s, y + 2.4 * s, 29 * s, 20 * s, sp["patch"], ang=-sg * 38, steps=4, hi=0.3)
    for sg in (-1, 1):
        ex, ey = x + sg * 19 * s, y + 3.6 * s
        a = 4.8 * s
        if red:
            ell(ex, ey, 16 * s, 12 * s, sp["patch"])
        if mood == "hurt":
            line([(ex - a, ey + a), (ex + a, ey - a)], sp["eyeline"], 2 * s)
            line([(ex - a, ey - a), (ex + a, ey + a)], sp["eyeline"], 2 * s)
        elif mood == "happy":
            line([(ex - a, ey - 1.2 * s), (ex, ey + 3.6 * s), (ex + a, ey - 1.2 * s)], sp["eyeline"], 2 * s)
        elif mood == "sleep":
            line([(ex - a, ey + 0.5 * s), (ex, ey - 2.5 * s), (ex + a, ey + 0.5 * s)], sp["eyeline"], 1.8 * s)
        else:
            if sp["sclera"]:
                dot(ex, ey, 10.5 * s, "#ffffff")
                dot(ex + look[0] * r, ey + look[1] * r, 6 * s, "#111111")
            else:
                dot(ex + look[0] * r * 0.5, ey + look[1] * r * 0.5, 9 * s, "#1a1a1a")
            dot(ex + look[0] * r + 1.5 * s, ey + look[1] * r + 2 * s, 2.4 * s, "#ffffff")
            if mood in ("sad", "spicy") and int(t * 2) % 2 == 0:
                ell(ex + sg * 5.5 * s, ey - 10 * s, 4.2 * s, 6.7 * s, "#8fd8ff")
        if red:   # tear-line stripe + white eyebrow dot
            line([(ex + sg * 1 * s, ey - 5 * s), (ex + sg * 4 * s, ey - 17 * s)], "#3a2016", 2.4 * s)
            dot(ex, ey + 9 * s, 5 * s, "#ffffff")
    ell3d(x, y - 15.8 * s, 39 * s if not red else 32 * s, 28 * s if not red else 22 * s,
          "#ffb3a7" if mood == "spicy" else sp["muzzle"], steps=5, hi=0.3, dk=0.08)
    ell3d(x, y - 7.3 * s, 17 * s, 11.5 * s, sp["nose"], steps=4, hi=0.4)
    dot(x - 3 * s, y - 4.8 * s, 3 * s, "#9aa0a8")
    my = y - 20.6 * s
    if m > 0.12:
        ell(x, my - m * 4.2 * s, (15.8 + 13.3 * m) * s, (4.85 + 17 * m) * s, "#4a0f1c")
        if m > 0.3:
            ell(x, my - m * 9.1 * s, (10.9 + 4.85 * m) * s, (4.85 + 5.45 * m) * s, "#ff8da0")
    else:
        line([(x, y - 12.1 * s), (x, my + 0.6 * s)], "#333333", 1.5 * s)
        sgn = -1 if mood in ("sad", "hurt") else 1
        for sg in (-1, 1):
            pts = [(x + sg * 10.3 * s * u, my - sgn * 3.6 * s * math.sin(u * math.pi))
                   for u in (i / 6 for i in range(7))]
            line(pts, "#333333", 1.5 * s)
    if mood == "spicy":
        for sg in (-1, 1):
            ell(x + sg * 35 * s, y - 9.7 * s, 21 * s, 13 * s, "#ff4a3d")
    elif cheeks and mood not in ("hurt", "sad"):
        for sg in (-1, 1):
            ell(x + sg * 35 * s, y - 9.7 * s, 14.5 * s, 9 * s, "#ffb6c6")
    if hat:
        draw_hat(x, y, s, hat)


def panda(x, dy, fat, mv, walk, lean, m, raise_, mood, look, cheeks=True, hat=None, k=1.0, gy=GY, sp=None):
    """Full panda. dy lifts it off the ground (screen px). k scales it; gy = ground line.
    raise_ may be a number or (left, right)."""
    sp = sp or SPECIES[G["species"]]
    t = G["t"]
    g = gy + dy
    black = sp["limb"]
    rl, rr = raise_ if isinstance(raise_, tuple) else (raise_, raise_)
    b = (math.sin(t * 3) * 3 + abs(math.sin(walk)) * 6 * mv) * k
    if mood == "happy":
        b += 3 * abs(math.sin(t * 16)) * k
    if mood == "hurt":
        x += math.sin(t * 70) * 4 * k
    hx, hy = x + lean * k, g + 192 * k + b

    sh = 1 - clamp(dy / 260, 0, 0.45)
    ell(x, gy - 6 * k, 240 * sh * k, 46 * sh * k, TH["sh1"])
    ell(x, gy - 6 * k, 175 * sh * k, 32 * sh * k, TH["sh2"])

    if sp["red"]:   # big ringed tail behind the body
        for i in range(8):
            u = i / 7
            tx = x + (58 + 70 * u) * fat * k
            ty = g + (40 + 150 * u - 70 * u * u) * k + b * 0.5
            ring = "#d9662c" if i % 2 == 0 else "#7a3014"
            ell3d(tx, ty, (58 - 20 * u) * k, (52 - 16 * u) * k, "#2b1b14" if i == 7 else ring, steps=3)
    ell3d(x + lean * 0.3 * k, g + 88 * k + b * 0.6, 140 * fat * k, 135 * k, sp["body"], steps=9, dk=0.22)
    ell3d(x + lean * 0.3 * k, g + 70 * k + b * 0.6, 82 * fat * k, 70 * k, sp["belly"], steps=3, dk=0.05, hi=0)
    for i, sg in enumerate((-1, 1)):
        bob = math.sin(walk + i * math.pi) * 5 * mv * k
        lxp = x + sg * 58 * fat * k
        ell3d(lxp, g + 28 * k + bob, 70 * k, 56 * k, black, ang=-sg * 25, steps=6, hi=0.35)
        ell(lxp - sg * 4 * k, g + 22 * k + bob, 26 * k, 20 * k, sp["limb_hi"], -sg * 25)
    for sg, rz in ((-1, rl), (1, rr)):
        ell3d(x + sg * (80 * fat + 4 * rz) * k + lean * 0.4 * k, g + (100 + rz * 26) * k + b,
              44 * k, 92 * k, black, ang=sg * (14 - 50 * rz), steps=6, hi=0.35)

    panda_face(hx, hy, 1.65 * k, mood, m, look, cheeks, hat, sp)
    if mood == "sad":
        ell(hx + 72 * k, hy + 36 * k - (t * 40) % 18, 10 * k, 15 * k, "#8fd8ff")
        if math.sin(t * 8) > 0 and k >= 1:
            say(x, g + 90, "grrr...", 15, "#7a4a3a", shadow=False)


# --------------------------------------------------------------------------- #
#  Game state
# --------------------------------------------------------------------------- #
G = dict(scene="menu", phase="play", theme=0, species=0, banner=["", 0.0, ""], t=0.0, last=time.perf_counter(), sel=0,
         px=0.0, vx=0.0, walk=0.0, lean=0.0,
         hunger=60.0, dh=60.0, score=0, level=1, lives=3,
         chew=0.0, hurt=0.0, mouth=0.0, mt=0.0, spawn=1.0,
         mx=9999.0, my=9999.0, down=False,
         foods=[], parts=[], texts=[],
         keys={"l": False, "r": False}, rel={"l": None, "r": None})
S = {}   # per-scene state
HELD = {"Left": "l", "a": "l", "A": "l", "Right": "r", "d": "r", "D": "r"}


def burst(x, y, n, colors, speed=220, grav=520, size=(5, 10), life=(0.4, 0.9)):
    if len(G["parts"]) > 140:
        return
    for _ in range(n):
        a = random.uniform(0, math.tau)
        sp = random.uniform(0.3, 1) * speed
        L = random.uniform(*life)
        G["parts"].append([x, y, math.cos(a) * sp, math.sin(a) * sp + speed * 0.3,
                           L, L, random.choice(colors), random.uniform(*size), grav])


def float_text(x, y, s, col):
    G["texts"].append([x, y, s, col, 1.0])


def finish():
    G["phase"] = "over"
    BEST[G["scene"]] = max(BEST[G["scene"]], G["score"])


def go(scene):
    if scene == "race" and G["scene"] != "race":
        RACE["level"] = 1
    if scene != "race":
        set_theme(0)
    G["banner"] = ["", 0.0, ""]
    G.update(scene=scene, phase="play", score=0, level=1, lives=3, chew=0.0, hurt=0.0,
             parts=[], texts=[], foods=[], px=0.0, vx=0.0, mt=0.0, hunger=55.0, dh=55.0,
             spawn=0.6, lean=0.0)
    S.clear()
    {"menu": init_menu, "catch": init_catch, "hop": init_hop, "simon": init_simon,
     "pop": init_pop, "pairs": init_pairs, "race": init_race, "play": init_play}[scene]()


def check_theme():
    """Every 5th level (5, 10, 15, ...) the scenery changes."""
    idx = (G["level"] // 5) % len(THEMES)
    if idx != G["theme"]:
        set_theme(idx)
        G["banner"] = ["LEVEL %d  -  %s" % (G["level"], THEMES[idx]["name"]), 3.2, ""]
        burst(0, 120, 40, ["#ffe27a", "#ffffff", "#8fd8ff", "#ff8da0"], 420, size=(6, 12), life=(0.8, 1.5))


def r_banner():
    b = G["banner"]
    if b[1] > 0:
        rrect3d(0, 205, 560, 74, 18, "#183a28")
        say(0, 207, b[0], 24, "#ffe27a")
        say(0, 183, b[2] or "A new world unlocked!", 13, "#c9f5cf")


def look_at_food(hx, hy):
    best = None
    for f in G["foods"]:
        if f["kind"] != "rock" and f["y"] > hy and (best is None or f["y"] < best["y"]):
            best = f
    if best:
        return (clamp((best["x"] - hx) / 100, -1, 1) * 3.5, 3.0)
    return (0.0, 0.0)


def panda_idle(dy=0, mood="normal", m=None, look=(0, 0), raise_=None, x=0.0, hunger=70):
    panda(x, dy, 0.86 + 0.24 * hunger / 100, 0, 0, 0, G["mouth"] if m is None else m,
          G["mouth"] if raise_ is None else raise_, mood, look)


def particles_and_texts():
    for p in G["parts"]:
        dot(p[0], p[1], max(1.5, p[7] * p[4] / p[5]), p[6])
    for s in G["texts"]:
        say(s[0], s[1], s[2], 18, s[3])


# --------------------------------------------------------------------------- #
#  HUD & panels
# --------------------------------------------------------------------------- #
def hud(hearts=False, center=None, sub=None):
    sc = G["scene"]
    say(-430, 287, "Score: %d" % G["score"], 20, "#ffffff", "left")
    say(430, 287, "Best: %d" % max(BEST[sc], G["score"]), 20, "#ffe27a", "right")
    if sub:
        say(-430, 262, sub, 15, "#c9f5cf", "left")
    if hearts:
        for i in range(3):
            heart(-34 + i * 34, 298, 1.3, "#ff4a5e" if i < G["lives"] else "#4a5560")
    if center:
        say(0, 275, center, 18, "#ffffff")


def panel(lines):
    x, y, w, h = -280, 62, 560, 235
    rect(x - 5, y - 5, w + 10, h + 10, "#f5e6a8")
    rect(x, y, w, h, "#183a28")
    rect(x + 8, y + 8, w - 16, h - 16, "#1f4a33")
    for yy, s, size, col in lines:
        say(0, yy, s, size, col)


def over_panel(title, line1, line2):
    blink = int(G["t"] * 2) % 2 == 0
    panel([(238, title, 36, "#ff8a7a"), (200, line1, 16, "#ffffff"),
           (165, line2, 22, "#ffe27a"),
           (112, "SPACE: play again" if blink else "", 19, "#ffffff"),
           (84, "ESC: back to menu", 14, "#c9f5cf")])


# --------------------------------------------------------------------------- #
#  MENU
# --------------------------------------------------------------------------- #
def init_menu():
    S["tsc"] = [1.0] * len(GAMES)


def tile_x(i):
    return (i - 3) * 112


def upd_menu(dt):
    G["mt"] = 1.0 if math.sin(G["t"] * 2.2) > 0.55 else 0.0
    for i in range(len(GAMES)):
        S["tsc"][i] += ((1.08 if i == G["sel"] else 1.0) - S["tsc"][i]) * min(1, dt * 14)


def r_menu():
    panda_idle(dy=-22)
    say(0, 280, "PANDA PLAYTIME", 34, "#ffe27a")
    say(0, 246, "Pick a game:  arrows + SPACE,  number keys,  or click", 13, "#ffffff")
    rrect3d(0, -300, 380, 34, 12, "#2c6a46")
    say(0, -309, "<   %s   >" % SPECIES[G["species"]]["name"], 15, "#ffffff")
    say(0, -272, "Choose your panda: UP / DOWN or click the arrows", 10, "#ffffff")
    for i, (sid, name, desc, icon) in enumerate(GAMES):
        x, y, sc = tile_x(i), 148, S["tsc"][i]
        sel = i == G["sel"]
        if sel:
            rrect(x, y, 114 * sc, 188 * sc, 20, "#ffe27a")
        rrect3d(x, y, 104 * sc, 176 * sc, 16, "#2f7a52" if sel else "#2c6a46")
        dot(x, y + 32 * sc, 66 * sc, "#bfe8c9" if sel else "#8fcfa4")
        draw_item(icon, x, y + 30 * sc, k=1.05 * sc)
        dot(x - 36, y + 68, 20, "#ffe27a")
        say(x - 36, y + 62, str(i + 1), 11, "#183a28", shadow=False)
        say(x, y - 28, name, 10, "#ffffff")
        say(x, y - 66, desc, 8, "#d6f5dc")
        say(x, y - 82, "Free play" if sid == "play" else "Best: %d" % BEST[sid], 9, "#ffe27a")


def menu_key(n):
    if n == "Up":
        G["species"] = (G["species"] + 1) % len(SPECIES)
    elif n == "Down":
        G["species"] = (G["species"] - 1) % len(SPECIES)
    elif n == "Left":
        G["sel"] = (G["sel"] - 1) % len(GAMES)
    elif n == "Right":
        G["sel"] = (G["sel"] + 1) % len(GAMES)
    elif n in ("space", "Return"):
        go(GAMES[G["sel"]][0])
    elif n.isdigit() and 1 <= int(n) <= len(GAMES):
        G["sel"] = int(n) - 1
        go(GAMES[G["sel"]][0])


def menu_click(x, y):
    if -320 < y < -282 and abs(x) < 190:
        G["species"] = (G["species"] + (1 if x > 0 else -1)) % len(SPECIES)
        return
    for i in range(len(GAMES)):
        if abs(x - tile_x(i)) < 52 and 60 < y < 236:
            G["sel"] = i
            go(GAMES[i][0])
            return


# --------------------------------------------------------------------------- #
#  1. MUNCH CATCH
# --------------------------------------------------------------------------- #
def init_catch():
    pass


def head_pos():
    return G["px"] + G["lean"], GY + 192


def catch_eat(f):
    k = f["kind"]
    hx, hy = head_pos()
    if k == "rock":
        G["hunger"] -= ROCK_PENALTY
        G["hurt"] = 1.1
        G["chew"] = 0
        float_text(hx, hy + 90, "Yuck! -%d" % ROCK_PENALTY, "#ff6b5e")
        burst(f["x"], f["y"], 18, ["#9aa0a8", "#c3c8ce", "#6f757d"], 300)
    else:
        hb, sc = VAL[k]
        G["hunger"] = min(100.0, G["hunger"] + hb)
        G["score"] += sc
        G["chew"] = 0.7
        float_text(hx, hy + 90, "+%d" % sc, "#ffe27a")
        burst(f["x"], f["y"], 16, ["#ffe27a", "#ff8da0", "#9be08f", "#ffffff"], 240)
    if G["hunger"] >= 100:
        G["level"] += 1
        G["score"] += 50
        G["hunger"] = 65.0
        float_text(hx, hy + 130, "FULL BELLY! LEVEL %d" % G["level"], "#8fffa0")
        burst(hx, hy, 40, ["#ffe27a", "#ff8da0", "#9be08f", "#8fd8ff"], 420, size=(6, 12), life=(0.6, 1.3))


def upd_catch(dt):
    check_theme()
    d = (1 if G["keys"]["r"] else 0) - (1 if G["keys"]["l"] else 0)
    if G["phase"] != "play":
        d = 0
    lim = 3400 * dt
    G["vx"] += clamp(d * SPEED - G["vx"], -lim, lim)
    G["px"] += G["vx"] * dt
    if abs(G["px"]) > 370:
        G["px"] = math.copysign(370, G["px"])
        G["vx"] = 0
    G["walk"] += abs(G["vx"]) * dt * 0.045
    G["lean"] = G["vx"] / SPEED * 14
    G["dh"] += (G["hunger"] - G["dh"]) * min(1, dt * 8)

    hx, hy = head_pos()
    near = False
    for f in G["foods"]:
        if f["kind"] != "rock" and abs(f["x"] - hx) < 120 and hy < f["y"] < hy + 300:
            near = True
    G["mt"] = 1.0 if near else 0.0
    if G["phase"] != "play":
        return

    lvl = G["level"]
    G["hunger"] -= (2.2 + 0.35 * lvl) * dt
    G["spawn"] -= dt
    if G["spawn"] <= 0:
        G["spawn"] = max(0.42, 1.05 - 0.07 * (lvl - 1)) * random.uniform(0.7, 1.2)
        if random.random() < min(0.32, 0.14 + 0.03 * lvl):
            kind = "rock"
        else:
            kind = random.choices(["bamboo", "apple", "cookie"], [5, 3, 2])[0]
        G["foods"].append(dict(kind=kind, x0=random.uniform(-380, 380), x=0, y=TOP + 40,
                               vy=min(420, (150 + 22 * lvl) * random.uniform(0.9, 1.2)),
                               ph=random.uniform(0, 6.28), fq=random.uniform(1.5, 3),
                               amp=min(30, (lvl - 1) * 8)))
    for f in G["foods"][:]:
        f["y"] -= f["vy"] * dt
        f["x"] = f["x0"] + math.sin(G["t"] * f["fq"] + f["ph"]) * f["amp"]
        if ((f["x"] - hx) / 68) ** 2 + ((f["y"] - hy) / 60) ** 2 < 1:
            G["foods"].remove(f)
            catch_eat(f)
        elif f["y"] < GY + 14:
            G["foods"].remove(f)
            burst(f["x"], GY, 7, ["#8bd17c", "#6fb765", "#b7e6a8"], 120, grav=300, size=(4, 8), life=(0.3, 0.6))
    if G["hunger"] <= 0:
        G["hunger"] = 0
        G["foods"] = []
        finish()


def r_catch():
    for f in G["foods"]:
        k = clamp(1 - (f["y"] - GY) / (TOP - GY), 0, 1)
        ell(f["x"], GY - 8, 26 + 40 * k, 7 + 10 * k, TH["sh2"])
    hunger = G["hunger"]
    hx, hy = head_pos()
    hurt, chewing = G["hurt"] > 0, G["chew"] > 0
    mood = "hurt" if hurt else "happy" if chewing else "sad" if hunger < 28 else "normal"
    m = 0.6 if hurt else (0.12 + 0.5 * abs(math.sin(G["t"] * 16))) if chewing else G["mouth"]
    panda(G["px"], 0, 0.86 + 0.24 * hunger / 100, min(1, abs(G["vx"]) / SPEED), G["walk"],
          G["lean"], m, G["mouth"], mood, look_at_food(hx, hy), hunger > 35)
    for f in G["foods"]:
        draw_item(f["kind"], f["x"], f["y"], 22 * math.sin(G["t"] * 2.3 + f["ph"]))
    particles_and_texts()
    bar(-175, 284, 350, 30, G["dh"] / 100, "#ff4040", "#4cd964", "BELLY")
    say(-430, 287, "Score: %d" % G["score"], 20, "#ffffff", "left")
    say(430, 287, "Best: %d" % max(BEST["catch"], G["score"]), 20, "#ffe27a", "right")
    say(-430, 262, "Level %d" % G["level"], 15, "#c9f5cf", "left")
    if G["phase"] == "over":
        over_panel("GAME OVER", "The panda is too hungry...", "Score: %d" % G["score"])


# --------------------------------------------------------------------------- #
#  2. ROCK HOP
# --------------------------------------------------------------------------- #
HX = -250


def init_hop():
    S.update(vy=0.0, py=0.0, air=False, obs=[], gi=[], sp=1.2, speed=380.0, dist=0.0,
             inv=0.0, walk=0.0, bonus=0, hint=4.0,
             tufts=[[random.uniform(-460, 460), random.uniform(BOT + 10, HZ - 8)] for _ in range(36)])


def hop_jump():
    if G["phase"] == "play" and not S["air"]:
        S["air"] = True
        S["vy"] = 820.0
        burst(HX, GY, 8, ["#8bd17c", "#b7e6a8"], 140, grav=300, size=(4, 7), life=(0.3, 0.5))


def upd_hop(dt):
    check_theme()
    S["hint"] = max(0, S["hint"] - dt)
    G["px"] = HX
    if S["air"]:
        S["py"] += S["vy"] * dt
        S["vy"] -= 2300 * dt
        if S["py"] <= 0:
            S["py"], S["vy"], S["air"] = 0.0, 0.0, False
            burst(HX, GY, 6, ["#8bd17c", "#b7e6a8"], 120, grav=300, size=(4, 7), life=(0.3, 0.5))
    G["mt"] = 0.0
    if G["phase"] != "play":
        return

    S["inv"] = max(0, S["inv"] - dt)
    lvl = 1 + int(S["dist"] / 1800)
    G["level"] = lvl
    sp = S["speed"] = min(760, 380 + 40 * (lvl - 1))
    S["dist"] += sp * dt
    if not S["air"]:
        S["walk"] += sp * dt * 0.02
    G["score"] = int(S["dist"] / 25) + S["bonus"]

    for tf in S["tufts"]:
        depth = (HZ - tf[1]) / (HZ - BOT)
        tf[0] -= sp * dt * (0.3 + 0.9 * depth)
        if tf[0] < -470:
            tf[0] = 470 + random.uniform(0, 40)
            tf[1] = random.uniform(BOT + 10, HZ - 8)

    S["sp"] -= dt
    if S["sp"] <= 0:
        S["sp"] = max(0.9, random.uniform(0.95, 1.7) - 0.05 * (lvl - 1))
        r = random.random()
        x0 = 520
        S["obs"].append(dict(x=x0, ph=random.uniform(0, 6)))
        if r > 0.6:
            S["obs"].append(dict(x=x0 + 78, ph=random.uniform(0, 6)))
        if r > 0.45:
            cx = x0 + (39 if r > 0.6 else 0)
            kind = random.choice(FOODS)
            for i in range(3):
                S["gi"].append(dict(kind=kind, x=cx + (i - 1) * 52, y=GY + 205 + 30 * math.sin(math.pi * i / 2),
                                    ph=i))

    for o in S["obs"][:]:
        o["x"] -= sp * dt
        if random.random() < dt * 9:
            burst(o["x"] + 24, GY + 4, 1, ["#8bd17c", "#b7e6a8", "#7fbf70"], 60, grav=200, size=(3, 6), life=(0.25, 0.5))
        if o["x"] < -520:
            S["obs"].remove(o)
        elif S["inv"] <= 0 and abs(o["x"] - HX) < 42 and S["py"] < 40:
            S["obs"].remove(o)
            G["lives"] -= 1
            S["inv"] = 1.5
            G["hurt"] = 0.7
            float_text(HX, GY + 270, "Ouch!", "#ff6b5e")
            burst(o["x"], GY + 24, 16, ["#9aa0a8", "#c3c8ce", "#6f757d"], 260)
            if G["lives"] <= 0:
                finish()
                return
    for gi in S["gi"][:]:
        gi["x"] -= sp * dt
        if gi["x"] < -520:
            S["gi"].remove(gi)
        elif math.hypot(gi["x"] - HX, gi["y"] - (GY + S["py"] + 130)) < 62:
            S["gi"].remove(gi)
            S["bonus"] += 10
            G["chew"] = 0.5
            float_text(HX + 30, GY + S["py"] + 270, "+10", "#ffe27a")
            burst(gi["x"], gi["y"], 12, ["#ffe27a", "#ff8da0", "#9be08f", "#ffffff"], 220)
    G["mt"] = 1.0 if any(abs(g["x"] - HX) < 170 for g in S["gi"]) else 0.0


def r_hop():
    for tf in S["tufts"]:
        depth = (HZ - tf[1]) / (HZ - BOT)
        s = 0.4 + 0.9 * depth
        ell(tf[0], tf[1], 20 * s, 6 * s, TH["tuft1"])
        ell(tf[0] + 5 * s, tf[1] + 3 * s, 10 * s, 6 * s, TH["tuft2"], 40)
        ell(tf[0] - 5 * s, tf[1] + 3 * s, 10 * s, 6 * s, TH["tuft2"], 140)
    for o in S["obs"]:
        ell(o["x"], GY - 6, 56, 13, TH["sh2"])
    if not (S["inv"] > 0 and int(G["t"] * 16) % 2 == 0):
        air = S["air"]
        mood = "hurt" if G["hurt"] > 0 else "happy" if G["chew"] > 0 else "normal"
        panda(HX, S["py"], 1.0, 0.0 if air else 1.0, S["walk"], 8, 0.6 if G["chew"] > 0 else G["mouth"],
              0.9 if air else 0.25, mood, (3, 1))
    else:
        ell(HX, GY - 6, 200, 38, TH["sh1"])
    for o in S["obs"]:
        draw_item("rock", o["x"], GY + 24, 14 * math.sin(G["t"] * 9 + o["ph"]))
    for g in S["gi"]:
        draw_item(g["kind"], g["x"], g["y"] + 4 * math.sin(G["t"] * 5 + g["ph"]), 0, 0.85)
    particles_and_texts()
    hud(hearts=True, sub="Level %d" % G["level"])
    if S["hint"] > 0 and G["phase"] == "play":
        say(0, 60, "SPACE / UP  =  JUMP!", 22, "#ffffff")
    if G["phase"] == "over":
        over_panel("OUCH!", "The rocks got you...", "Score: %d" % G["score"])


# --------------------------------------------------------------------------- #
#  3. MUNCH MEMORY
# --------------------------------------------------------------------------- #
PAD_COL = ["#4cb860", "#d9a45b", "#e04a3c", "#f4b400"]
PAD_ITEM = ["bamboo", "cookie", "apple", "honey"]
PAD_X = [-210, -70, 70, 210]
PAD_Y = 120
PAD_LABEL = ["<-  1", "UP  2", "DOWN  3", "->  4"]


def init_simon():
    S.update(seq=[random.randrange(4)], ph="intro", tm=0.0, i=0, idx=0, lit=-1,
             flash=-1, flash_t=0.0, round=1, lx=0.0)


def upd_simon(dt):
    G["px"] = 0.0
    S["tm"] += dt
    S["flash_t"] -= dt
    spd = max(0.55, 1 - 0.04 * (S["round"] - 1))
    ph = S["ph"]
    if G["phase"] != "play":
        S["lit"] = -1
        G["mt"] = 0.0
        return
    if ph == "intro":
        if S["tm"] > 0.9:
            S["ph"], S["i"], S["tm"] = "show", 0, 0.0
    elif ph == "show":
        on, off = 0.5 * spd, 0.22 * spd
        if S["tm"] < on:
            S["lit"] = S["seq"][S["i"]]
        elif S["tm"] < on + off:
            S["lit"] = -1
        else:
            S["i"] += 1
            S["tm"] = 0.0
            S["lit"] = -1
            if S["i"] >= len(S["seq"]):
                S["ph"], S["idx"] = "input", 0
    elif ph == "input":
        S["lit"] = S["flash"] if S["flash_t"] > 0 else -1
    elif ph == "cheer":
        S["lit"] = -1
        if S["tm"] > 1.0:
            S["ph"], S["i"], S["tm"] = "show", 0, 0.0
    tx = PAD_X[S["lit"]] if S["lit"] >= 0 else 0
    S["lx"] += (clamp(tx / 100, -1, 1) * 3.5 - S["lx"]) * min(1, dt * 10)
    G["mt"] = 1.0 if S["lit"] >= 0 and S["ph"] == "show" else 0.0


def simon_press(i):
    if S["ph"] != "input" or G["phase"] != "play":
        return
    S["flash"], S["flash_t"] = i, 0.28
    if i == S["seq"][S["idx"]]:
        S["idx"] += 1
        burst(PAD_X[i], PAD_Y, 8, [PAD_COL[i], "#ffffff"], 180)
        if S["idx"] == len(S["seq"]):
            G["score"] += 10 * len(S["seq"])
            G["chew"] = 1.0
            float_text(0, 40, "Yum! +%d" % (10 * len(S["seq"])), "#ffe27a")
            S["seq"].append(random.randrange(4))
            S["round"] += 1
            G["level"] = S["round"]
            S["ph"], S["tm"] = "cheer", 0.0
    else:
        float_text(PAD_X[i], PAD_Y + 60, "Oops!", "#ff6b5e")
        finish()


def r_simon():
    board(0, 118, 640, 170)
    for i in range(4):
        x, y = PAD_X[i], PAD_Y
        lit = S["lit"] == i
        col = PAD_COL[i]
        if lit:
            for rr, kk in ((190, 0.25), (165, 0.4), (145, 0.55)):
                ell(x, y - 2, rr, rr * 0.5, mix("#8b5a33", col, kk))
        ell(x, y - 8, 150, 74, mix(col, "#000000", 0.55))
        ell3d(x, y, 140, 70, mix(col, "#ffffff", 0.4) if lit else mix(col, "#000000", 0.12), steps=9)
        draw_item(PAD_ITEM[i], x, y + (14 + 10 * abs(math.sin(G["t"] * 14)) if lit else 8), 0, 1.2)
        say(x, 20, PAD_LABEL[i], 12, "#ffffff")
    mood = "happy" if G["chew"] > 0 else "sad" if G["phase"] == "over" else "normal"
    m = (0.12 + 0.5 * abs(math.sin(G["t"] * 16))) if G["chew"] > 0 else G["mouth"]
    panda(0, -34, 1.0, 0, 0, 0, m, G["mouth"], mood, (S["lx"], 3))
    particles_and_texts()
    hud(sub="Round %d" % S["round"])
    msg = {"intro": "Get ready...", "show": "Watch!", "input": "Your turn!", "cheer": "Great!"}[S["ph"]]
    if G["phase"] == "play":
        say(0, 220, msg, 24, "#ffffff")
    else:
        over_panel("WRONG SNACK!", "You reached round %d" % S["round"], "Score: %d" % G["score"])


# --------------------------------------------------------------------------- #
#  4. PANDA POP
# --------------------------------------------------------------------------- #
HOLES = [(-190, -130, 0.8), (0, -130, 0.8), (190, -130, 0.8),
         (-260, -235, 1.0), (0, -235, 1.0), (260, -235, 1.0)]
POP_KEYS = {"q": 0, "Q": 0, "w": 1, "W": 1, "e": 2, "E": 2, "a": 3, "A": 3, "s": 4, "S": 4, "d": 5, "D": 5,
            "1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5}


def init_pop():
    S.update(holes=[dict(st="idle", rise=0.0, t=0.0, dur=1.0, kind="hungry", want="apple")
                    for _ in HOLES], sp=0.8, fed=0, hint=5.0)


def pop_miss(h, i):
    G["lives"] -= 1
    x, y, s = HOLES[i]
    float_text(x, y + 100 * s, "Missed!", "#ff6b5e")
    if G["lives"] <= 0:
        finish()


def upd_pop(dt):
    S["hint"] = max(0, S["hint"] - dt)
    G["mt"] = 0.0
    if G["phase"] != "play":
        return
    lvl = 1 + S["fed"] // 6
    G["level"] = lvl
    for i, h in enumerate(S["holes"]):
        if h["st"] == "idle":
            continue
        h["t"] += dt
        if h["st"] == "up":
            h["rise"] = min(1.0, h["rise"] + dt / 0.16)
            if h["t"] > h["dur"]:
                h["st"], h["t"] = "down", 0.0
                if h["kind"] == "hungry":
                    pop_miss(h, i)
        elif h["st"] in ("fed", "woke"):
            if h["t"] > 0.55:
                h["st"], h["t"] = "down", 0.0
        elif h["st"] == "down":
            h["rise"] -= dt / 0.2
            if h["rise"] <= 0:
                h["rise"], h["st"] = 0.0, "idle"
    S["sp"] -= dt
    if S["sp"] <= 0:
        S["sp"] = max(0.35, 1.0 - 0.05 * lvl) * random.uniform(0.7, 1.2)
        active = sum(1 for h in S["holes"] if h["st"] != "idle")
        idle = [h for h in S["holes"] if h["st"] == "idle"]
        if idle and active < min(3, 1 + lvl // 2):
            h = random.choice(idle)
            h.update(st="up", t=0.0, rise=0.0,
                     kind="sleepy" if random.random() < min(0.3, 0.15 + 0.02 * lvl) else "hungry",
                     want=random.choice(FOODS), dur=max(0.75, 1.7 - 0.07 * lvl) * random.uniform(0.85, 1.15))


def pop_hit(i):
    if G["phase"] != "play":
        return
    h = S["holes"][i]
    x, y, s = HOLES[i]
    if h["st"] != "up" or h["rise"] < 0.3:
        return
    if h["kind"] == "hungry":
        bonus = int(5 * (1 - h["t"] / h["dur"]))
        G["score"] += 10 + bonus
        S["fed"] += 1
        h["st"], h["t"] = "fed", 0.0
        float_text(x, y + 120 * s, "+%d" % (10 + bonus), "#ffe27a")
        burst(x, y + 50 * s, 14, ["#ffe27a", "#ff8da0", "#9be08f", "#ffffff"], 230)
    else:
        h["st"], h["t"] = "woke", 0.0
        G["lives"] -= 1
        float_text(x, y + 120 * s, "Shh! It was napping!", "#ff6b5e")
        burst(x, y + 50 * s, 10, ["#9aa0a8", "#c3c8ce"], 200)
        if G["lives"] <= 0:
            finish()


def pop_click(x, y):
    best, bd = None, 1e9
    for i, (hx, hy, s) in enumerate(HOLES):
        d = math.hypot(x - hx, y - (hy + 30 * s))
        if d < 80 * s and d < bd:
            best, bd = i, d
    if best is not None:
        pop_hit(best)


def r_pop():
    t = G["t"]
    for i, (hx, hy, s) in enumerate(HOLES):
        h = S["holes"][i]
        ell(hx, hy, 160 * s, 46 * s, "#4a2c14")
        ell(hx, hy - 2 * s, 140 * s, 36 * s, "#1a0f08")
        if h["rise"] > 0.02:
            e = h["rise"] * h["rise"] * (3 - 2 * h["rise"])
            fy = hy - 48 * s + e * 98 * s
            sf = 0.95 * s
            if h["st"] == "fed":
                mood, m = "happy", 0.12 + 0.45 * abs(math.sin(t * 16))
            elif h["st"] == "woke":
                mood, m = "hurt", 0.6
            elif h["kind"] == "sleepy":
                mood, m = "sleep", 0.0
            else:
                mood, m = "normal", 0.65 + 0.3 * math.sin(t * 10)
            panda_face(hx, fy, sf, mood, m, (0, 2.5), True)
            if h["kind"] == "sleepy" and h["st"] == "up":
                say(hx + 48 * s, fy + 38 * s + 5 * math.sin(t * 3), "z", int(14 * s) + 2, "#ffffff")
                say(hx + 62 * s, fy + 54 * s + 5 * math.sin(t * 3 + 1), "Z", int(18 * s) + 2, "#ffffff")
            elif h["kind"] == "hungry" and h["st"] == "up" and h["rise"] > 0.9:
                bx, by = hx + 62 * s, fy + 52 * s
                dot(bx - 12 * s, by - 28 * s, 8 * s, "#ffffff")
                dot(bx - 5 * s, by - 16 * s, 12 * s, "#ffffff")
                dot(bx, by, 58 * s, "#ffffff")
                draw_item(h["want"], bx, by - 2 * s, 0, 0.55 * s)
        ell3d(hx, hy - 6 * s, 170 * s, 52 * s, "#8b5a33", steps=7)
        for dx in (-62, -30, 34, 66):
            ell(hx + dx * s, hy + 10 * s, 14 * s, 6 * s, "#4cae4f", 30)
    particles_and_texts()
    hud(hearts=True, sub="Level %d" % G["level"])
    if S["hint"] > 0 and G["phase"] == "play":
        say(0, 60, "Click the HUNGRY pandas!  (Q W E / A S D)", 18, "#ffffff")
    if G["phase"] == "over":
        over_panel("PANDAS ARE GRUMPY", "You fed %d pandas" % S["fed"], "Score: %d" % G["score"])


# --------------------------------------------------------------------------- #
#  5. HONEY PAIRS
# --------------------------------------------------------------------------- #
CW, CH = 92, 104


def card_pos(i):
    return (i % 4 - 1.5) * 104, 183 - (i // 4) * 112


def init_pairs():
    kinds = FOODS * 2
    random.shuffle(kinds)
    S.update(cards=[dict(kind=k, f=1.0, target=1.0, matched=False, hop=0.0) for k in kinds],
             first=None, pair=None, res=None, moves=0, time=0.0, peek=1.8, cur=0,
             pairs=0, wint=None)


def pairs_pick(i):
    if S["peek"] > 0 or S["res"] is not None or G["phase"] != "play":
        return
    c = S["cards"][i]
    if c["matched"] or c["target"] == 1:
        return
    c["target"] = 1.0
    if S["first"] is None:
        S["first"] = i
    else:
        S["moves"] += 1
        S["pair"] = (S["first"], i)
        S["res"] = 0.75


def pairs_click(x, y):
    for i in range(12):
        cx, cy = card_pos(i)
        if abs(x - cx) < CW / 2 and abs(y - cy) < CH / 2:
            S["cur"] = i
            pairs_pick(i)
            return


def upd_pairs(dt):
    G["px"] = 0.0
    if S["peek"] > 0:
        S["peek"] -= dt
        if S["peek"] <= 0:
            for c in S["cards"]:
                c["target"] = 0.0
    elif G["phase"] == "play":
        S["time"] += dt
    for c in S["cards"]:
        c["f"] += clamp(c["target"] - c["f"], -dt * 6, dt * 6)
        c["hop"] = max(0.0, c["hop"] - dt * 2.5)
    if S["res"] is not None:
        S["res"] -= dt
        if S["res"] <= 0:
            a, b = S["pair"]
            ca, cb = S["cards"][a], S["cards"][b]
            if ca["kind"] == cb["kind"]:
                ca["matched"] = cb["matched"] = True
                ca["hop"] = cb["hop"] = 1.0
                S["pairs"] += 1
                G["chew"] = 0.9
                for idx in (a, b):
                    cx, cy = card_pos(idx)
                    burst(cx, cy, 10, ["#ffe27a", "#ffffff", "#ff8da0"], 200)
                float_text(0, -150, "Match!", "#ffe27a")
                if S["pairs"] == 6:
                    S["wint"] = 0.8
            else:
                ca["target"] = cb["target"] = 0.0
            S["res"], S["first"] = None, None
    if S["wint"] is not None:
        S["wint"] -= dt
        if S["wint"] <= 0:
            S["wint"] = None
            G["score"] = max(50, 700 - 35 * S["moves"] - int(S["time"]) * 3)
            finish()
    G["mt"] = 0.0


def r_pairs():
    board(0, 71, 470, 380, "#6b4a2b")
    for i, c in enumerate(S["cards"]):
        cx, cy = card_pos(i)
        cy += 7 * math.sin(c["hop"] * math.pi) if c["matched"] else 0
        sx = max(0.04, abs(math.cos(math.pi * c["f"])))
        if i == S["cur"] and G["phase"] == "play":
            rrect(cx, cy, (CW + 10 + 3 * math.sin(G["t"] * 6)), CH + 10, 14, "#ffe27a", sx)
        if c["matched"]:
            rrect(cx, cy, CW + 8, CH + 8, 14, "#ffcc33", sx)
        if c["f"] > 0.5:
            rrect3d(cx, cy, CW, CH, 12, "#fff6dc", sx)
            draw_item(c["kind"], cx, cy, 0, max(0.2, sx) * 1.05)
        else:
            rrect3d(cx, cy, CW, CH, 12, "#2f7a4f", sx)
            if sx > 0.3:
                k = sx
                dot(cx, cy - 8 * k, 26 * k, "#e9f7ec")
                for dx, dy in ((-16, 14), (-6, 24), (6, 24), (16, 14)):
                    dot(cx + dx * k, cy + dy * k - 4 * k, 10 * k, "#e9f7ec")
    cx, cy = card_pos(S["cur"])
    mood = "happy" if G["chew"] > 0 else "normal"
    m = (0.12 + 0.5 * abs(math.sin(G["t"] * 16))) if G["chew"] > 0 else 0.0
    ell3d(0, -262, 330, 76, "#3f9a46", steps=6)
    panda_face(0, -200 + 4 * math.sin(G["t"] * 3), 1.15, mood, m, (clamp(cx / 100, -1, 1) * 3.5, 3), True)
    ell3d(0, -262, 330, 70, "#3f9a46", steps=6)
    particles_and_texts()
    hud(sub="Moves: %d     Time: %ds" % (S["moves"], int(S["time"])))
    if S["peek"] > 0:
        say(0, 285, "Memorize the cards!", 20, "#ffffff")
    elif G["phase"] == "play":
        say(0, -312, "Click a card (or arrows + SPACE)", 12, "#ffffff")
    if G["phase"] == "over":
        over_panel("ALL MATCHED!", "Done in %d moves and %d seconds" % (S["moves"], int(S["time"])),
                   "Score: %d" % G["score"])


# --------------------------------------------------------------------------- #
#  6. PANDA RACER  (3D oval track, 1-3 random laps, rival pandas, harder obstacles)
# --------------------------------------------------------------------------- #
LAP = 3400.0          # distance of one lap (all lanes race the same distance)
KBASE = 0.52          # panda scale at the front of the track
RACE = {"level": 1}
ORD = ["1st", "2nd", "3rd", "4th"]
HW = {"rock": 24, "log": 34, "mud": 36, "roller": 26}
BOT_POOL = [
    dict(name="Zippy", hat="glasses", col="#3da5ff", base=1.00, burst=True, nap=False, skill=0.80),
    dict(name="Steady", hat="party", col="#e04a3c", base=1.03, burst=False, nap=False, skill=0.92),
    dict(name="Lazy Lin", hat="flower", col="#b57edc", base=0.90, burst=False, nap=True, skill=0.85),
    dict(name="King Kai", hat="crown", col="#ff8a3d", base=1.10, burst=False, nap=False, skill=0.95),
    dict(name="Bella", hat="bow", col="#ff5fa2", base=1.00, burst=False, nap=False, skill=0.88),
]


def race_pos(lane, s):
    """Ground position of a runner in a lane after running distance s (counter-clockwise)."""
    phi = -math.pi / 2 + math.tau * s / LAP
    t = (lane + 0.5) / 4
    a, b = INA + (OUTA - INA) * t, INB + (OUTB - INB) * t
    y = CY + b * math.sin(phi)
    sc = proj(y)
    return a * math.cos(phi) * sc, y, sc


def gen_course(total):
    """Random obstacles; gaps shrink and nastier kinds appear further into the race."""
    obs = []
    s = 450 + random.uniform(0, 150)
    while s < total - 350:
        h = s / total
        kinds = [("rock", 5.0), ("mud", 3.2 * (1 - 0.7 * h) + 0.2)]
        if h > 0.2:
            kinds.append(("log", 1 + 3 * h))
        if h > 0.4:
            kinds.append(("roller", 5 * (h - 0.3)))
        kind = random.choices([k for k, _ in kinds], [w for _, w in kinds])[0]
        obs.append(dict(kind=kind, s=s, hit=False, ph=random.uniform(0, 6)))
        if kind == "rock" and h > 0.35 and random.random() < 0.3:
            obs.append(dict(kind="rock", s=s + 80, hit=False, ph=random.uniform(0, 6)))
        s += (520 - 280 * h) * random.uniform(0.8, 1.3)
    return obs


def gen_pickups(total, obs):
    out = []
    for _ in range(int(total / 1100) + 2):
        for _try in range(10):
            s = random.uniform(700, total - 400)
            if all(abs(s - o["s"]) > 130 for o in obs):
                out.append(dict(s=s, got=False))
                break
    return out


def init_race():
    lvl = RACE["level"]
    G["level"] = lvl
    idx = random.randrange(len(THEMES))
    set_theme(idx, arena=True)
    laps = random.randint(1, 3)
    total = laps * LAP
    pool = [b for b in BOT_POOL if lvl >= 3 or b["name"] != "King Kai"]
    picks = random.sample(pool, 3)
    lanes = [0, 1, 2, 3]
    random.shuffle(lanes)
    base = dict(s=0.0, v=0.0, py=0.0, vy=0.0, air=False, stun=0.0, boost=0.0, fin=None, walk=0.0)
    P = dict(base, name="YOU", col="#ffcc33", lane=lanes.pop(), sp=SPECIES[G["species"]], hat=None, last=None)
    bots = []
    for b in picks:
        bd = dict(base, **b)
        bd.update(lane=lanes.pop(), sp=random.choice(SPECIES), bt=0.0, napt=0.0, walk=random.uniform(0, 6))
        bots.append(bd)
    obs = [gen_course(total) for _ in range(4)]
    pk = [gen_pickups(total, obs[i]) for i in range(4)]
    S.update(ph="count", cd=3.4, time=0.0, P=P, bots=bots, obs=obs, pk=pk, laps=laps, total=total,
             endt=None, stand=[], hint=0.0, place=1, lap=1)
    G["banner"] = ["RACE %d  -  %d LAP%s" % (lvl, laps, "" if laps == 1 else "S"), 3.4,
                   "Tap LEFT / RIGHT to run, SPACE to jump  -  %s" % THEMES[idx]["name"]]


def rank_key(r):
    return 1e6 - r["fin"] if r["fin"] is not None else r["s"]


def race_jump():
    P = S["P"]
    if S["ph"] == "go" and P["fin"] is None and not P["air"]:
        P["air"] = True
        P["vy"] = 600.0


def race_tap(side):
    P = S["P"]
    if S["ph"] != "go" or P["fin"] is not None:
        return
    imp = 46.0 if side != P["last"] else 6.0       # alternate keys = fast, mashing one key = slow
    if P["stun"] > 0:
        imp *= 0.5
    P["v"] = min(P["v"] + imp, 730.0 if P["boost"] > 0 else 560.0)
    P["last"] = side


def race_dust(r):
    sx, sy, sc = race_pos(r["lane"], r["s"])
    return sx, sy


def race_hit(r, ob):
    sx, sy = race_dust(r)
    if ob["kind"] == "mud":
        r["v"] *= 0.55
        r["stun"] = max(r["stun"], 0.3)
        burst(sx, sy + 6, 8, ["#6b4a2e", "#4a3320"], 140, grav=500, size=(4, 8), life=(0.3, 0.6))
    else:
        r["v"] *= 0.35
        r["stun"] = 0.8
        ob["hit"] = True
        burst(sx, sy + 15, 14, ["#9aa0a8", "#c3c8ce", "#8b5a2b"], 260, size=(4, 9))
    if r is S["P"]:
        float_text(sx, sy + 90, "Ouch!", "#ff6b5e")


def bot_update(b, dt):
    lvl = RACE["level"]
    P = S["P"]
    bs = min(480.0, (310 + 16 * lvl) * b["base"])
    rub = clamp((P["s"] - b["s"]) / 900, -1, 1) * 0.10     # rubber-band: keeps the race close
    tgt = bs * (1 + rub)
    if b["burst"]:
        if b["bt"] > 0:
            b["bt"] -= dt
            tgt *= 1.35
        elif random.random() < dt * 0.35:
            b["bt"] = 0.8
    if b["nap"]:
        if b["napt"] > 0:
            b["napt"] -= dt
            tgt = 0
        elif random.random() < dt * 0.15:
            b["napt"] = 0.9
    if b["boost"] > 0:
        b["boost"] -= dt
        tgt *= 1.3
    if b["stun"] > 0:
        b["stun"] -= dt
        tgt *= 0.35
    if b["fin"] is not None:
        tgt = 0
    acc = 420 if tgt > b["v"] else 700
    b["v"] += clamp(tgt - b["v"], -acc * dt, acc * dt)
    b["s"] += b["v"] * dt
    b["walk"] += b["v"] * dt * 0.035
    if b["air"]:
        b["py"] += b["vy"] * dt
        b["vy"] -= 2200 * dt
        if b["py"] <= 0:
            b["py"], b["vy"], b["air"] = 0.0, 0.0, False
    if b["fin"] is not None:
        return
    nearest = None
    for ob in S["obs"][b["lane"]]:
        d = ob["s"] - b["s"]
        if ob["hit"] or d < -40:
            continue
        if nearest is None or d < nearest[0]:
            nearest = (d, ob)
    if nearest:
        d, ob = nearest
        if d < 320 and "plan" not in ob:
            ob["plan"] = random.random() < b["skill"]
        if ob.get("plan") and d < clamp(b["v"] * 0.30, 40, 180) and not b["air"]:
            b["air"], b["vy"] = True, 600.0
        if abs(d) < HW[ob["kind"]] + 14 and (b["py"] < 30 if ob["kind"] != "mud" else b["py"] < 6):
            race_hit(b, ob)
            ob["hit"] = ob["hit"] or ob["kind"] == "mud"
    for pk in S["pk"][b["lane"]]:
        if not pk["got"] and abs(pk["s"] - b["s"]) < 28:
            pk["got"] = True
            if random.random() < 0.6:
                b["boost"] = 1.5


def upd_race(dt):
    G["px"] = 0.0
    G["mt"] = 0.0
    P = S["P"]
    racers = [P] + S["bots"]
    if S["ph"] == "count":
        S["cd"] -= dt
        for r in racers:
            r["walk"] += dt * 2
        if S["cd"] <= 0:
            S["ph"] = "go"
            S["hint"] = 4.0
        return
    S["hint"] = max(0, S["hint"] - dt)
    if G["phase"] != "play":
        return
    if S["ph"] == "go":
        S["time"] += dt

    P["stun"] = max(0, P["stun"] - dt)
    P["boost"] = max(0, P["boost"] - dt)
    P["v"] = max(0.0, P["v"] - (P["v"] * (1.0 if P["fin"] is None else 3.5) + 15) * dt)
    if P["boost"] > 0 and P["fin"] is None:
        P["v"] = max(P["v"], min(P["v"] + 800 * dt, 640))
    P["s"] += P["v"] * dt
    P["walk"] += P["v"] * dt * 0.035
    if P["air"]:
        P["py"] += P["vy"] * dt
        P["vy"] -= 2200 * dt
        if P["py"] <= 0:
            P["py"], P["vy"], P["air"] = 0.0, 0.0, False
    if P["fin"] is None:
        for ob in S["obs"][P["lane"]]:
            if ob["hit"]:
                continue
            if abs(ob["s"] - P["s"]) < HW[ob["kind"]] + 14 and (P["py"] < 30 if ob["kind"] != "mud" else P["py"] < 6):
                race_hit(P, ob)
                if ob["kind"] == "mud":
                    ob["hit"] = True
        for pk in S["pk"][P["lane"]]:
            if not pk["got"] and abs(pk["s"] - P["s"]) < 34 and P["py"] < 70:
                pk["got"] = True
                P["boost"] = 1.6
                sx, sy = race_dust(P)
                float_text(sx, sy + 90, "BOOST!", "#ffe27a")
                burst(sx, sy + 40, 14, ["#ffe27a", "#f2a516", "#ffffff"], 240)
    for ob_list in S["obs"]:
        for ob in ob_list:
            if ob["kind"] == "roller" and not ob["hit"]:
                ob["s"] -= 110 * dt          # rolling boulders come back at you
    for b in S["bots"]:
        bot_update(b, dt)

    lap = min(S["laps"], int(P["s"] / LAP) + 1)
    if lap != S["lap"] and P["fin"] is None:
        S["lap"] = lap
        float_text(0, -60, "LAP %d / %d" % (lap, S["laps"]), "#ffe27a")
    for r in racers:
        if r["fin"] is None and r["s"] >= S["total"]:
            r["fin"] = S["time"]
            if r is P:
                S["ph"] = "done"
                S["endt"] = 1.6
    S["place"] = 1 + sum(1 for r in S["bots"] if rank_key(r) > rank_key(P))
    if S["endt"] is not None:
        S["endt"] -= dt
        if S["endt"] <= 0:
            S["endt"] = None
            race_end()


def race_end():
    racers = [S["P"]] + S["bots"]
    order = sorted(racers, key=rank_key, reverse=True)
    S["stand"] = [(r["name"], r["fin"]) for r in order]
    place = order.index(S["P"]) + 1
    S["place"] = place
    G["score"] = [500, 300, 150, 50][place - 1] + 50 * S["laps"]
    if place == 1:
        RACE["level"] += 1
    finish()


def draw_obstacle(ob, sx, sy, k):
    kk = k * 1.15
    kind = ob["kind"]
    if kind == "rock":
        draw_item("rock", sx, sy + 21 * kk, 0, kk)
    elif kind == "roller":
        draw_item("rock", sx, sy + 26 * kk, (G["t"] * 260) % 360, kk * 1.2)
    elif kind == "log":
        ell3d(sx, sy + 13 * kk, 72 * kk, 26 * kk, "#8b5a2b", steps=6)
        ell(sx - 31 * kk, sy + 13 * kk, 12 * kk, 25 * kk, "#d9b080")
        ell(sx + 31 * kk, sy + 13 * kk, 12 * kk, 25 * kk, "#d9b080")
    else:
        ell(sx, sy, 76 * kk, 24 * kk, "#4a3320")
        ell(sx, sy + 1 * kk, 60 * kk, 17 * kk, "#6b4a2e")
        dot(sx - 10 * kk, sy + 3 * kk, 5 * kk, "#8a6a48")
        dot(sx + 14 * kk, sy, 4 * kk, "#8a6a48")


def draw_racer(r):
    sx, sy, sc = race_pos(r["lane"], r["s"])
    k = KBASE * sc
    frac = min(1.0, r["v"] / 450)
    stun, boosting = r["stun"] > 0, r["boost"] > 0
    fin = r["fin"] is not None
    nap = r.get("napt", 0) > 0
    mood = "hurt" if stun else "sleep" if nap else "happy" if (boosting or fin) else "normal"
    ph = r["walk"]
    if fin:
        arms = (0.9, 0.9)
    else:
        arms = (0.75 * frac * (0.5 + 0.5 * math.sin(ph)), 0.75 * frac * (0.5 + 0.5 * math.sin(ph + math.pi)))
    m = 0.6 if stun else (0.2 + 0.25 * abs(math.sin(ph * 2)) * frac if mood == "normal" else 0.0)
    dy = r["py"] * k
    panda(sx, dy, 1.0, frac, ph, 6 * frac, m, arms, mood, (2.5, 0), True, r.get("hat"), k=k, gy=sy, sp=r["sp"])
    ell3d(sx + 2 * k, sy + dy + 80 * k, 48 * k, 38 * k, r["col"], steps=4)
    if boosting:
        for i in range(3):
            line([(sx - 50 * k - i * 16 * k, sy + dy + (50 + i * 22) * k),
                  (sx - 110 * k - i * 16 * k, sy + dy + (50 + i * 22) * k)], "#ffe27a", max(2, 4 * k))
    if stun:
        for i in range(3):
            a = G["t"] * 6 + i * 2.1
            dot(sx + math.cos(a) * 36 * k, sy + dy + 262 * k + math.sin(a) * 10 * k, max(4, 9 * k), "#ffe27a")
    if nap:
        say(sx + 40 * k, sy + dy + 240 * k, "Z", 12, "#ffffff")


def r_race():
    P = S["P"]
    racers = [P] + S["bots"]
    items = []
    for lane in range(4):
        for ob in S["obs"][lane]:
            if ob["hit"] and ob["kind"] != "mud":
                continue
            sx, sy, sc = race_pos(lane, ob["s"])
            items.append((sy + 0.5, lambda o=ob, x=sx, y=sy, k=KBASE * sc: draw_obstacle(o, x, y, k)))
        for pk in S["pk"][lane]:
            if not pk["got"]:
                sx, sy, sc = race_pos(lane, pk["s"])
                items.append((sy + 0.4, lambda x=sx, y=sy, k=KBASE * sc: draw_item(
                    "honey", x, y + 34 * k + 5 * math.sin(G["t"] * 5), 0, k * 1.2)))
    for r in racers:
        sx, sy, sc = race_pos(r["lane"], r["s"])
        items.append((sy, lambda rr=r: draw_racer(rr)))
    items.sort(key=lambda it: -it[0])      # far runners first, near runners on top
    for _, fn in items:
        fn()
    for r in racers:                        # name tags on top of everything
        sx, sy, sc = race_pos(r["lane"], r["s"])
        k = KBASE * sc
        ty = sy + r["py"] * k + 262 * k + 6
        say(sx, ty, r["name"], 10, r["col"])
        if r is P:
            poly([(sx - 7, ty + 30), (sx + 7, ty + 30), (sx, ty + 18)], "#ffe27a")
    particles_and_texts()

    lap = min(S["laps"], int(P["s"] / LAP) + 1)
    say(-430, 287, "Race %d" % RACE["level"], 20, "#ffffff", "left")
    say(430, 287, "Best: %d" % max(BEST["race"], G["score"]), 20, "#ffe27a", "right")
    say(0, 287, "LAP %d / %d" % (lap, S["laps"]), 22, "#ffffff")
    say(0, 260, "%s place    %.1fs" % (ORD[S["place"] - 1], S["time"]), 16, "#ffe27a")
    bar(230, -318, 200, 26, P["v"] / 560, "#ff7a4a", "#4cd964", "SPEED")
    if S["ph"] == "count":
        n = int(S["cd"]) + 1
        say(0, 20, str(n) if S["cd"] > 0.4 else "GO!", 80, "#ffe27a")
        say(0, -10, "Tap LEFT and RIGHT alternately to run!   SPACE = jump", 14, "#ffffff")
    elif S["ph"] == "go" and S["time"] < 1.2:
        say(0, 20, "GO!", 80, "#ffe27a")
    elif S["hint"] > 0:
        say(0, -10, "Alternate LEFT / RIGHT.  Jump rocks, logs and mud with SPACE", 13, "#ffffff")
    if G["phase"] == "over":
        lines = [(268, "%s PLACE%s" % (ORD[S["place"] - 1], "!" if S["place"] == 1 else ""), 30,
                  "#ffe27a" if S["place"] == 1 else "#ffffff")]
        for i, (name, ft) in enumerate(S["stand"]):
            lines.append((234 - i * 21, "%d.  %s    %s" % (i + 1, name, "%.1fs" % ft if ft is not None else "..."), 14,
                          "#ffe27a" if name == "YOU" else "#d6f5dc"))
        blink = int(G["t"] * 2) % 2 == 0
        lines += [(140, "Score: %d" % G["score"], 20, "#ffe27a"),
                  (110, ("SPACE: next race (harder!)" if S["place"] == 1 else "SPACE: race again") if blink else "", 17, "#ffffff"),
                  (84, "ESC: back to menu", 13, "#c9f5cf")]
        panel(lines)


# --------------------------------------------------------------------------- #
#  6. PLAYTIME  (sandbox: pet, tickle, feed, dress up, dance, sleep, ball)
# --------------------------------------------------------------------------- #
TRAY = ["bamboo", "apple", "cookie", "honey", "peach", "berry", "cupcake", "watermelon", "chili", "rock"]
# kind: (reaction text, belly change, joy change)
REACT = {"bamboo": ("Crunch!", 9, 5), "apple": ("Yum!", 8, 6), "cookie": ("Nom nom!", 10, 8),
         "honey": ("So sweet!", 7, 14), "peach": ("Juicy!", 8, 8), "berry": ("Yummy!", 6, 8),
         "cupcake": ("Delicious!", 11, 14), "watermelon": ("Refreshing!", 10, 10),
         "chili": ("HOT HOT HOT!", 3, -4), "rock": ("Yuck!!", -4, -14)}
BTNS = [("dance", 335, 130), ("sleep", 335, 70), ("hat", 335, 10), ("ball", 335, -50), ("species", 335, -110)]
FOOD_COL = {"bamboo": ["#63c24c", "#9be08f"], "apple": ["#d9261c", "#ff8da0"], "cookie": ["#d9a45b", "#f3d9a6"],
            "honey": ["#f2a516", "#ffe29a"], "peach": ["#ff9e7a", "#ffe0d3"], "berry": ["#7b3fa0", "#d9b8ee"],
            "cupcake": ["#ffd1e3", "#e0245e"], "watermelon": ["#ff4f68", "#2f8f46"],
            "chili": ["#e8261c", "#ffb3a7"], "rock": ["#9aa0a8", "#c3c8ce"]}


def tray_pos(i):
    return (i - 4.5) * 64, -285


def init_play():
    S.update(belly=60.0, joy=50.0, dbelly=60.0, djoy=50.0, sleep=False, dance=False, hat=0,
             ball=None, pet=0.0, hacc=0.0, nacc=0.0, steam=0.0, fly=[], hearts=[], notes=[],
             drag=None, gig=0.0, spicy=0.0, yuck=0.0, burp=0.0, bonk=0.0, tip=8.0, eat=0.0,
             pm=(9999.0, 9999.0), px=0.0, dy=0.0, hx=0.0, hy=GY + 192, say_t=0.0)


def play_feed(kind, x, y):
    if S["sleep"]:
        S["sleep"] = False
    S["fly"].append(dict(kind=kind, x=x, y=y, x0=x, y0=y, t=0.0))


def play_eat(kind):
    name, hb, jy = REACT[kind]
    hx, hy = S["hx"], S["hy"]
    S["belly"] = clamp(S["belly"] + hb, 0, 110)
    S["joy"] = clamp(S["joy"] + jy, 0, 100)
    float_text(hx, hy + 95, name, "#ffe27a" if jy > 0 else "#ff6b5e")
    if kind == "chili":
        S["spicy"] = 3.0
        burst(hx, hy - 20, 14, ["#ff8a5e", "#ffd23f"], 200)
    elif kind == "rock":
        S["yuck"] = 1.0
        burst(hx, hy - 20, 16, FOOD_COL["rock"], 260)
    else:
        G["chew"] = 0.9
        burst(hx, hy - 25, 14, FOOD_COL[kind] + ["#ffffff"], 230)
        if kind == "honey":
            for _ in range(3):
                S["hearts"].append([hx + random.uniform(-50, 50), hy + 20, random.uniform(-20, 20), 1.0])
    if S["belly"] >= 100 and kind not in ("rock", "chili"):
        S["burp"] = 1.2
        S["belly"] = 82.0
        float_text(hx + 30, hy + 60, "BURP!", "#bfe8ff")
        burst(hx + 10, hy - 30, 10, ["#bfe8ff", "#ffffff"], 160, grav=-80, size=(8, 14), life=(0.6, 1.0))


def play_press(x, y):
    hx, hy = S["hx"], S["hy"]
    for name, bx, by in BTNS:
        if abs(x - bx) < 54 and abs(y - by) < 24:
            if name == "dance":
                S["dance"] = not S["dance"]
                S["sleep"] = False
            elif name == "sleep":
                S["sleep"] = not S["sleep"]
                S["dance"] = False
            elif name == "hat":
                S["hat"] = (S["hat"] + 1) % len(HATS)
                burst(hx, hy + 60, 10, ["#ffe27a", "#ff8da0", "#ffffff"], 180)
            elif name == "ball":
                S["ball"] = None if S["ball"] else [200.0, 150.0, -180.0, 300.0]
            elif name == "species":
                G["species"] = (G["species"] + 1) % len(SPECIES)
                burst(hx, hy, 14, ["#ffe27a", "#ffffff", "#ff8da0"], 220)
            return
    for i, kind in enumerate(TRAY):
        tx, ty = tray_pos(i)
        if math.hypot(x - tx, y - ty) < 32:
            S["drag"] = kind
            return
    b = S["ball"]
    if b and math.hypot(x - b[0], y - b[1]) < 32:
        b[3] = 720.0
        b[2] = (b[0] - x) * 8 + random.uniform(-150, 150)
        return
    if ((x - hx) / 18) ** 2 + ((y - (hy - 8)) / 14) ** 2 < 1:
        S["gig"] = 0.7
        S["joy"] = min(100, S["joy"] + 3)
        float_text(hx, hy + 95, "Boop!", "#ffb6c6")
        return
    bx, by = S["px"], GY + 88 + S["dy"]
    if ((x - bx) / 72) ** 2 + ((y - by) / 66) ** 2 < 1:
        S["gig"] = 1.3
        S["sleep"] = False
        S["joy"] = min(100, S["joy"] + 6)
        float_text(hx, hy + 95, "Hehehe!", "#ffe27a")
        for _ in range(3):
            S["hearts"].append([bx + random.uniform(-50, 50), by + 20, random.uniform(-20, 20), 1.0])


def play_release(x, y):
    kind = S["drag"]
    if kind is None:
        return
    S["drag"] = None
    hx, hy = S["hx"], S["hy"]
    if ((x - hx) / 95) ** 2 + ((y - (hy - 20)) / 90) ** 2 < 1:
        play_feed(kind, x, y)
    elif y > -250:
        burst(x, y, 6, FOOD_COL[kind], 120, grav=500)
        float_text(x, y + 20, "Oops!", "#ffffff")


def upd_play(dt):
    t = G["t"]
    mx, my = G["mx"], G["my"]
    for k in ("gig", "spicy", "yuck", "burp", "bonk", "tip"):
        S[k] = max(0.0, S[k] - dt)
    dance = S["dance"] and not S["sleep"]
    S["px"] = 12 * math.sin(t * 2.5) if dance else 0.0
    S["dy"] = 8 * abs(math.sin(t * 5)) if dance else 0.0
    hx, hy = S["px"], GY + 192 + S["dy"]
    S["hx"], S["hy"] = hx, hy
    G["px"] = S["px"]

    S["belly"] = max(0.0, S["belly"] - (0.4 if S["sleep"] else 1.0) * dt)
    S["joy"] = clamp(S["joy"] + (0.8 if S["sleep"] else -0.7) * dt, 0, 100)
    S["dbelly"] += (S["belly"] - S["dbelly"]) * min(1, dt * 8)
    S["djoy"] += (S["joy"] - S["djoy"]) * min(1, dt * 8)

    pmx, pmy = S["pm"]
    speed = math.hypot(mx - pmx, my - pmy) / max(dt, 1e-3) if pmx < 9000 and mx < 9000 else 0.0
    S["pm"] = (mx, my)
    over = ((mx - hx) / 85) ** 2 + ((my - hy) / 72) ** 2 < 1 and S["drag"] is None
    S["pet"] += ((clamp(speed / 350, 0, 1) if over else 0.0) - S["pet"]) * min(1, dt * 7)
    if S["pet"] > 0.2:
        S["joy"] = min(100.0, S["joy"] + 16 * dt * S["pet"])
        S["hacc"] += dt * S["pet"] * 5
        while S["hacc"] >= 1:
            S["hacc"] -= 1
            S["hearts"].append([mx + random.uniform(-25, 25), my + 15, random.uniform(-25, 25), 1.0])

    for L in (S["hearts"], S["notes"]):
        for h in L[:]:
            h[1] += 60 * dt
            h[0] += h[2] * dt
            h[3] -= dt * 0.7
            if h[3] <= 0:
                L.remove(h)
    if dance:
        S["nacc"] += dt * 3
        while S["nacc"] >= 1:
            S["nacc"] -= 1
            S["notes"].append([hx + random.choice((-1, 1)) * random.uniform(90, 150),
                               hy + random.uniform(-60, 80), random.uniform(-20, 20), 1.0])
    if S["spicy"] > 0:
        S["steam"] += dt * 16
        while S["steam"] >= 1:
            S["steam"] -= 1
            for sg in (-1, 1):
                burst(hx + sg * 70, hy + 55, 1, ["#ffffff", "#ffd9d4"], 60, grav=-120, size=(8, 14), life=(0.4, 0.8))

    for f in S["fly"][:]:
        f["t"] += dt
        k = clamp(f["t"] / 0.28, 0, 1)
        e = k * k * (3 - 2 * k)
        f["x"] = f["x0"] + (hx - f["x0"]) * e
        f["y"] = f["y0"] + ((hy - 34) - f["y0"]) * e + 40 * math.sin(k * math.pi)
        if k >= 1:
            S["fly"].remove(f)
            play_eat(f["kind"])

    b = S["ball"]
    if b:
        b[3] -= 1300 * dt
        b[0] += b[2] * dt
        b[1] += b[3] * dt
        b[2] *= 1 - 0.15 * dt
        if b[1] < -232 and b[3] < 0:
            b[1] = -232
            b[3] = -b[3] * 0.8
            if b[3] < 90:
                b[3] = 0.0
        if abs(b[0]) > 360:
            b[0] = math.copysign(360, b[0])
            b[2] = -b[2] * 0.9
        if S["bonk"] <= 0 and ((b[0] - hx) / 100) ** 2 + ((b[1] - hy) / 88) ** 2 < 1 and b[3] < 0:
            b[3] = abs(b[3]) * 0.9 + 250
            b[2] += (b[0] - hx) * 3 + random.uniform(-80, 80)
            S["bonk"] = 0.3
            S["gig"] = 0.5
            S["joy"] = min(100.0, S["joy"] + 3)
            float_text(hx, hy + 100, "Bonk!", "#ffe27a")

    near = S["drag"] is not None and math.hypot(mx - hx, my - hy) < 150
    G["mt"] = 1.0 if (near or S["burp"] > 0 or S["spicy"] > 0) else 0.0


def r_play():
    t = G["t"]
    hx, hy = S["hx"], S["hy"]
    mx, my = G["mx"], G["my"]
    dance = S["dance"] and not S["sleep"]
    mood, m = "normal", G["mouth"]
    if S["yuck"] > 0:
        mood, m = "hurt", 0.6
    elif S["spicy"] > 0:
        mood, m = "spicy", 0.85
    elif S["sleep"]:
        mood, m = "sleep", 0.0
    elif S["gig"] > 0:
        mood, m = "happy", 0.45 + 0.3 * abs(math.sin(t * 18))
    elif G["chew"] > 0:
        mood, m = "happy", 0.12 + 0.5 * abs(math.sin(t * 16))
    elif S["burp"] > 0:
        mood, m = "normal", 0.8
    elif S["pet"] > 0.25:
        mood, m = "happy", 0.0
    elif S["belly"] < 25:
        mood = "sad"
    if S["sleep"]:
        look = (0, 0)
    else:
        look = (clamp((mx - hx) / 120, -1, 1) * 3.5, clamp((my - hy) / 120, -1, 1) * 3.0) if mx < 9000 else (0, 0)
    if dance:
        arms = (0.5 + 0.5 * math.sin(t * 6), 0.5 + 0.5 * math.sin(t * 6 + math.pi))
    elif S["gig"] > 0:
        arms = (0.35, 0.35)
    elif S["sleep"]:
        arms = (0.0, 0.0)
    else:
        arms = (G["mouth"], G["mouth"])
    lean = 8 * S["pet"] * (1 if mx > hx else -1) if S["pet"] > 0.1 else 0.0
    if S["gig"] > 0:
        lean += math.sin(t * 30) * 3
    panda(S["px"], S["dy"], 0.86 + 0.24 * min(S["belly"], 100) / 100, 1.0 if dance else 0.0,
          t * 8 if dance else 0.0, lean, m, arms, mood, look, True, HATS[S["hat"]])

    if S["sleep"]:
        for i, (dx, sz) in enumerate(((60, 16), (82, 20), (106, 24))):
            say(hx + dx, hy + 50 + i * 16 + 6 * math.sin(t * 2 + i), "Z", sz, "#ffffff")
    for h in S["hearts"]:
        heart(h[0], h[1], 1.1 + 0.3 * h[3], "#ff5a8a")
    for n_ in S["notes"]:
        note(n_[0], n_[1], mix("#ffffff", "#ffe27a", 1 - n_[3]))
    b = S["ball"]
    if b:
        ell(b[0], -240, 36 * clamp(1 - (b[1] + 232) / 400, 0.4, 1), 9, TH["sh2"])
        ell3d(b[0], b[1], 40, 40, "#ff5a5a", steps=8)
        ell(b[0], b[1], 40, 12, "#ffffff", t * 90)
        dot(b[0], b[1], 12, "#ffd23f")
    for f in S["fly"]:
        draw_item(f["kind"], f["x"], f["y"], 0, 1.0 - 0.4 * clamp(f["t"] / 0.28, 0, 1))
    particles_and_texts()

    board(0, -285, 700, 72, "#6b4a2b")
    for i, kind in enumerate(TRAY):
        tx, ty = tray_pos(i)
        hov = math.hypot(mx - tx, my - ty) < 32 and S["drag"] is None
        dot(tx, ty, 54, "#8a6a45" if hov else "#7a5a3a")
        draw_item(kind, tx, ty - 2, 0, 0.78 + (0.14 if hov else 0.0))
        say(tx + 20, ty - 34, str(i + 1) if i < 9 else "0", 8, "#f5e6a8", shadow=False)
    if S["drag"]:
        draw_item(S["drag"], mx, my, 0, 1.15)
    elif S["pet"] > 0.2:
        wob = math.sin(t * 20) * 6
        dot(mx + wob, my + 4, 30, "#ffffff")
        for dx in (-12, -4, 4, 12):
            dot(mx + wob + dx, my + 22, 12, "#ffffff")

    labels = {"dance": "Stop" if S["dance"] else "Dance", "sleep": "Wake" if S["sleep"] else "Sleep",
              "hat": "Hat", "ball": "Ball off" if S["ball"] else "Ball",
              "species": SPECIES[G["species"]]["short"]}
    for name, bx, by in BTNS:
        on = (name == "dance" and S["dance"]) or (name == "sleep" and S["sleep"]) or (name == "ball" and S["ball"])
        hov = abs(mx - bx) < 54 and abs(my - by) < 24
        rrect3d(bx, by, 108, 46, 14, "#ffb703" if on else ("#4aa86f" if hov else "#2f7a52"))
        say(bx, by - 9, labels[name], 15, "#ffffff")

    bar(-430, 284, 270, 30, S["dbelly"] / 100, "#ff4040", "#4cd964", "BELLY")
    bar(160, 284, 270, 30, S["djoy"] / 100, "#7a8aa0", "#ff5a8a", "JOY")
    if S["tip"] > 0:
        for i, s in enumerate(("Stroke the panda's head", "Click its belly to tickle",
                               "Drag snacks to its mouth", "Press 1-0 to feed fast, H = hat")):
            say(-370, 150 - i * 24, s, 12, "#ffffff", "left")
    if S["belly"] < 25 and not S["sleep"]:
        say(0, 262, "The panda is hungry!", 15, "#ffd0c8")


# --------------------------------------------------------------------------- #
#  Shared update / render / input
# --------------------------------------------------------------------------- #
UPDATERS = {"menu": upd_menu, "catch": upd_catch, "hop": upd_hop, "simon": upd_simon,
            "pop": upd_pop, "pairs": upd_pairs, "race": upd_race, "play": upd_play}
RENDERERS = {"menu": r_menu, "catch": r_catch, "hop": r_hop, "simon": r_simon,
             "pop": r_pop, "pairs": r_pairs, "race": r_race, "play": r_play}


def update(dt, now):
    G["t"] += dt
    for k in "lr":
        if G["keys"][k] and G["rel"][k] is not None and now - G["rel"][k] > 0.07:
            G["keys"][k] = False
            G["rel"][k] = None
    G["chew"] = max(0.0, G["chew"] - dt)
    G["hurt"] = max(0.0, G["hurt"] - dt)
    G["banner"][1] = max(0.0, G["banner"][1] - dt)
    for p in G["parts"][:]:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[3] -= p[8] * dt
        p[4] -= dt
        if p[4] <= 0:
            G["parts"].remove(p)
    for s in G["texts"][:]:
        s[1] += 55 * dt
        s[4] -= dt * 0.8
        if s[4] <= 0:
            G["texts"].remove(s)
    UPDATERS[G["scene"]](dt)
    G["mouth"] += (G["mt"] - G["mouth"]) * min(1, dt * 12)


def render():
    cv.delete(TAG)
    RENDERERS[G["scene"]]()
    r_banner()


def on_key(n):
    if n in HELD:
        G["keys"][HELD[n]] = True
        G["rel"][HELD[n]] = None
    sc = G["scene"]
    if n == "Escape":
        if sc != "menu":
            go("menu")
        return
    if sc == "menu":
        menu_key(n)
        return
    if G["phase"] == "over":
        if n in ("space", "Return"):
            go(sc)
        return
    if sc == "hop":
        if n in ("space", "Up", "w", "W"):
            hop_jump()
    elif sc == "simon":
        pad = {"Left": 0, "Up": 1, "Down": 2, "Right": 3, "1": 0, "2": 1, "3": 2, "4": 3}.get(n)
        if pad is not None:
            simon_press(pad)
    elif sc == "pop":
        if n in POP_KEYS:
            pop_hit(POP_KEYS[n])
    elif sc == "pairs":
        c = S["cur"]
        if n == "Left":
            S["cur"] = (c // 4) * 4 + (c % 4 - 1) % 4
        elif n == "Right":
            S["cur"] = (c // 4) * 4 + (c % 4 + 1) % 4
        elif n == "Up":
            S["cur"] = (c - 4) % 12
        elif n == "Down":
            S["cur"] = (c + 4) % 12
        elif n in ("space", "Return"):
            pairs_pick(c)
    elif sc == "race":
        if n in ("Left", "a", "A"):
            race_tap("L")
        elif n in ("Right", "d", "D"):
            race_tap("R")
        elif n in ("space", "Up", "w", "W"):
            race_jump()
    elif sc == "play":
        if n.isdigit():
            i = 9 if n == "0" else int(n) - 1
            if 0 <= i < len(TRAY):
                tx, ty = tray_pos(i)
                play_feed(TRAY[i], tx, ty)
        elif n in ("h", "H"):
            S["hat"] = (S["hat"] + 1) % len(HATS)


def on_key_release(n):
    if n in HELD:
        G["rel"][HELD[n]] = time.perf_counter()


def on_press(x, y):
    sc = G["scene"]
    if sc == "menu":
        menu_click(x, y)
    elif sc == "play":
        play_press(x, y)
    elif G["phase"] != "play":
        return
    elif sc == "simon":
        for i in range(4):
            if abs(x - PAD_X[i]) < 72 and abs(y - PAD_Y) < 45:
                simon_press(i)
    elif sc == "pop":
        pop_click(x, y)
    elif sc == "pairs":
        pairs_click(x, y)
    elif sc == "hop":
        hop_jump()
    elif sc == "race":
        race_jump()


def on_release(x, y):
    if G["scene"] == "play":
        play_release(x, y)


def loop():
    try:
        now = time.perf_counter()
        dt = min(0.05, now - G["last"])
        G["last"] = now
        update(dt, now)
        render()
        screen.update()
        screen.ontimer(loop, 10)
    except (turtle.Terminator, tkinter.TclError):
        pass


def main():
    build_background()
    go("menu")
    names = ["Left", "Right", "Up", "Down", "space", "Return", "Escape", "h", "H", "a", "A", "d", "D",
             "w", "W", "s", "S", "q", "Q", "e", "E"] + [str(i) for i in range(10)]
    for n in names:
        screen.onkeypress(lambda n=n: on_key(n), n)
        screen.onkeyrelease(lambda n=n: on_key_release(n), n)

    def xy(ev):
        return cv.canvasx(ev.x), -cv.canvasy(ev.y)

    def motion(ev):
        G["mx"], G["my"] = xy(ev)

    def press(ev):
        G["mx"], G["my"] = xy(ev)
        G["down"] = True
        on_press(*xy(ev))

    def release(ev):
        G["down"] = False
        on_release(*xy(ev))

    def leave(ev):
        G["mx"], G["my"] = 9999.0, 9999.0

    cv.bind("<Motion>", motion, add="+")
    cv.bind("<ButtonPress-1>", press, add="+")
    cv.bind("<ButtonRelease-1>", release, add="+")
    cv.bind("<Leave>", leave, add="+")
    screen.listen()
    G["last"] = time.perf_counter()
    loop()
    screen.mainloop()


if __name__ == "__main__":
    main()
