"""Things drawn in Paint, for the classic look: black wobbly line, one or two flat colours, white behind.

fn(c, i, p) draws standing on (0, 0), roughly 300 wide at k 1. i: the item from episode.json, p(beat) -> has that beat passed, and "p.t(beat)" seconds since it.
Marks (circle, arrow, cross, strike, scribble) are the red mouse-drawn ones, centred on (0, 0) or running from "a" to "b".
"""
import math
from functools import lru_cache

import skia

from . import cast
from . import draw as D

INK, RED, FONT = "#000000", "#e8000d", "DejaVuSans-Bold"
rect = skia.Rect.MakeXYWH
BITS = {}


def bit(f): BITS[f.__name__.rstrip("_")] = f; return f


def pen(w=6, color=INK, wob=1.6, seed=1, seg=38):
    q = skia.Paint(AntiAlias=True, Color=D.rgb(color), Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    if wob: q.setPathEffect(skia.DiscretePathEffect.Make(seg, wob, seed))
    return q


def fill(color): return skia.Paint(AntiAlias=True, Color=D.rgb(color))


def poly(*pts, close=True):
    q = skia.Path(); q.moveTo(*pts[0]); [q.lineTo(*z) for z in pts[1:]]
    if close: q.close()
    return q


def box(x, y, w, h): return poly((x, y), (x + w, y), (x + w, y + h), (x, y + h))
def oval(cx, cy, rx, ry): q = skia.Path(); q.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry)); return q


def shape(c, path, color="#ffffff", w=6, seed=1):
    """A flat colour, then the outline. The hand is steadier on small things."""
    if color: c.drawPath(path, fill(color))
    b = path.getBounds(); z = max(b.width(), b.height()); c.drawPath(path, pen(w, wob=min(.8, z / 160), seed=seed, seg=max(5, min(11, z / 14))))


def line(c, *pts, w=6, color=INK, seed=1, smooth=False): z = max(abs(a - b) for q in zip(*pts) for a, b in ((max(q), min(q)),)); c.drawPath(cast.curve(list(pts)) if smooth else poly(*pts, close=False), pen(w, color, min(.9, z / 100), seed, max(6, min(12, z / 8))))


def text(c, s, cx, cy, w, h, size, color=INK, lead=1.15): return D.draw_text(c, s, cx - w / 2, cy - h / 2, w, h, FONT, size, color, None, "center", lead=lead)


# ---------- the red mouse ----------
@bit
def circle(c, i, p):
    w, h = i.get("w", 400) / 2, i.get("h", 220) / 2; n = 26
    pts = [(w * (1 + .05 * math.sin(k * .9)) * math.cos(-2.2 + k / n * 6.75), h * (1 + .06 * math.cos(k * .7)) * math.sin(-2.2 + k / n * 6.75) - k * .35) for k in range(n + 1)]
    c.drawPath(cast.curve(pts), pen(i.get("pen", 11), i.get("color", RED), 1))


@bit
def arrow(c, i, p):
    """From "a" to "b" (relative to x, y); "bend" pushes the middle sideways."""
    (ax, ay), (bx, by) = i["a"], i["b"]; b = i.get("bend", 40); dx, dy = bx - ax, by - ay; n = math.hypot(dx, dy); mx, my = (ax + bx) / 2 - dy / n * b, (ay + by) / 2 + dx / n * b
    q = pen(i.get("pen", 12), i.get("color", RED), 1); c.drawPath(cast.curve([(ax, ay), (mx, my), (bx, by)]), q); an = math.atan2(by - my, bx - mx); z = i.get("head", 46)
    for d in (2.55, -2.7): c.drawLine(bx, by, bx + z * math.cos(an + d), by + z * math.sin(an + d), q)


@bit
def cross(c, i, p):
    w, h = i.get("w", 200) / 2, i.get("h", 200) / 2; q = pen(i.get("pen", 14), i.get("color", RED), 1.5); c.drawPath(cast.curve([(-w, -h), (0, 6), (w, h * .94)]), q); c.drawPath(cast.curve([(w * .95, -h * .96), (4, 0), (-w * .97, h)]), q)


@bit
def tick(c, i, p): z = i.get("w", 80) / 2; c.drawPath(poly((-z, 0), (-z * .25, z * .75), (z, -z * .9), close=False), pen(i.get("pen", 14), i.get("color", "#17a02a"), 1))


@bit
def strike(c, i, p): w = i.get("w", 500) / 2; c.drawPath(cast.curve([(-w, 8), (-w * .3, -5), (w * .4, 6), (w, -9)]), pen(i.get("pen", 13), RED, 1))


@bit
def words(c, i, p): text(c, i["t"], 0, 0, i.get("w", 700), i.get("h", 300), i.get("size", 64), i.get("color", INK))


# ---------- things ----------
@bit
def mug(c, i, p):
    c.drawPath(cast.curve([(64, -118), (118, -112), (116, -44), (60, -34)]), pen(14)); shape(c, box(-70, -146, 140, 146), i.get("color", "#ffffff"))
    for k in (-1, 0, 1): line(c, (k * 36, -170), (k * 36 + 12, -194), (k * 36 - 8, -216), (k * 36 + 6, -240), w=5, smooth=True, seed=k + 4)


@bit
def bowl(c, i, p):
    """Cereal."""
    for k in range(9): shape(c, oval(-112 + k * 28, -128 - 10 * (k % 3), 20, 16), ("#e9a13b", "#e84d3d", "#f2d13c")[k % 3], 5, k)
    line(c, (92, -140), (190, -250), w=12); shape(c, oval(200, -262, 20, 30), "#d0d0d0", 5); shape(c, cast.curve([(-160, -122), (-160, -122), (160, -122), (160, -122), (120, -30), (60, 0), (-60, 0), (-120, -30)], True), "#6fb7e9")


@bit
def laptop(c, i, p):
    shape(c, box(-210, -300, 420, 268), "#222222"); shape(c, box(-190, -282, 380, 230), i.get("color", "#ffffff"), 4); shape(c, poly((-210, -32), (210, -32), (262, 0), (-262, 0)), "#cfcfcf")
    if i.get("t"): text(c, i["t"], 0, -190, 360, 150, 46)
    if i.get("play"): c.drawPath(poly((-20, -130), (-20, -74), (30, -102)), fill(RED)); c.drawLine(-160, -64, 160, -64, pen(7, "#bbbbbb", 0)); c.drawLine(-160, -64, 20, -64, pen(7, RED, 0))


@bit
def shut(c, i, p):
    """The laptop, closed."""
    shape(c, poly((-230, -34), (230, -34), (240, 0), (-240, 0)), "#cfcfcf"); shape(c, box(-228, -52, 456, 20), "#8a8a8a", 5)


@bit
def shoe(c, i, p):
    """A running shoe facing right."""
    if i.get("remote"): c.save(); c.translate(-128, -186); c.rotate(14); shape(c, box(-34, -190, 68, 230), "#333333"); [c.drawCircle(-14 + 28 * (k % 2), -154 + 30 * (k // 2), 8, fill(RED if k == 0 else "#dddddd")) for k in range(8)]; c.restore()
    shape(c, cast.curve([(-190, -40), (-190, -40), (-200, -120), (-178, -190), (-178, -190), (-120, -172), (-70, -196), (-70, -196), (-20, -120), (60, -100), (160, -84), (196, -40), (196, -40)], True), i.get("color", "#e8473f")); shape(c, cast.curve([(-198, -44), (-198, -44), (202, -44), (202, -44), (206, -8), (180, 0), (-184, 0), (-204, -10)], True), "#ffffff")
    for k in range(4): line(c, (-66 + k * 32, -170 + k * 22), (-28 + k * 32, -186 + k * 22), w=7, seed=k)
    line(c, (-170, -76), (-90, -104), (0, -66), (90, -62), color="#ffffff", w=9, smooth=True)


@bit
def ipod(c, i, p):
    line(c, (0, -300), (-40, -350), (-120, -330), (-150, -260), w=5, smooth=True); line(c, (0, -300), (60, -350), (130, -320), (150, -250), w=5, smooth=True); [shape(c, oval(x, y, 17, 21), "#ffffff", 5) for x, y in ((-152, -246), (152, -236))]
    shape(c, box(-94, -300, 188, 300), "#f4f4f4"); shape(c, box(-72, -278, 144, 100), "#bfe3c0", 5); shape(c, oval(0, -86, 62, 62), "#ffffff", 5); shape(c, oval(0, -86, 22, 22), "#ffffff", 4); text(c, i.get("t", "ch. 1"), 0, -228, 136, 90, 34)


@bit
def lock(c, i, p):
    q = skia.Path(); q.addArc(rect(-52, -190, 104, 130), 180, 180); c.drawPath(q, pen(20)); shape(c, box(-80, -128, 160, 128), "#f2c21b"); c.drawCircle(0, -78, 16, fill(INK)); c.drawLine(0, -70, 0, -40, pen(12, wob=0))


def _biscuit(c, x, y, r, s=0):
    shape(c, oval(x, y, r, r * .94), "#d99a4e", max(4, r * .08), s)
    for k in range(6): a = k * 1.05 + s; c.drawCircle(x + r * .55 * math.cos(a) * (.6 + .4 * (k % 2)), y + r * .5 * math.sin(a), r * .1, fill("#5b2f12"))


@bit
def biscuit(c, i, p): _biscuit(c, 0, -90, 90)


@bit
def biscuits(c, i, p):
    """A heap of nineteen."""
    n = 0
    for row, m in enumerate((6, 5, 4, 3, 1)):
        for k in range(m): _biscuit(c, (k - (m - 1) / 2) * 104 + 8 * math.sin(n * 2.1), -52 - row * 80 + 5 * math.sin(n), 56, n); n += 1


@bit
def taxbox(c, i, p):
    for k in range(3): _biscuit(c, -80 + k * 80, -190 - 14 * (k % 2), 54, k)
    c.save(); c.translate(96, -190); c.rotate(9); shape(c, box(-50, -90, 110, 150), "#ffffff", 5); [line(c, (-32, -66 + k * 24), (40, -66 + k * 24), w=4, seed=k) for k in range(4)]; c.restore()
    shape(c, box(-180, -170, 360, 170), "#c89a63"); text(c, i.get("t", "TAX RETURN"), 0, -84, 340, 120, 46)


@bit
def voicenote(c, i, p):
    shape(c, box(-210, -110, 420, 110), "#dff3d8"); c.drawPath(poly((-180, -84), (-180, -26), (-132, -55)), fill(INK))
    for k in range(17): h = 8 + 34 * abs(math.sin(k * 1.7) * math.cos(k * .4)); c.drawLine(-104 + k * 17, -55 - h, -104 + k * 17, -55 + h, pen(8, wob=0))


@bit
def popcorn(c, i, p):
    """ "left": how much is still in it, 0 to 1. "stale": flies."""
    lv = i.get("left", 1); W = 120
    if lv > .7:
        for k in range(13): x = -108 + 36 * (k % 7) + 18 * (k // 7); shape(c, oval(x, -262 - 34 * (k // 7) - 9 * (k % 2), 26, 23), "#d9cf9a" if i.get("stale") else "#fff3a8", 5, k)
    q = poly((-W - 18, -256), (W + 18, -256), (W - 22, 0), (-W + 22, 0)); c.drawPath(q, fill("#ffffff")); c.save(); c.clipPath(q)
    for k in range(4): c.drawPath(poly((-138 + k * 79, -256), (-138 + k * 79 + 39, -256), (-98 + k * 56 + 28, 0), (-98 + k * 56, 0)), fill("#e23b32"))
    c.restore(); c.drawPath(q, pen())
    if lv <= .7:   # you can see what is missing
        y = -256 * lv; line(c, (-128, y), (128, y), w=5); [shape(c, oval(-84 + k * 42, y, 25, 20), "#d9cf9a" if i.get("stale") else "#fff3a8", 5, k) for k in range(5)]
    if i.get("stale"):
        for x, y in ((-150, -350), (20, -390), (150, -330)): c.drawCircle(x, y, 8, fill(INK)); line(c, (x - 18, y - 14), (x, y - 2), (x + 16, y - 16), w=4)


@bit
def wardrobe(c, i, p):
    """Crisps on top, a Christmas tree in front of them."""
    shape(c, box(-120, -300, 240, 300), "#b87d45"); line(c, (0, -296), (0, -4)); [c.drawCircle(x, -150, 8, fill(INK)) for x in (-18, 18)]
    shape(c, poly((-112, -410), (12, -410), (20, -304), (-120, -304)), "#f2c21b"); text(c, "crisps", -50, -356, 130, 60, 32)
    c.save(); c.translate(24, 0)
    for k in range(3): shape(c, poly((66, -400 + k * 42), (66 - 44 - k * 13, -330 + k * 46), (66 + 44 + k * 13, -330 + k * 46)), "#2f9a45", 5, k)
    c.drawPath(poly((66, -424), (74, -404), (94, -404), (78, -392), (84, -372), (66, -384), (48, -372), (54, -392), (38, -404), (58, -404)), fill("#f2c21b")); [c.drawCircle(x, y, 8, fill(RED)) for x, y in ((50, -346), (88, -300), (44, -262), (80, -256))]; c.restore()


@bit
def guitarbed(c, i, p):
    shape(c, box(-216, -210, 24, 210), "#9c6a38"); shape(c, box(192, -150, 24, 150), "#9c6a38"); shape(c, box(-192, -110, 384, 66), "#6fb7e9"); shape(c, cast.curve([(-186, -110), (-180, -150), (-110, -152), (-96, -112)], True), "#ffffff")
    c.save(); c.translate(56, -146); c.rotate(-8); shape(c, box(-230, -13, 190, 24), "#6b4420", 5); shape(c, cast.curve([(-60, -44), (0, -54), (36, -34), (90, -60), (130, 0), (90, 56), (36, 32), (0, 50), (-60, 42), (-78, 0)], True), "#d98b3a"); c.drawCircle(18, -1, 20, fill(INK)); line(c, (-226, -3), (96, -1), w=3); line(c, (-226, 4), (96, 5), w=3); c.restore()


@bit
def journal(c, i, p):
    shape(c, poly((-130, -330), (130, -330), (130, 0), (-130, 0)), "#8a5327"); line(c, (-100, -326), (-100, -4), w=5); line(c, (94, -326), (94, -4), w=9); text(c, "MY LIFE", 0, -220, 170, 100, 40, "#f3dcb0")
    if i.get("tag"): line(c, (130, -300), (180, -330), w=4); c.save(); c.translate(236, -340); c.rotate(-7); shape(c, box(-64, -40, 128, 80), "#fff27a", 5); text(c, i["tag"], 0, 0, 120, 70, 48); c.restore()
    if "web" in i and p(i["web"]):
        for a in (0, 22, 45, 68, 90): r = math.radians(a); line(c, (-130, -330), (-130 + 150 * math.cos(r), -330 + 150 * math.sin(r)), w=3, color="#ffffff")
        for z in (50, 90, 130): c.drawPath(cast.curve([(-130 + z * math.cos(math.radians(a)), -330 + z * math.sin(math.radians(a))) for a in (0, 22, 45, 68, 90)]), pen(3, "#ffffff", .5))


@bit
def calendar(c, i, p):
    """A paper calendar, 460 wide. "n": how many crosses; "from"/"to": beats they are drawn between; "gap": the day that was missed."""
    n = i.get("n", 10); gap = i.get("gap"); shape(c, box(-230, -440, 460, 440)); c.drawRect(rect(-227, -437, 454, 74), fill(i.get("top", "#e23b32"))); line(c, (-230, -362), (230, -362)); text(c, i.get("t", "JANUARY"), 0, -400, 440, 70, 46, "#ffffff")
    if "from" in i: n = round(n * p.u(i["from"], i.get("to", i["from"] + 1)))
    for k in range(1, 7): line(c, (-230 + k * 65.7, -360), (-230 + k * 65.7, 0), w=3, seed=k)
    for k in range(1, 5): line(c, (-230, -360 + k * 72), (230, -360 + k * 72), w=3, seed=k + 9)
    for k in range(n):
        if k == gap: continue
        x, y = -230 + (k % 7 + .5) * 65.7, -360 + (k // 7 + .5) * 72; j = 3 * math.sin(k * 5); line(c, (x - 21, y - 22 + j), (x + 21, y + 21), w=8, color=RED, seed=k); line(c, (x + 20 + j, y - 21), (x - 21, y + 22), w=8, color=RED, seed=k + 3)
    if gap is not None and "ring" in i and p(i["ring"]): c.save(); c.translate(-230 + (gap % 7 + .5) * 65.7, -360 + (gap // 7 + .5) * 72); circle(c, {"w": 116, "h": 112, "color": "#1766d8", "pen": 9}, p); c.restore()


@bit
def milkshake(c, i, p):
    line(c, (20, -250), (66, -360), w=12, color=RED); shape(c, cast.curve([(-84, -236), (-60, -286), (0, -304), (60, -286), (84, -236)], True), "#ffffff"); shape(c, oval(-4, -310, 17, 17), RED, 5); shape(c, poly((-92, -240), (92, -240), (60, 0), (-60, 0)), "#f7b6cc")


@bit
def icecream(c, i, p):
    """A tub. "n" of them, stacked."""
    for k in range(i.get("n", 1)):
        c.save(); c.translate((k % 3 - 1) * 172 if i.get("n", 1) > 1 else 0, -(k // 3) * 176); shape(c, poly((-78, -120), (78, -120), (62, 0), (-62, 0)), ("#fbe3b2", "#f7b6cc", "#c8e8b8")[k % 3]); shape(c, box(-86, -146, 172, 30), "#ffffff"); text(c, "ICE CREAM", 0, -62, 130, 90, 28); c.restore()


@bit
def cash(c, i, p):
    c.rotate(-6); [shape(c, box(-150 + k * 12, -150 - k * 14, 300, 140), "#a6d59a", 5, k) for k in (1, 0)]; shape(c, oval(0, -80, 48, 48), "#d6efce", 5); text(c, i.get("t", "$40"), 0, -80, 200, 90, 46)


@bit
def waffle(c, i, p):
    """A waffle maker. Shiny."""
    shape(c, cast.curve([(-170, -170), (-150, -330), (0, -380), (150, -330), (170, -170)], True), "#3a3a3a"); shape(c, box(-190, -160, 380, 30), "#cccccc"); shape(c, oval(0, -246, 104, 68), "#eeb356"); c.save(); c.clipPath(oval(0, -246, 102, 66))
    for k in range(-3, 4): line(c, (k * 34, -330), (k * 34, -160), w=5, color="#a8641c", seed=k + 5); line(c, (-120, -246 + k * 26), (120, -246 + k * 26), w=5, color="#a8641c", seed=k + 9)
    c.restore(); shape(c, box(-170, -128, 340, 90), "#3a3a3a"); [shape(c, box(x, -38, 50, 38), "#222222") for x in (-150, 100)]; c.drawCircle(120, -84, 13, fill(RED))


@bit
def mat(c, i, p):
    """A yoga mat, still rolled, with its label on."""
    shape(c, box(-190, -110, 340, 110), "#a77bd1"); shape(c, oval(150, -55, 40, 55), "#8a5cb8"); line(c, (150, -55), (166, -70), (150, -90), (128, -56), (152, -24), (178, -52), w=4, smooth=True); shape(c, box(-110, -110, 110, 110), "#ffffff", 5); text(c, "NEW", -55, -55, 104, 90, 36)


@bit
def paper(c, i, p):
    """A sheet of paper. "t": what is written on it; "lines": several, each {t, at, cut}: cut crosses it out."""
    w, h = i.get("w", 420), i.get("h", 460); c.rotate(i.get("rot", -2)); shape(c, box(-w / 2, -h, w, h))
    for k, q in enumerate(i.get("lines", [])):
        y = -h + 70 + k * i.get("gap", 96)
        if not p(q.get("at", 0)): continue
        z = i.get("size", 50); text(c, q["t"], 0, y, w - 40, 90, z)
        if "cut" in q and p(q["cut"]): c.save(); c.translate(0, y); strike(c, {"w": min(w - 60, len(q["t"]) * z * .72)}, p); c.restore()
    if i.get("t"): text(c, i["t"], 0, -h / 2, w - 50, h - 50, i.get("size", 56))


@bit
def medal(c, i, p):
    c.drawPath(poly((-70, -420), (-14, -420), (30, -230), (-26, -230)), fill("#2a62c9")); c.drawPath(poly((70, -420), (14, -420), (-30, -230), (26, -230)), fill(RED)); shape(c, oval(0, -130, 124, 124), "#f2c21b"); text(c, i.get("t", "RUNNER"), 0, -148, 210, 70, 44); text(c, i.get("sub", "0 km"), 0, -92, 200, 60, 38)


@bit
def bank(c, i, p):
    shape(c, poly((-190, -210), (190, -210), (0, -310)), "#d9d9d9"); shape(c, box(-170, -210, 340, 30)); [shape(c, box(x, -180, 36, 140), "#ffffff", 6, 3) for x in (-150, -66, 30, 114)]; shape(c, box(-190, -40, 380, 40), "#d9d9d9"); text(c, "BANK", 0, -244, 160, 60, 36)


@bit
def charity(c, i, p): shape(c, box(-110, -220, 220, 220), "#ffd6df"); shape(c, box(-40, -234, 80, 16), INK); text(c, "CHARITY", 0, -60, 206, 60, 38); q = cast.curve([(0, -96), (0, -96), (-52, -140), (-44, -184), (-12, -182), (0, -164), (0, -164), (12, -182), (44, -184), (52, -140)], True); shape(c, q, RED, 5)


@bit
def chair(c, i, p):
    for x in (-96, 80): shape(c, box(x, -130, 18, 130), "#b87d45", 5)
    shape(c, box(-104, -156, 208, 28), "#b87d45", 5); [shape(c, box(x, -360, 18, 204), "#b87d45", 5) for x in (-104, 86)]; shape(c, box(-104, -360, 208, 36), "#b87d45", 5); shape(c, box(-88, -280, 176, 26), "#b87d45", 5)


@bit
def outside(c, i, p):
    """All of it. Origin is the horizon's middle, 1920 wide."""
    c.drawRect(rect(-960, 0, 1920, 400), fill("#8fd07a")); line(c, (-970, 0), (-400, -8), (300, 5), (970, -3), w=6, smooth=True); shape(c, oval(700, -470, 84, 84), "#ffe23d")
    for k in range(10): a = k * math.pi / 5; line(c, (700 + 104 * math.cos(a), -470 + 104 * math.sin(a)), (700 + 150 * math.cos(a), -470 + 150 * math.sin(a)), seed=k)
    for x, k in ((-800, 1), (440, .8), (850, 1.15)): shape(c, box(x - 18 * k, -150 * k, 36 * k, 160 * k), "#a5692f"); shape(c, cast.curve([(x, -380 * k), (x + 90 * k, -330 * k), (x + 110 * k, -220 * k), (x + 40 * k, -140 * k), (x - 60 * k, -144 * k), (x - 112 * k, -230 * k), (x - 84 * k, -330 * k)], True), "#3da64a")


@bit
def receipt(c, i, p):
    q = [(-150, -470), (150, -470), (150, 0)] + [(150 - 25 * (k + 1), 0 if k % 2 else -20) for k in range(12)]; shape(c, poly(*q)); text(c, "RECEIPT", 0, -420, 280, 70, 50)
    for k, (a, b) in enumerate(i.get("rows", (("plans", "0"), ("runs", "1")))): y = -320 + k * 80; D.draw_text(c, a, -126, y - 35, 180, 70, FONT, 40, INK); D.draw_text(c, b, 46, y - 35, 80, 70, FONT, 40, INK, align="right")
    c.drawLine(-126, -196, 126, -196, pen(4)); text(c, "PAID" if not i.get("t") else i["t"], 0, -140, 280, 90, 66, RED)


@bit
def fridge(c, i, p):
    """Open. It is midnight."""
    shape(c, box(-170, -620, 340, 620), "#fff7c9"); shape(c, poly((-170, -620), (-330, -660), (-330, 40), (-170, 0)), "#e8eef2"); [line(c, (-168, y), (168, y), seed=k) for k, y in enumerate((-460, -310, -160))]
    shape(c, box(-130, -560, 50, 100), "#ffffff"); shape(c, box(-60, -540, 60, 80), "#f2c21b"); shape(c, poly((30, -460), (150, -460), (150, -500), (30, -530)), "#ffb347"); shape(c, box(-140, -390, 110, 80), RED); shape(c, oval(70, -350, 60, 38), "#7ac15a"); shape(c, box(-120, -270, 60, 110), "#6fb7e9"); shape(c, box(-30, -240, 150, 80), "#f7b6cc")
    c.drawLine(-312, -380, -312, -240, pen(12))


@bit
def fork(c, i, p): line(c, (0, 0), (0, -260), w=14); line(c, (-36, -350), (-32, -270), (0, -250), (32, -270), (36, -350), w=10, smooth=True); line(c, (0, -350), (0, -250), w=10)


# ---------- one drawn joke each, for chapter openers and wherever else ----------
@bit
def goat(c, i, p):
    """Facing right, 900 tall to the tips of the horns. "bust": no legs, for windows and seats. Its nose is at (440, -500)."""
    w = 14
    if not i.get("bust"):
        for x in (-250, -150, 40, 130): shape(c, box(x, -200, 50, 200), "#ffffff", w, 3); c.drawRect(rect(x, -34, 50, 34), fill(INK))
        shape(c, cast.curve([(-290, -390), (-370, -470), (-350, -350), (-280, -330)], True), "#ffffff", w)
        shape(c, cast.curve([(-300, -400), (-170, -430), (0, -420), (170, -430), (240, -300), (180, -180), (20, -160), (-180, -160), (-300, -210)], True), "#ffffff", w)
    else: shape(c, cast.curve([(-120, 0), (-90, -230), (0, -420), (240, -420), (270, -220), (300, 0), (300, 60), (90, 90), (-120, 60)], True), "#ffffff", w)
    c.drawPath(poly((60, -600), (262, -470), (225, -250), (20, -330)), fill("#ffffff")); c.drawPath(cast.curve([(66, -590), (40, -500), (-10, -416)]), pen(w, wob=0)); c.drawPath(cast.curve([(268, -420), (262, -350), (236, -300)]), pen(w, wob=0))
    shape(c, poly((278, -440), (372, -424), (350, -330), (330, -258), (306, -330)), "#d8d8d8", 11)   # the beard
    for a, b in ((0, "#c9a36a"), (74, "#c9a36a")): shape(c, cast.curve([(92 + a, -660), (92 + a, -660), (70 + a, -790), (-40 + a, -880), (-40 + a, -880), (100 + a, -870), (160 + a, -770), (168 + a, -670), (168 + a, -670)], True), b, w); [c.drawLine(68 + a + k * 6, -812 + k * 42, 128 + a + k * 10, -838 + k * 42, pen(8, wob=0)) for k in range(3)]
    shape(c, cast.curve([(60, -600), (100, -680), (200, -700), (280, -670), (330, -600), (420, -560), (452, -500), (420, -440), (340, -420), (240, -424), (130, -470), (70, -530)], True), "#ffffff", w)
    shape(c, cast.curve([(96, -590), (0, -640), (-110, -600), (-60, -540), (60, -530)], True), "#f3b9c4", w)   # an ear
    shape(c, oval(238, -590, 46, 40), "#ffe36a", 11); c.drawRect(rect(212, -600, 54, 20), fill(INK)); c.drawPath(cast.curve([(184, -622), (240, -626), (290, -606)]), pen(15, wob=0))   # the look
    c.drawOval(rect(404, -528, 18, 24), fill(INK)); c.drawPath(cast.curve([(440, -472), (380, -462), (320, -486)]), pen(11, wob=0))


@bit
def bus(c, i, p):
    """The number 9, side on, 1560 long, going right. "in": who is at a window: {"wojak" or "d", win: 0, 1 or 2 (the driver), at, until, k, dx, dy, flip}. "open": the beat its door opens."""
    from . import classic as C
    col = i.get("color", "#e23b32"); shape(c, poly((-770, -70), (-776, -620), (-740, -660), (690, -664), (752, -620), (786, -300), (790, -70)), col, 14)
    for k, (x, w) in enumerate(((-720, 470), (-210, 400), (460, 270))):
        b = rect(x, -590, w, 320); c.drawRect(b, fill("#d9effa")); c.save(); c.clipRect(b)
        for q in i.get("in", []):
            if q["win"] != k or not p(q.get("at", 0)) or "until" in q and p(q["until"]): continue
            c.save(); c.translate(x + w / 2 + q.get("dx", 0), -262 + q.get("dy", 0))
            if "wojak" in q: C.wojak(c, C.who(q["wojak"], p), 0, 0, q.get("h", 300), bool(q.get("flip")))
            else: z = q.get("k", .5); c.scale(-z if q.get("flip") else z, z); BITS[q["d"]](c, q, p)
            c.restore()
        c.restore(); shape(c, box(x, -590, w, 320), None, 13, k)
    op = "open" in i and p(i["open"]); shape(c, box(230, -590, 190, 500), INK if op else "#d9effa", 13); op or c.drawLine(325, -588, 325, -92, pen(11, wob=0))
    c.drawLine(-764, -220, 216, -220, pen(12, "#ffffff", 0)); shape(c, box(-320, -194, 380, 92), "#ffffff", 9); text(c, i.get("sign", "9 to town"), -130, -148, 360, 84, 60)
    for x in (-540, 580): c.drawCircle(x, -70, 88, fill(INK)); c.drawCircle(x, -70, 38, fill("#cfcfcf"))
    shape(c, oval(768, -160, 20, 30), "#ffe36a", 9)


@bit
def post(c, i, p):
    """A sign on a pole, 560 high. "flowers": how you can tell it is a garden centre."""
    shape(c, box(-13, -400, 26, 400), "#cfcfcf", 9); w = i.get("w", 340); shape(c, box(-w / 2, -560, w, 180), i.get("color", "#ffffff"), 11); text(c, i["t"], 0, -470, w - 24, 160, i.get("size", 66), i.get("ink", INK), 1.04)
    for k, (x, col) in enumerate(((-130, RED), (-70, "#ffd93b"), (76, "#ef7fb0"), (136, RED)) if i.get("flowers") else ()):
        h = 120 + 26 * (k % 2); line(c, (x, 0), (x + 6, -h), w=9, color="#2f9a45"); [shape(c, oval(x + 6 + 24 * math.cos(a), -h + 24 * math.sin(a), 18, 18), col, 5) for a in (0, 1.26, 2.5, 3.8, 5)]; c.drawCircle(x + 6, -h, 13, fill("#ffffff"))


@bit
def bell(c, i, p):
    """The button on its yellow pole. "at2": pressed."""
    shape(c, box(-22, -900, 44, 900), "#f2c21b", 11); shape(c, box(-74, -620, 148, 240), "#3a6fb5", 12); on = "press" in i and p(i["press"]); shape(c, oval(0, -500, 52, 52), "#ff6a5e" if on else RED, 11); text(c, "STOP", 0, -412, 140, 50, 36, "#ffffff")
    if on: [c.drawLine(112 * math.cos(a) + 20, -500 + 112 * math.sin(a), 180 * math.cos(a) + 20, -500 + 180 * math.sin(a), pen(12, RED, 1)) for a in (-1.1, -.55, 0, .55, 1.1)]


@bit
def flipchart(c, i, p):
    line(c, (-150, -200), (-210, 0), w=14); line(c, (150, -200), (210, 0), w=14); shape(c, box(-300, -620, 600, 430), "#ffffff", 12); c.drawRect(rect(-300, -628, 600, 26), fill(INK)); text(c, i["t"], 0, -400, 540, 360, i.get("size", 96), lead=1.1)


@bit
def tap(c, i, p):
    """A tap, a drip and a bucket that gave up a while ago."""
    shape(c, cast.curve([(-250, -700), (-250, -700), (40, -700), (110, -640), (110, -540), (110, -540), (30, -540), (30, -540), (20, -600), (-20, -616), (-250, -616), (-250, -616)], True), "#cfcfcf", 11); shape(c, box(-90, -760, 44, 60), "#cfcfcf", 10); shape(c, box(-160, -800, 184, 44), "#cfcfcf", 10); c.drawRect(rect(-276, -730, 30, 144), fill(INK))
    for y, z in ((-470, 1), (-370, .8)): shape(c, cast.curve([(70, y - 42 * z), (70, y - 42 * z), (96, y + 6), (70, y + 30 * z), (44, y + 6)], True), "#4aa3e8", 8)
    shape(c, cast.curve([(-230, 0), (-160, -34), (300, -34), (380, 0), (300, 26), (-160, 26)], True), "#8ccdf2", 8); shape(c, poly((-90, -270), (230, -270), (190, 0), (-50, 0)), "#9aa7b0", 11); shape(c, oval(70, -270, 160, 34), "#4aa3e8", 11)
    if i.get("t"): text(c, i["t"], 70, -110, 260, 110, 58, "#ffffff")


@bit
def plate(c, i, p):
    """Empty."""
    shape(c, oval(0, -190, 210, 190), "#ffffff", 12); shape(c, oval(0, -190, 138, 122), "#f1f1f1", 8); line(c, (-300, 10), (-300, -230), w=20); [line(c, (x, -390), (-300 + (x + 300) * .5, -236), w=11) for x in (-338, -300, -262)]; line(c, (300, 10), (300, -180), w=20); shape(c, cast.curve([(286, -170), (286, -170), (290, -390), (350, -330), (340, -180), (340, -180)], True), "#cfcfcf", 9)


@bit
def queue(c, i, p):
    """Now serving somebody else."""
    shape(c, box(-300, -700, 600, 330), "#222222", 12); text(c, "NOW SERVING", 0, -630, 560, 80, 62, "#ffffff"); text(c, i.get("now", "4"), 0, -490, 500, 220, 190, "#ff4b3e")
    c.save(); c.rotate(-7); shape(c, box(-130, -290, 260, 290), "#fff27a", 11); text(c, "YOU ARE", 0, -240, 230, 60, 44); text(c, i.get("t", "97"), 0, -120, 240, 170, 150); c.restore()


@bit
def table(c, i, p):
    """A restaurant table with a card on it."""
    line(c, (0, -150), (0, 40), w=30); shape(c, box(-330, -200, 660, 60), "#d9a066", 12); shape(c, poly((-250, -470), (250, -470), (280, -200), (-280, -200)), "#ffffff", 12); text(c, i.get("t", "RESERVED"), 0, -330, 470, 220, i.get("size", 92), i.get("color", INK), 1.05)


@bit
def tv(c, i, p):
    shape(c, box(-60, -110, 120, 80), "#444444", 10); shape(c, box(-170, -40, 340, 40), "#444444", 10); shape(c, box(-420, -620, 840, 520), "#222222", 12); shape(c, box(-384, -586, 768, 452), i.get("color", "#ffffff"), 8); text(c, i["t"], 0, -390, 700, 300, i.get("size", 92))
    if i.get("button"): shape(c, box(-120, -240, 240, 84), RED, 8); text(c, i["button"], 0, -198, 220, 80, 56, "#ffffff")


@bit
def dayoff(c, i, p):
    """A tear-off calendar, and yesterday on the floor."""
    shape(c, box(-230, -660, 460, 480), "#ffffff", 12); c.drawRect(rect(-224, -654, 448, 120), fill(RED)); text(c, i.get("top", "TODAY"), 0, -594, 430, 100, 70, "#ffffff"); text(c, i["t"], 0, -350, 420, 260, 104); [c.drawCircle(x, -664, 15, fill(INK)) for x in (-120, 120)]
    shape(c, cast.curve([(120, -10), (90, -90), (170, -130), (250, -120), (330, -150), (400, -70), (370, 0), (250, 12)], True), "#ffffff", 11)
    c.save(); c.translate(250, -66); c.rotate(-12); text(c, i.get("old", "MON"), 0, 0, 170, 70, 56, "#8a8a8a"); c.restore()


@bit
def dishes(c, i, p):
    """One tower. "lean": how worried to be."""
    cols = ("#ffffff", "#bfe0f7", "#ffffff", "#ffe9a8"); n = i.get("n", 13)
    for k in range(n):
        x = i.get("lean", 60) * math.sin(k * .55) * (k / n) ** .7; w = 190 - 26 * ((k * 7) % 4); shape(c, cast.curve([(x - w, -42 * k - 40), (x - w, -42 * k - 40), (x + w, -42 * k - 40), (x + w, -42 * k - 40), (x + w * .5, -42 * k - 2), (x - w * .5, -42 * k - 2)], True), cols[k % 4], 9, k)
    x, y = i.get("lean", 60) * math.sin(n * .55), -42 * n; shape(c, poly((x - 56, y - 150), (x + 56, y - 150), (x + 42, y - 4), (x - 42, y - 4)), "#ffffff", 9); line(c, (x - 48, y - 80), (x + 48, y - 80), w=6)


@bit
def megaphone(c, i, p):
    c.rotate(-12); shape(c, poly((-190, -250), (150, -400), (150, -40), (-190, -170)), "#e23b32", 12); shape(c, oval(150, -220, 46, 182), "#ffffff", 12); shape(c, box(-250, -256, 70, 92), "#444444", 10); shape(c, poly((-120, -150), (-50, -124), (-70, 10), (-140, 10)), "#444444", 10); [line(c, a, b, w=13, color=INK) for a, b in (((240, -330), (330, -390)), ((256, -220), (370, -220)), ((240, -110), (330, -50)))]


@bit
def letter(c, i, p):
    """An envelope. Nobody knows where it is going."""
    c.rotate(-4); shape(c, box(-360, -460, 720, 460), "#fff6df", 12); shape(c, box(220, -430, 110, 130), "#8ccdf2", 8); text(c, ":)", 275, -365, 90, 90, 60); D.draw_text(c, i.get("t", "TO:"), -320, -410, 500, 380, FONT, 74, INK, lead=1.4)


@bit
def calculator(c, i, p):
    shape(c, box(-210, -640, 420, 640), "#444444", 12); shape(c, box(-170, -600, 340, 150), "#cfe6c4", 9); D.draw_text(c, i.get("t", "1"), -160, -596, 316, 142, FONT, 120, INK, align="right")
    for k in range(12): shape(c, box(-170 + k % 3 * 122, -410 + k // 3 * 98, 96, 76), RED if k == 2 else "#ffffff", 7, k)


@bit
def nessie(c, i, p):
    """A blurry photograph would be more convincing."""
    g = "#5fae6b"; [shape(c, cast.curve([(x - r, 0), (x - r * .8, -r), (x, -r * 1.5), (x + r * .8, -r), (x + r, 0)], True), g, 12) for x, r in ((-300, 66), (-130, 92))]
    shape(c, cast.curve([(10, 0), (40, -200), (60, -400), (120, -480), (220, -480), (300, -430), (290, -380), (200, -380), (160, -340), (170, -180), (190, 0)], True), g, 12); c.drawCircle(170, -436, 13, fill(INK)); c.drawPath(cast.curve([(296, -402), (250, -398), (220, -412)]), pen(8, wob=0))
    c.drawRect(rect(-460, -8, 900, 90), fill("#8ccdf2")); c.drawPath(cast.curve([(-460 + k * 60, -8 + 14 * (k % 2)) for k in range(16)]), pen(11, wob=0))
    if i.get("t"): shape(c, box(-420, -430, 300, 150), "#ffffff", 10); line(c, (-270, -280), (-280, -170), w=12); text(c, i["t"], -270, -355, 280, 130, 60)


@bit
def cone(c, i, p):
    """An ice cream, landed."""
    shape(c, cast.curve([(-300, 0), (-250, -50), (-120, -40), (0, -70), (150, -44), (270, -40), (310, 0), (150, 26), (-150, 24)], True), "#f7b6cc", 11); shape(c, cast.curve([(-130, -40), (-130, -170), (0, -230), (130, -170), (130, -40), (0, -10)], True), "#f7b6cc", 12); q = poly((-112, -180), (112, -180), (24, -520), (-4, -520)); shape(c, q, "#e0a85c", 12); c.save(); c.clipPath(q)
    for k in range(-5, 6): c.drawLine(k * 50, -170, k * 50 + 170, -520, pen(6, "#8a5a1e", 0)); c.drawLine(k * 50, -170, k * 50 - 170, -520, pen(6, "#8a5a1e", 0))
    c.restore()


@bit
def clock(c, i, p):
    """ "time": [h, m]."""
    shape(c, oval(0, -260, 260, 260), "#ffffff", 16); h, m = i.get("time", (11, 59))
    for k in range(12): a = k * math.pi / 6; c.drawLine(214 * math.cos(a), -260 + 214 * math.sin(a), 238 * math.cos(a), -260 + 238 * math.sin(a), pen(12, wob=0))
    for a, n, w in (((h + m / 60) * math.pi / 6, 120, 20), (m * math.pi / 30, 190, 13)): c.drawLine(0, -260, n * math.sin(a), -260 - n * math.cos(a), pen(w, wob=0))
    c.drawCircle(0, -260, 17, fill(RED))


@bit
def surrender(c, i, p):
    """A white flag on a pole 1100 high. "up": how far it has got, 0 to 1."""
    shape(c, box(-14, -1100, 28, 1100), "#cfcfcf", 11); shape(c, oval(0, -1112, 26, 26), "#f2c21b", 10); y = -330 - 750 * i.get("up", 1)
    shape(c, cast.curve([(14, y), (14, y), (150, y - 26), (290, y + 20), (430, y - 14), (430, y - 14), (420, y + 270), (420, y + 270), (290, y + 300), (150, y + 262), (14, y + 290), (14, y + 290)], True), "#ffffff", 13)


@bit
def pot(c, i, p):
    for x in (-1, 1): shape(c, oval(x * 310, -290, 50, 34), "#444444", 11)
    shape(c, box(-290, -400, 580, 400), "#e23b32", 13); shape(c, box(-320, -440, 640, 60), "#cfcfcf", 13); text(c, i.get("t", "SOUP"), 0, -190, 520, 200, 150, "#ffffff")


# ---------- 004: the chair, and what it has seen ----------
@bit
def page(c, i, p): c.drawRect(rect(-3000, -3000, 6000, 6000), fill(i.get("color", "#ffffff")))   # start again on a clean sheet


@bit
def thing(c, i, p):
    """Anything stage.py can put in a room ("what"), or with "art" a grid drawing, wherever a doodle can go."""
    from . import classic as C, flat as F
    g = F.Canvas(c); o = C.old()
    if "art" in i: fn, w, h = o.grid.ART[i["art"]]; g.tint = i.get("tint", C.ART.get(i["art"])); c.translate(-w / 2, -h); fn(g, "classic", None)
    else: g.tint = i.get("tint", C.TINT.get(i["what"])); o.stage.THINGS[i["what"]](g, i, p.now, p.at, "classic")


@bit
def seat(c, i, p):
    """The chair. "eyes": where it is looking, [x, y] from -1 to 1. "blink": a beat. "hit": the beat somebody walks into it."""
    q = p.t(i["hit"]) if "hit" in i and p(i["hit"]) else 9
    if q < .22: c.rotate(5 * (1 - q / .22))
    w = 9; col = "#d9a066"; [shape(c, box(*b), col, w, k + 1) for k, b in enumerate(((-120, -180, 26, 180), (94, -180, 26, 180), (-132, -440, 28, 264), (104, -440, 28, 264), (-106, -432, 212, 96), (-106, -300, 212, 36), (-146, -200, 292, 42)))]
    if "eyes" in i:
        x, y = i["eyes"]; shut = "blink" in i and p(i["blink"]) and p.t(i["blink"]) < .16
        for s in (-46, 46):
            if shut: line(c, (s - 24, -384), (s + 24, -384), w=8); continue
            shape(c, oval(s, -384, 31, 27), "#ffffff", 7); c.drawCircle(s + 15 * x, -384 + 11 * y, 12, fill(INK))
            c.save(); c.clipPath(oval(s, -384, 31, 27)); c.drawRect(rect(s - 40, -420, 80, 27 + i.get("lid", 0)), fill(col)); c.restore(); c.drawLine(s - 29, -393 + i.get("lid", 0), s + 29, -393 + i.get("lid", 0), pen(8, wob=0))
    if q < .5: [c.drawLine(-170 - a, -300 + b, -210 - 2 * a, -320 + 1.7 * b, pen(12, RED, 1)) for a, b in ((0, -80), (24, 0), (0, 80))]


@bit
def note(c, i, p):
    """A sticky note."""
    c.rotate(i.get("rot2", 4)); shape(c, box(-80, -70, 160, 140), i.get("color", "#fff27a"), 8); text(c, i["t"], 0, 0, 144, 124, i.get("size", 44), lead=1.05)


@bit
def knock(c, i, p):
    """A front door, shut, with somebody's feet under it. "num"."""
    shape(c, box(-190, -760, 380, 760), "#b87d45", 11); [shape(c, box(-120, y, 240, h), None, 7, k) for k, (y, h) in enumerate(((-640, 200), (-330, 220)))]; c.drawCircle(150, -390, 17, fill("#f2c21b")); c.drawCircle(150, -390, 17, pen(7, wob=0)); i.get("num") and text(c, i["num"], 0, -690, 120, 80, 72)
    if i.get("feet"): c.drawRect(rect(-186, -30, 372, 30), fill("#ffe99a")); [c.drawRoundRect(rect(x, -30, 74, 30), 12, 12, fill(INK)) for x in (-96, 14)]; c.drawLine(-186, -31, 186, -31, pen(7, wob=0))
    c.drawLine(-300, 0, 300, 0, pen(9))


@bit
def menu(c, i, p):
    shape(c, box(-250, -700, 500, 700), "#7d2b2b", 12); shape(c, box(-210, -660, 420, 620), "#fff6df", 8); text(c, "MENU", 0, -590, 380, 110, 92)
    for k, q in enumerate(i.get("rows", ())): text(c, q, 0, -455 + k * 110, 390, 100, 58)


@bit
def snail(c, i, p):
    """Slow news. Facing left."""
    shape(c, cast.curve([(-300, 0), (-330, -60), (-330, -190), (-270, -230), (-210, -190), (-190, -90), (-60, -70), (160, -70), (330, 0), (330, 0)], True), "#f3cf9b", 12); shape(c, oval(60, -190, 176, 168), "#c86f3c", 12)
    c.drawPath(cast.curve([(60 + r * math.cos(a), -190 + r * math.sin(a)) for a, r in ((k * .55, 142 - k * 6.4) for k in range(22))]), pen(11, wob=0))
    for x, d in ((-300, -26), (-236, 20)): line(c, (x, -214), (x + d, -320), w=11); shape(c, oval(x + d, -338, 25, 25), "#ffffff", 8); c.drawCircle(x + d - 8, -338, 9, fill(INK))
    c.drawPath(cast.curve([(-316, -120), (-290, -98), (-254, -104)]), pen(9, wob=0))


@bit
def spoon(c, i, p):
    """Upright, 500 high. "clang": it is making a noise."""
    shape(c, cast.curve([(-15, -14), (-11, -300), (11, -300), (15, -14), (0, 4)], True), i.get("color", "#cfd6da"), 11); shape(c, cast.curve([(-18, -290), (-68, -370), (-64, -470), (0, -515), (64, -470), (68, -370), (18, -290)], True), i.get("color", "#cfd6da"), 11); c.drawPath(cast.curve([(-36, -380), (-34, -440), (-6, -476)]), pen(8, "#ffffff", 0))
    if i.get("clang"): [c.drawLine(120 * math.cos(a), -390 + 120 * math.sin(a), 190 * math.cos(a), -390 + 190 * math.sin(a), pen(14, RED, 1)) for a in (k * math.pi / 4 for k in range(8)) if abs(math.sin(a) - 1) > .1]


@bit
def pancakes(c, i, p):
    """ "n" of them. "from"/"to": the beats it grows between, from one."""
    n = i.get("n", 10)
    if "from" in i: n = 1 + int((n - 1) * p.u(i["from"], i["to"]) + .01)
    shape(c, oval(0, -14, 330, 34), "#ffffff", 11)
    for k in range(n): x = 13 * math.sin(k * 2.3); y = -50 - k * 50; q = cast.curve([(x - 230, y), (x - 210, y - 34), (x, y - 46), (x + 210, y - 34), (x + 230, y), (x + 200, y + 26), (x, y + 38), (x - 200, y + 26)], True); shape(c, q, "#eeb356", 11, k); c.drawPath(cast.curve([(x - 226, y - 4), (x, y + 14), (x + 226, y - 4)]), pen(6, "#a8641c", 0))
    y = -50 - (n - 1) * 50; shape(c, box(-34, y - 78, 68, 44), "#ffe36a", 9)


@bit
def tick_list(c, i, p):
    """A child's plan, in crayon, on squared paper. "rows": [[text, at], ...]"""
    c.rotate(-3); shape(c, box(-330, -700, 660, 700), "#fffdf0", 11); [c.drawLine(-324, y, 324, y, pen(3, "#b9d8ee", 0)) for y in range(-590, -20, 62)]; c.drawLine(-250, -694, -250, -6, pen(3, "#f0a0a0", 0)); D.draw_text(c, i.get("t", "MY PLAN"), -220, -690, 520, 110, FONT, 76, "#e8472f")
    for k, (q, a) in enumerate(i["rows"]):
        if p(a): c.save(); c.translate(-220, -540 + k * 156); c.rotate((-2, 1.5, -1)[k % 3]); D.draw_text(c, q, 0, -40, 530, 130, FONT, 54, ("#2a62c9", "#17a02a", "#a23bc9")[k % 3], lead=1.1); c.restore()


@bit
def ruler(c, i, p):
    """Pencil marks up a door frame. "at4": the one that matters."""
    shape(c, box(-70, -860, 140, 900), "#e9d2b0", 11)
    for k in range(1, 9): w = 66 if k % 2 == 0 else 34; c.drawLine(-66, -k * 100, -66 + w, -k * 100, pen(8, wob=0)); k % 2 == 0 and text(c, str(k // 2 + 1), 36, -k * 100, 60, 60, 44)
    if i.get("mark"): c.drawLine(-190, i["mark"], 70, i["mark"], pen(12, RED, 1))


@bit
def car(c, i, p):
    """Side on, 900 long, going left. "in": who is at a window, as on the bus (win 0 or 1)."""
    from . import classic as C
    col = i.get("color", "#6fb7e9"); shape(c, poly((-450, -60), (-456, -190), (-420, -230), (-270, -250), (-190, -430), (250, -430), (340, -250), (440, -230), (456, -60)), col, 13)
    for k, (x0, x1, q) in enumerate(((-236, 10, ((-236, -250), (-170, -404), (10, -404), (10, -250))), (44, 300, ((44, -250), (44, -404), (234, -404), (306, -250))))):
        b = poly(*q); c.drawPath(b, fill("#e6f4fb")); c.save(); c.clipPath(b)
        for w in i.get("in", []):
            if w["win"] == k and p(w.get("at", 0)): C.wojak(c, C.who(w["wojak"], p), (x0 + x1) / 2 + w.get("dx", 0), -210, w.get("h", 190), bool(w.get("flip", True)))
        c.restore(); c.drawPath(b, pen(11, wob=.4))
    c.drawLine(28, -246, 28, -70, pen(8, wob=0)); c.drawLine(60, -200, 110, -200, pen(11, wob=0)); shape(c, oval(-446, -170, 16, 26), "#ffe36a", 8)
    for x in (-270, 280): c.drawCircle(x, -60, 78, fill(INK)); c.drawCircle(x, -60, 34, fill("#cfcfcf"))
    if i.get("puff"): [shape(c, oval(520 + k * 66, -80 - k * 22, 26 + k * 10, 22 + k * 8), "#ffffff", 7) for k in range(3)]


@bit
def steps(c, i, p):
    """Five stairs going up to the right, and a shoe on them ("on": which)."""
    q = [(-300, 0)]
    for k in range(5): q += [(-300 + 120 * k, -84 * (k + 1)), (-300 + 120 * (k + 1), -84 * (k + 1))]
    shape(c, poly(*q, (300, 0)), "#e4e4e4", 12)
    if "on" in i: k = i["on"]; c.save(); c.translate(-238 + 120 * k, -84 * (k + 1) - 4); c.scale(.32, .32); BITS["shoe"](c, {"color": "#444444"}, p); c.restore()


@bit
def owed(c, i, p):
    """A receipt for being helped once. "rows": [[text, at], ...]; it gets longer."""
    on = [q for q, a in i["rows"] if p(a)]; h = 190 + 96 * len(on); y0 = -i.get("top", 780); q = [(-250, y0), (250, y0), (250, y0 + h)] + [(250 - 50 * (k + 1), y0 + h - (0 if k % 2 else 26)) for k in range(10)]; shape(c, poly(*q), "#ffffff", 11); text(c, i.get("t", "1 FAVOUR"), 0, y0 + 70, 450, 100, 70); c.drawLine(-210, y0 + 132, 210, y0 + 132, pen(5))
    for k, r in enumerate(on): text(c, r, 0, y0 + 190 + 96 * k, 460, 88, 50, RED if k == len(on) - 1 and len(on) == len(i["rows"]) else INK)


@bit
def cloth(c, i, p):
    """A checked one."""
    q = poly((-130, 0), (-150, -96), (-60, -120), (40, -100), (150, -124), (130, -10), (30, 14), (-40, -6)); shape(c, q, "#ffffff", 10); c.save(); c.clipPath(q)
    for k in range(-4, 5): c.drawLine(k * 44, -140, k * 44 + 8, 30, pen(13, "#e2564c", 0)); c.drawLine(-160, -60 + k * 36, 160, -66 + k * 36, pen(9, "#e2564c", 0))
    c.restore(); c.drawPath(q, pen(10))


# ---------- 005: lost property ----------
def _tag(c, t, x, y, w=250, h=130, rot=8, size=48):
    c.save(); c.translate(x, y); c.rotate(rot); shape(c, poly((-w / 2 + 34, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2 + 34, h / 2), (-w / 2, 0)), "#fff6df", 9); c.drawCircle(-w / 2 + 32, 0, 9, fill(INK)); text(c, t, 18, 0, w - 70, h - 16, size, lead=1.05); c.restore()


@bit
def tag(c, i, p): _tag(c, i["t"], 0, 0, i.get("w", 420), i.get("h", 200), i.get("tilt", -4), i.get("size", 64))


@bit
def banana(c, i, p):
    """900 long, lying on its back. "tag": what the label says. "eyes": it looks back."""
    q = skia.Path(); q.moveTo(-420, -420); q.cubicTo(-400, -90, -60, 60, 330, -90); q.lineTo(410, -170); q.lineTo(376, -226); q.cubicTo(120, -160, -170, -190, -300, -440); q.lineTo(-312, -530); q.lineTo(-400, -524); q.close(); shape(c, q, "#ffd93b", 15)
    c.drawPath(cast.curve([(-372, -420), (-270, -220), (-60, -100), (160, -90), (350, -132)]), pen(9, "#b98a12", 0)); c.drawPath(poly((330, -90), (410, -170), (376, -226), (322, -206)), fill(INK)); c.drawPath(poly((-312, -530), (-400, -524), (-404, -478), (-308, -484)), fill("#5b4a12"))
    for x, y in ((-230, -300), (-60, -170), (120, -150)): c.drawOval(rect(x, y, 34, 14), fill("#8a6a12"))
    if i.get("tag"): c.drawPath(cast.curve([(-356, -470), (-250, -560), (-120, -500)]), pen(7, wob=0)); _tag(c, i["tag"], 50, -470, i.get("tw", 370), 170, 6, i.get("size", 76))


@bit
def racks(c, i, p):
    """The wall of the lost property office, 1920 wide, its floor at 0: boxes, each with a tag. "skip": empty places. "hot": {n: colour}"""
    for r in range(3):
        y = -170 - r * 250
        for k in range(8):
            n = r * 8 + k; x = -840 + k * 240 + 14 * math.sin(n * 3)
            if n in i.get("skip", ()): continue
            w, h = 150 + 30 * math.sin(n * 1.9), 118 + 34 * math.cos(n * 2.7); shape(c, box(x - w / 2, y - h, w, h), ("#c89a63", "#d9b98c", "#b98a56")[n % 3], 6, n); c.drawLine(x, y - h, x, y, pen(5, "#8a5a2c", 0)); shape(c, box(x - 34, y - h * .58, 68, 42), "#fff6df", 4, n)
        c.drawRect(rect(-970, y, 1940, 26), fill("#9c6a38")); [c.drawLine(-970, q, 970, q, pen(6)) for q in (y, y + 26)]


@bit
def sign(c, i, p):
    """Hangs from the bar on two strings."""
    w = i.get("w", 760); [c.drawLine(x, -260, x, -60, pen(7)) for x in (-w * .36, w * .36)]; shape(c, box(-w / 2, -80, w, 150), i.get("color", "#fff6df"), 12); text(c, i.get("t", "LOST PROPERTY"), 0, -6, w - 40, 130, i.get("size", 84))


@bit
def desk(c, i, p):
    """The counter, 1920 wide unless "w", its top at 0. "open": you can see underneath."""
    w = i.get("w", 1960); shape(c, box(-w / 2, 0, w, i.get("h", 600)), "#c98f55", 11); shape(c, box(-w / 2 - 20, -20, w + 40, 48), "#d9a066", 11)
    if i.get("open"): x, ww = i["open"]; shape(c, box(x - ww / 2, 70, ww, 520), "#5b3a1c", 11)


@bit
def service(c, i, p):
    """The brass bell on the counter. "dings": how many times. "broken": it was a long week."""
    if i.get("broken"):
        c.save(); c.translate(150, -60); c.rotate(38); c.drawPath(_dome(), fill("#f2c21b")); c.drawPath(_dome(), pen(12)); c.restore(); shape(c, box(-250, -44, 300, 44), "#5a5a5a", 11); c.drawPath(cast.curve([(-100 + 34 * (-1) ** k, -44 - k * 26) for k in range(10)]), pen(11, "#555555", 0)); shape(c, oval(-66, -300, 30, 24), "#f2c21b", 9); return
    shape(c, box(-210, -44, 420, 44), "#5a5a5a", 11); c.save(); c.translate(0, -44); c.drawPath(_dome(), fill("#f2c21b")); c.drawPath(_dome(), pen(12)); c.drawPath(cast.curve([(-120, -50), (-96, -110), (-50, -146)]), pen(9, "#ffffff", 0)); c.restore(); shape(c, oval(0, -232, 30, 24), "#f2c21b", 9)
    for k, (x, y, r) in enumerate(((-250, -330, -14), (30, -450, 4), (290, -330, 13), (-330, -500, -8), (330, -520, 9), (-60, -620, -5))[:i.get("dings", 0)]): c.save(); c.translate(x, y); c.rotate(r); text(c, "DING", 0, 0, 320, 120, 90, RED); c.restore()


def _dome(): q = skia.Path(); q.moveTo(-170, 0); q.cubicTo(-170, -230, 170, -230, 170, 0); q.close(); return q


@bit
def umbrella(c, i, p):
    c.drawPath(cast.curve([(0, -420), (0, -60), (0, -60), (30, -10), (76, -14), (90, -60)]), pen(18, wob=0)); q = skia.Path(); q.moveTo(-260, -330); q.cubicTo(-220, -620, 220, -620, 260, -330); q.quadTo(195, -390, 130, -330); q.quadTo(65, -390, 0, -330); q.quadTo(-65, -390, -130, -330); q.quadTo(-195, -390, -260, -330); q.close(); shape(c, q, i.get("color", "#a77bd1"), 12); [c.drawPath(cast.curve([(x, -332), (x * .7, -480), (0, -548)]), pen(8, wob=0)) for x in (-130, 130)]


@bit
def carton(c, i, p):
    """A cardboard box, open at the top: put somebody behind it. "t": what is written on the front."""
    w, h = i.get("w", 640), i.get("h", 330); shape(c, box(-w / 2, -h, w, h), "#c89a63", 12); shape(c, poly((-w / 2, -h), (-w / 2 - 100, -h + 90), (-w / 2 - 70, -h + 110), (-w / 2, -h + 34)), "#b98a56", 10); shape(c, poly((w / 2, -h), (w / 2 + 100, -h + 90), (w / 2 + 70, -h + 110), (w / 2, -h + 34)), "#b98a56", 10); i.get("t") and text(c, i["t"], 0, -h * .48, w - 50, h - 60, i.get("size", 84), lead=1.08)


@bit
def confetti(c, i, p):
    cols = ("#e23b32", "#ffd93b", "#4aa3e8", "#3da64a", "#f08ab4")
    for k in range(i.get("n", 46)): c.save(); c.translate((k * 367) % 1800 - 900, (k * 211 + int(p.now * 8) * 34 * (1 + k % 3)) % 860 - 430); c.rotate(k * 47 + int(p.now * 8) * 24); c.drawRect(rect(-17, -9, 34, 18), fill(cols[k % 5])); c.restore()


@bit
def plank(c, i, p):
    """A whole door, being taken somewhere. Nobody is asking."""
    c.rotate(i.get("lean", 3)); shape(c, box(-190, -760, 380, 800), "#5fa36a", 13); [shape(c, box(x, y, 130, h), None, 8, k) for k, (x, y, h) in enumerate(((-155, -700, 270), (25, -700, 270), (-155, -370, 330), (25, -370, 330)))]; shape(c, oval(146, -392, 22, 22), "#f2c21b", 9)


@bit
def grip(c, i, p):
    """Four fingers round the edge of something."""
    for k in range(4): shape(c, box(-52, -k * 40, 104, 40), "#ffffff", 8, k); c.drawPath(oval(48, -k * 40 + 20, 16, 19), fill("#ffffff")); c.drawPath(cast.curve([(44, -k * 40 + 2), (66, -k * 40 + 20), (44, -k * 40 + 38)]), pen(8, wob=0))


@bit
def standinglamp(c, i, p):
    """Bought in a panic. 760 high."""
    shape(c, oval(0, -8, 110, 26), "#444444", 10); shape(c, box(-11, -560, 22, 552), "#444444", 8); shape(c, poly((-96, -760), (96, -760), (170, -520), (-170, -520)), "#ffd93b", 12); c.drawLine(80, -520, 80, -430, pen(6, wob=0)); c.drawCircle(80, -424, 10, fill(INK))
    if i.get("tag"): _tag(c, i["tag"], 180, -400, 200, 110, 10, 48)


@bit
def shop(c, i, p):
    shape(c, box(-420, -700, 840, 700), "#ffffff", 13); shape(c, box(-440, -760, 880, 150), i.get("color", "#2a62c9"), 13); text(c, i.get("t", "LAMPS"), 0, -686, 800, 130, 104, "#ffffff"); shape(c, box(-370, -540, 430, 420), "#e6f4fb", 11); shape(c, box(130, -540, 230, 540), "#b87d45", 11); c.drawCircle(160, -260, 13, fill(INK))
    for x, k in ((-280, .42), (-155, .5), (-30, .42)): c.save(); c.translate(x, -126); c.scale(k, k); BITS["standinglamp"](c, {}, p); c.restore()


@bit
def brain(c, i, p):
    """Yours, at midnight. It has had an idea."""
    q = cast.curve([(-230, -160), (-260, -250), (-210, -330), (-130, -350), (-60, -410), (40, -400), (110, -370), (200, -340), (250, -250), (230, -160), (160, -110), (60, -90), (-60, -96), (-160, -100)], True); shape(c, q, "#f7a8bd", 13)
    for a in ([(-150, -340), (-130, -290), (-170, -260), (-140, -230)], [(20, -396), (0, -340), (50, -320), (30, -290)], [(150, -350), (130, -310), (180, -290)], [(-210, -190), (-160, -180), (-140, -150)], [(210, -200), (160, -190), (150, -150)]): c.drawPath(cast.curve(a), pen(9, "#c25a78", 0))
    for x in (-62, 62): shape(c, oval(x, -222, 44, 44), "#ffffff", 10); c.drawCircle(x + 14, -218, 17, fill(INK))
    c.drawPath(cast.curve([(-60, -146), (0, -122), (70, -150)]), pen(10, wob=0)); [line(c, (x, -100), (x + d, -40), (x + d, 0), (x + d + 34, 0), w=11) for x, d in ((-70, -10), (60, 10))]


@bit
def bed(c, i, p):
    """Somebody goes behind it. 1100 wide."""
    shape(c, box(-560, -560, 50, 560), "#9c6a38", 11); shape(c, box(510, -380, 50, 380), "#9c6a38", 11); shape(c, cast.curve([(-510, -60), (-510, -260), (-380, -290), (0, -300), (380, -270), (510, -240), (510, -60)], True), "#4f86c6", 12); [c.drawPath(cast.curve([(x, -270), (x + 30, -180), (x + 6, -90)]), pen(8, wob=0)) for x in (-240, 40, 280)]


@bit
def closet(c, i, p):
    """A cupboard, door ajar, two eyes in the dark. "look": -1 to 1. "say_t": how long it has been."""
    shape(c, box(-260, -760, 520, 760), "#c98f55", 14); c.drawRect(rect(-210, -710, 420, 670), fill(INK)); x = i.get("look", 0) * 14
    for q in (28, 132): c.drawOval(rect(q - 40, -500, 80, 92), fill("#ffffff")); c.drawCircle(q + x, -450, 19, fill(INK))
    shape(c, poly((-210, -710), (-60, -760), (-60, 26), (-210, -40)), "#d9a066", 12); c.drawCircle(-88, -370, 15, fill(INK))


@bit
def weight(c, i, p):
    """The heaviest box in the building. The floor has noticed."""
    shape(c, box(-300, -330, 600, 350), "#c89a63", 13); c.drawRect(rect(-40, -324, 80, 338), fill("#e3c08c")); shape(c, box(-230, -240, 460, 170), "#fff6df", 9); text(c, i.get("t", "haha yeah"), 0, -155, 430, 150, i.get("size", 76))
    for q in ([(-320, 24), (-420, 60), (-470, 40), (-590, 90)], [(320, 24), (400, 70), (480, 44), (600, 80)], [(-120, 28), (-150, 80), (-110, 110)], [(150, 28), (170, 90), (240, 104)]): line(c, *q, w=12)


@bit
def weekend(c, i, p):
    """Sunday, sitting down, about to leave. "slap": both knees. "day": or another one."""
    on = "slap" in i and p(i["slap"]); y = -70 if on else 0
    for s in (-1, 1): line(c, (s * 110, -210), (s * 190, -200), (s * 200, 0), (s * 270, 0), w=20); line(c, (s * 230, -480 + y / 2), (s * 330, -360), (s * 200, -220) if on else (s * 300, -250), w=20)
    shape(c, box(-250, -700 + y, 500, 480), "#ffffff", 14); c.drawRect(rect(-243, -693 + y, 486, 120), fill("#f08a2c")); text(c, i.get("day", "SUNDAY"), 0, -632 + y, 460, 110, 88, "#ffffff"); [c.drawCircle(x, -704 + y, 16, fill(INK)) for x in (-130, 130)]
    for x in (-80, 80): c.drawOval(rect(x - 17, -490 + y, 34, 48), fill(INK)); c.drawLine(x - 40, -520 + y, x + 40, -520 + y, pen(11, wob=0))
    c.drawPath(cast.curve([(-80, -350 + y), (0, -326 + y), (80, -350 + y)]), pen(13, wob=0))
    if on: [c.drawLine(s * 210 + 50 * math.cos(a), -240 + 50 * math.sin(a), s * 210 + 110 * math.cos(a), -240 + 110 * math.sin(a), pen(13, RED, 1)) for s in (-1, 1) for a in ((-1.6, -.9, -.2, .5) if s > 0 else (-1.6, -2.2, -2.9, 2.6))]


@bit
def iron(c, i, p):
    shape(c, box(-300, -20, 600, 34), "#8ec5ea", 11); line(c, (-160, 14), (160, 240), w=14); line(c, (160, 14), (-160, 240), w=14); shape(c, cast.curve([(-130, -24), (-130, -24), (-60, -110), (110, -120), (110, -120), (130, -24), (130, -24)], True), "#cfd6da", 11); c.drawPath(cast.curve([(-30, -112), (-20, -176), (90, -176), (100, -118)]), pen(18, wob=0))


@bit
def onionbag(c, i, p):
    """A net of onions."""
    for x, y in ((-70, -60), (10, -56), (84, -64), (-34, -140), (50, -144), (6, -214)): shape(c, cast.curve([(x, y + 48), (x - 52, y + 10), (x - 34, y - 40), (x, y - 62), (x + 34, y - 40), (x + 52, y + 10)], True), "#c98d55", 8); [line(c, (x, y - 52), (x + d, y - 8), (x, y + 40), w=4, color="#7d4a22", smooth=True) for d in (-30, 0, 30)]; line(c, (x, y - 60), (x + 6, y - 84), w=8, color="#7d4a22")
    q = cast.curve([(-24, -330), (-120, -180), (-150, -60), (-90, 0), (90, 0), (150, -60), (120, -180), (24, -330)], True); c.save(); c.clipPath(q); [(c.drawLine(k * 44, 0, k * 44 + 330, -330, pen(4, RED, 0)), c.drawLine(k * 44, 0, k * 44 - 330, -330, pen(4, RED, 0))) for k in range(-11, 12)]; c.restore(); c.drawPath(q, pen(8, RED, .5)); shape(c, box(-130, -410, 260, 84), "#ffffff", 8); text(c, "ONIONS", 0, -368, 240, 74, 54)


@bit
def checkout(c, i, p):
    """The machine that is never wrong."""
    shape(c, box(-330, -260, 660, 260), "#cfd6da", 13); shape(c, box(-60, -330, 120, 74), "#8a8a8a", 11); shape(c, box(-340, -800, 680, 480), "#444444", 13); shape(c, box(-300, -760, 600, 400), RED, 9); text(c, i.get("t", "UNEXPECTED ITEM"), 0, -560, 560, 340, i.get("size", 92), "#ffffff", 1.1); c.drawLine(0, -800, 0, -900, pen(15)); shape(c, oval(0, -930, 44, 44), "#ff5a4e", 11)
    [c.drawLine(80 * math.cos(a), -930 + 80 * math.sin(a), 130 * math.cos(a), -930 + 130 * math.sin(a), pen(13, RED, 1)) for a in (-2.9, -2.3, -.85, -.25)]


@bit
def notes(c, i, p):
    """Music, bobbing twice a second."""
    for k, (x, y, z) in enumerate(((-170, 0, 1), (0, -90, 1.25), (180, -20, 1))[:i.get("n", 3)]):
        y += 16 * (int(p.now * 2 + k) % 2); c.save(); c.translate(x, y); c.scale(z, z); c.drawOval(rect(-34, -22, 46, 34), fill(i.get("color", INK))); c.drawLine(8, -8, 8, -110, pen(9, i.get("color", INK), 0)); c.drawPath(cast.curve([(8, -110), (46, -90), (48, -52)]), pen(10, i.get("color", INK), 0)); c.restore()


@bit
def machine(c, i, p):
    """An answering machine. 1 new message."""
    shape(c, box(-300, -230, 600, 230), "#444444", 13); shape(c, box(-250, -190, 190, 150), "#222222", 9); text(c, i.get("t", "1"), -155, -116, 170, 140, 120, "#ff4b3e"); [c.drawLine(10 + k * 34, -180, 10 + k * 34, -120, pen(9, "#111111", 0)) for k in range(8)]; [c.drawCircle(40 + k * 80, -70, 24, fill(q)) for k, q in enumerate((RED, "#cfd6da", "#cfd6da"))]


@bit
def show(c, i, p):
    """A television. "in": who lives there: {wojak, x, h, at}. "t"/"button": or a question."""
    shape(c, box(-60, -110, 120, 80), "#444444", 10); shape(c, box(-170, -40, 340, 40), "#444444", 10); shape(c, box(-460, -700, 920, 600), "#222222", 12); b = box(-424, -666, 848, 532); c.drawPath(b, fill(i.get("color", "#d9effa"))); c.save(); c.clipPath(b)
    from . import classic as C
    if i.get("in"): c.drawRect(rect(-430, -230, 860, 110), fill("#8fd07a")); c.drawLine(-430, -230, 430, -230, pen(7))
    for w in i.get("in", []): p(w.get("at", 0)) and (C.wojak(c, w["wojak"], w["x"], -120, w.get("h", 330), bool(w.get("flip"))) if "wojak" in w else (c.save(), c.translate(w["x"], -120), c.scale(w["k"], w["k"]), BITS[w["d"]](c, w, p), c.restore()))
    if i.get("t"): text(c, i["t"], 0, -440, 780, 340, i.get("size", 100))
    if i.get("button"): shape(c, box(-190, -260, 380, 96), RED, 8); text(c, i["button"], 0, -212, 360, 90, 58, "#ffffff")
    c.restore(); c.drawPath(b, pen(8))


@bit
def photo(c, i, p):
    """An old print, 700 by 760, whoever is in it, and what is written underneath."""
    from . import classic as C
    c.rotate(i.get("tilt", -4)); shape(c, box(-350, -800, 700, 800), "#ffffff", 13); b = box(-305, -755, 610, 580); c.drawPath(b, fill("#ffe9b8")); c.save(); c.clipPath(b); [C.wojak(c, w["wojak"], w["x"], -176 + w.get("dy", 0), w["h"], bool(w.get("flip"))) for w in i["in"]]
    if i.get("baby"): x, y = i["baby"]; c.save(); c.translate(x, y); shape(c, cast.curve([(-120, 60), (-140, -30), (-80, -96), (0, -110), (80, -90), (150, 0), (130, 80), (0, 120)], True), "#8ec5ea", 11); c.restore(); C.wojak(c, "zen_peaceful+tuft", x - 6, y + 66, 190)
    if i.get("baby"): c.save(); c.translate(x, y); shape(c, cast.curve([(-150, 30), (-60, 16), (60, 20), (160, 6), (150, 90), (0, 140), (-130, 100)], True), "#8ec5ea", 11); c.restore()
    c.restore(); c.drawPath(b, pen(9)); i.get("t") and text(c, i["t"], 0, -88, 620, 130, i.get("size", 80))


@bit
def chicken(c, i, p):
    """Is this all right?"""
    shape(c, oval(0, -14, 330, 40), "#ffffff", 11); shape(c, cast.curve([(-240, -40), (-250, -170), (-130, -270), (60, -270), (200, -190), (220, -60), (120, -20), (-120, -16)], True), "#f3c9a8", 13); shape(c, cast.curve([(60, -60), (40, -160), (130, -210), (230, -170), (260, -90), (180, -40)], True), "#f3c9a8", 12); shape(c, box(236, -160, 90, 26), "#ffffff", 9); [shape(c, oval(334, y, 20, 18), "#ffffff", 8) for y in (-164, -132)]; c.drawPath(cast.curve([(-190, -130), (-120, -190), (-40, -200)]), pen(9, wob=0))
    if i.get("smell"): [c.drawPath(cast.curve([(x, -310), (x + 26, -350), (x - 20, -390), (x + 14, -440)]), pen(12, "#6fae3a", 0)) for x in (-130, -20, 90)]


@bit
def prints(c, i, p):
    """Footprints along the ground: "xs" where they are, "k" how big."""
    for n, x in enumerate(i["xs"]): y = 22 * (n % 2); z = i.get("z", 1); c.drawOval(rect(x - 34 * z, y - 11 * z, 48 * z, 22 * z), fill(i.get("color", INK))); c.drawOval(rect(x + 20 * z, y - 9 * z, 20 * z, 18 * z), fill(i.get("color", INK)))


@bit
def yoghurt(c, i, p):
    """Banana. "n" of them (up to six, in twos). "open": the lid is off. "eaten": how many places are empty."""
    n = i.get("n", 1)
    for k in range(n):
        if k >= n - i.get("eaten", 0): continue
        x, y = ((k % 3 - 1) * 250, -(k // 3) * 262) if n > 1 else (0, 0); c.save(); c.translate(x, y); shape(c, poly((-104, -220), (104, -220), (82, 0), (-82, 0)), "#fff3b0", 12, k); q = skia.Path(); q.moveTo(-58, -128); q.cubicTo(-50, -70, 10, -46, 64, -76); q.cubicTo(20, -84, -16, -100, -34, -136); q.close(); shape(c, q, "#ffd93b", 7)
        if n == 1 or i.get("word"): text(c, "banana", 0, -172, 190, 60, 44)
        if i.get("open"): shape(c, oval(0, -222, 106, 24), "#fff9dc", 11); i.get("lid", 1) and shape(c, poly((70, -238), (130, -350), (300, -330), (250, -236), (108, -220)), "#cfd6da", 9)
        else: shape(c, box(-116, -246, 232, 30), "#cfd6da", 10)
        c.restore()


@bit
def package(c, i, p):
    """The parcel. Brown paper, string, a label in somebody's handwriting."""
    shape(c, box(-300, -430, 600, 430), "#c89a63", 13); [c.drawLine(*q, pen(13, "#ffffff", 0)) for q in ((0, -424, 0, -6), (-294, -330, 294, -330))]; [c.drawPath(cast.curve(q), pen(12)) for q in ([(0, -430), (-90, -530), (-150, -480), (0, -430)], [(0, -430), (90, -530), (150, -480), (0, -430)])]
    c.save(); c.translate(0, -165); c.rotate(-3); shape(c, box(-230, -110, 460, 220), "#fff6df", 10); i.get("t") and text(c, i["t"], 0, 0, 430, 200, i.get("size", 84), "#1f3fa8", 1.12); c.restore()


@bit
def horse(c, i, p):
    """From an aunt. 700 long, facing left."""
    b = i.get("color", "#a5692f"); [shape(c, box(x, -210, 46, 210), b, 11) for x in (-120, -40, 150, 220)]; shape(c, cast.curve([(290, -330), (380, -300), (370, -170), (330, -130), (330, -230)], True), "#4a2d12", 11); shape(c, cast.curve([(-160, -340), (0, -370), (200, -370), (300, -300), (280, -190), (100, -160), (-120, -170)], True), b, 13)
    shape(c, cast.curve([(-150, -210), (-190, -400), (-290, -440), (-380, -430), (-400, -500), (-300, -560), (-220, -610), (-130, -570), (-60, -440), (-20, -340)], True), b, 13); shape(c, cast.curve([(-190, -620), (-130, -600), (-50, -500), (10, -370), (-60, -380), (-120, -480)], True), "#4a2d12", 11); shape(c, poly((-226, -604), (-214, -680), (-170, -606)), b, 10); c.drawCircle(-272, -528, 15, fill(INK)); c.drawPath(cast.curve([(-390, -460), (-350, -446), (-310, -452)]), pen(9, wob=0))
    if i.get("bow"): [shape(c, poly((-110, -330), (-110 + s * 90, -390), (-110 + s * 90, -270)), RED, 10) for s in (-1, 1)]; shape(c, oval(-110, -330, 24, 24), RED, 9)


@bit
def heart(c, i, p): shape(c, cast.curve([(0, 0), (0, 0), (-110, -90), (-96, -186), (-28, -186), (0, -140), (0, -140), (28, -186), (96, -186), (110, -90)], True), i.get("color", RED), 11)


@bit
def house(c, i, p):
    shape(c, box(-260, -400, 520, 400), "#ffffff", 13); shape(c, poly((-320, -390), (0, -640), (320, -390)), "#d9594c", 13); shape(c, box(-60, -230, 140, 230), "#5fa36a", 11); c.drawCircle(56, -116, 11, fill(INK)); [shape(c, box(x, -330, 100, 90), "#d9effa", 9) for x in (-210, 120)]; i.get("t") and text(c, i["t"], 10, -270, 130, 60, 56)


@bit
def fisheye(c, i, p):
    """Through the peephole: number six's door, and number six's parcel. Radius 420."""
    c.drawRect(rect(-3000, -3000, 6000, 6000), fill(INK)); q = oval(0, 0, 420, 420); c.drawPath(q, fill("#ffffff")); c.save(); c.clipPath(q); c.drawRect(rect(-450, 250, 900, 300), fill("#e4e4e4")); c.translate(0, 250); c.save(); c.scale(.82, .74); BITS["knock"](c, {"num": "6"}, p); c.restore(); c.translate(60, 90); c.scale(.55, .55); BITS["package"](c, {"t": "to: No. 6"}, p); c.restore()


@bit
def nothing(c, i, p):
    """A speech bubble with nothing in it."""
    from . import classic as C
    C.bubble(c, -330, -170, 660, 340, i.get("side", "left"))


@bit
def jumper(c, i, p):
    """Over the back of something."""
    shape(c, poly((-120, -270), (-50, -290), (50, -290), (120, -270), (270, -110), (200, -50), (120, -130), (126, 0), (-126, 0), (-120, -130), (-200, -50), (-270, -110)), i.get("color", "#3da64a"), 11); c.drawPath(cast.curve([(-50, -290), (0, -250), (50, -290)]), pen(10, wob=0)); [c.drawLine(-118, y, 118, y, pen(14, "#ffffff", 0)) for y in (-170, -120)]


@bit
def crisps(c, i, p):
    """Last night's."""
    shape(c, poly((-110, -280), (-74, -262), (-36, -280), (0, -262), (36, -280), (74, -262), (110, -280), (96, -140), (112, 0), (-112, 0), (-96, -140)), RED, 11); shape(c, oval(0, -140, 78, 52), "#ffd93b", 8); text(c, "CRISPS", 0, -140, 146, 70, 36)
    for x, y in ((-170, -14), (150, -10), (196, -30)): shape(c, oval(x, y, 26, 16), "#ffe08a", 6)


# ---------- 007: the dish, and the man with the clipboard ----------
@bit
def dish(c, i, p):
    """Dan's lasagne dish, 700 wide. "food": how much lasagne is left, 0 to 1. "web": nobody has brought it back. "on": what it has been up to: any of
    "plant", "shades", "leaves", "santa", "hot". "t": the tape on the front."""
    on = i.get("on", ()); f = i.get("food", 0)
    if "hot" in on: [c.drawPath(cast.curve([(x, -330), (x + 26, -380), (x - 20, -430), (x + 14, -490)]), pen(12, "#8a8a8a", 0)) for x in (-150, 0, 150)]
    if "plant" in on: line(c, (-60, -200), (-70, -330), (-40, -440), w=13, color="#2f9a45", smooth=True); [shape(c, cast.curve([(x, y), (x + d * 60, y - 60), (x + d * 130, y - 50), (x + d * 70, y + 6)], True), "#3da64a", 9) for x, y, d in ((-66, -290, -1), (-66, -320, 1), (-46, -410, -1), (-42, -430, 1))]
    for s in (-1, 1): c.drawPath(cast.curve([(s * 290, -190), (s * 390, -196), (s * 392, -120), (s * 280, -112)]), pen(34)); c.drawPath(cast.curve([(s * 290, -190), (s * 390, -196), (s * 392, -120), (s * 280, -112)]), pen(14, "#6fb7e9", 0))
    shape(c, poly((-270, -250), (270, -250), (330, -190), (-330, -190)), "#d9effa", 12)
    if f:
        w = 620 * f; x = -310; shape(c, cast.curve([(x, -196), (x + 10, -290), (x + w * .3, -306), (x + w * .6, -290), (x + w - 8, -300), (x + w, -196)], True), "#f0b445", 12)
        for k in range(int(7 * f)): c.drawPath(oval(x + 54 + k * 84, -268 + 14 * (k % 2), 25, 13), fill("#e2452f"))
        c.drawPath(cast.curve([(x + 14, -232), (x + w * .3, -222), (x + w * .7, -236), (x + w - 8, -226)]), pen(12, "#e2452f", 0))
    shape(c, poly((-335, -196), (335, -196), (290, 0), (-290, 0)), "#6fb7e9", 13); c.drawLine(-318, -160, 318, -160, pen(7, "#ffffff", 0)); t = i.get("t", "DAN'S")
    if t: c.save(); c.rotate(-2); shape(c, box(-150, -132, 300, 100), "#fff6df", 9); text(c, t, 0, -82, 284, 92, i.get("size", 74)); c.restore()
    if "web" in on:
        for s in (-1, 1):
            ox, oy = s * 330, -196; an = [math.pi / 2 + s * a for a in (.02, .4, .8, 1.2, 1.5)] if s > 0 else [math.pi / 2 - a for a in (.02, .4, .8, 1.2, 1.5)]
            for a in an: c.drawLine(ox, oy, ox + 190 * math.cos(a), oy + 190 * math.sin(a), pen(5, "#ffffff", 0))
            for r in (60, 110, 160): c.drawPath(cast.curve([(ox + r * math.cos(a), oy + r * math.sin(a)) for a in an]), pen(5, "#ffffff", 0))
        y = -20 + 30 * math.sin(p.now * 1.6); c.drawLine(372, -200, 372, y - 24, pen(5, wob=0)); [c.drawPath(cast.curve([(372, y), (372 + s * 38, y - 22 + 14 * k), (372 + s * 52, y + 6 + 18 * k)]), pen(6, wob=0)) for s in (-1, 1) for k in range(3)]; c.drawCircle(372, y, 24, fill(INK)); [c.drawCircle(372 + s * 9, y + 6, 6, fill("#ffffff")) for s in (-1, 1)]
    if "leaves" in on: [shape(c, cast.curve([(x, y), (x + 40, y - 34), (x + 84, y), (x + 40, y + 30)], True), q, 8) for x, y, q in ((-250, -216, "#e9783b"), (-90, -236, "#d9a53a"), (90, -220, "#c8492c"), (200, -238, "#e9783b"), (-420, -16, "#c8492c"))]
    if "shades" in on: [c.drawCircle(x, -200, 74, fill(INK)) for x in (-92, 92)]; c.drawLine(-60, -214, 60, -214, pen(16, wob=0)); [c.drawLine(s * 150, -214, s * 250, -240, pen(13, wob=0)) for s in (-1, 1)]
    if "santa" in on: shape(c, cast.curve([(-150, -250), (-150, -250), (-90, -400), (60, -470), (190, -400), (190, -400), (110, -390), (150, -250), (150, -250)], True), RED, 12); shape(c, box(-180, -278, 360, 56), "#ffffff", 11); shape(c, oval(196, -384, 36, 36), "#ffffff", 10)


@bit
def flames(c, i, p):
    """Two frames of fire, 420 wide."""
    n = int(p.now * 7) % 2
    for col, k in (("#e8400d", 1), ("#ffb01f", .66), ("#fff27a", .34)):
        s = -1 if n else 1; q = cast.curve([(-200 * k, 0), (-236 * k, -130 * k), (-150 * k, -300 * k), (-150 * k, -300 * k), (-96 * k, -210 * k), (-20 * k * s, -470 * k), (-20 * k * s, -470 * k), (70 * k, -230 * k), (150 * k, -350 * k), (150 * k, -350 * k), (236 * k, -130 * k), (200 * k, 0)], True); shape(c, q, col, 12 if k == 1 else 6, n + 1)


@bit
def toast(c, i, p):
    """A toaster. "fire": the beat it is put out, or never."""
    if "fire" in i and not p(i["fire"]): c.save(); c.translate(0, -250); BITS["flames"](c, i, p); c.restore()
    shape(c, cast.curve([(-250, -30), (-250, -30), (-256, -230), (-200, -290), (200, -290), (256, -230), (250, -30), (250, -30)], True), "#c9d3da", 13); [c.drawRoundRect(rect(x, -286, 150, 22), 10, 10, fill(INK)) for x in (-170, 20)]; [shape(c, box(x, -34, 60, 34), "#444444", 9) for x in (-200, 140)]; shape(c, box(244, -200, 60, 28), "#444444", 9); c.drawCircle(150, -96, 26, fill(INK))
    if "fire" in i and p(i["fire"]): [c.drawPath(cast.curve([(x, -310), (x + 40, -360), (x - 30, -420), (x + 20, -490)]), pen(16, "#8a8a8a", 0)) for x in (-90, 90)]
    if i.get("black"): [shape(c, cast.curve([(x, -290), (x, -290), (x - 6, -390), (x + 60, -420), (x + 124, -390), (x + 116, -290), (x + 116, -290)], True), "#2b2b2b", 10) for x in (-156, 34)]


@bit
def gate(c, i, p):
    """A garden gate, 620 wide. "new": after the sandpaper."""
    b = "#e0a85c" if i.get("new") else "#9a8f80"
    for x in (-310, 270): shape(c, box(x, -470, 44, 470), "#8a5a34", 12)
    [shape(c, poly((x, -40), (x, -360 - 40 * math.sin((x + 250) / 520 * math.pi)), (x + 34, -400 - 40 * math.sin((x + 250) / 520 * math.pi)), (x + 68, -360 - 40 * math.sin((x + 250) / 520 * math.pi)), (x + 68, -40)), b, 10, k + 1) for k, x in enumerate(range(-256, 250, 86))]; [shape(c, box(-262, y, 526, 40), b, 10) for y in (-320, -130)]; [shape(c, box(-300, y, 110, 22), "#f2c21b" if i.get("new") else "#c8602c", 8) for y in (-312, -122)]
    if i.get("shine"): [(c.drawLine(x - 34, y, x + 34, y, pen(12, "#f2c21b", 0)), c.drawLine(x, y - 40, x, y + 40, pen(12, "#f2c21b", 0))) for x, y in ((-370, -440), (370, -300), (330, -520))]


@bit
def pact(c, i, p):
    """The contract. "hide": the beat the black bar over the signature goes. "sign": whose it is. "rows": what else it says."""
    c.rotate(i.get("tilt", -2)); shape(c, box(-330, -800, 660, 800), "#ffffff", 13); text(c, "CONTRACT", 0, -715, 600, 110, 92); c.drawLine(-270, -650, 270, -650, pen(8))
    for k, q in enumerate(i.get("rows", ("1 life, ruined", "politely"))): text(c, q, 0, -560 + k * 110, 600, 130, i.get("size", 66), i.get("ink", INK))
    text(c, "signed:", -190, -200, 230, 80, 50); c.drawLine(-280, -70, 280, -70, pen(7))
    if "hide" in i and p(i["hide"]): c.save(); c.rotate(-5); text(c, i.get("sign", "Kevin"), 20, -118, 500, 160, 140, "#1f3fa8"); c.restore()
    else: c.drawPath(poly((-250, -168), (250, -176), (256, -84), (-246, -80)), fill(INK))
    c.save(); c.translate(232, -330); c.rotate(12); c.drawCircle(0, 0, 62, fill(RED)); text(c, "OK", 0, 0, 110, 90, 54, "#ffffff"); c.restore()


@bit
def sponge(c, i, p):
    shape(c, poly((-230, -190), (190, -190), (250, -240), (-170, -240)), "#ffe98a", 12); shape(c, poly((190, -190), (250, -240), (250, -60), (190, 0)), "#d9b431", 12); shape(c, box(-230, -190, 420, 190), "#ffd93b", 13); shape(c, box(-230, -50, 420, 50), "#3da64a", 11)
    for x, y, r in ((-170, -140, 17), (-90, -100, 12), (-30, -150, 20), (50, -100, 15), (120, -146, 13), (150, -84, 9), (-130, -78, 8)): c.drawCircle(x, y, r, fill("#a8871a"))


@bit
def heron(c, i, p):
    """Back. "fish": next door's."""
    g = "#9fb3c4"; [line(c, (x, -330), (x + 6, -170), (x - 4, 0), (x - 50, 0), w=13) for x in (-10, 70)]; shape(c, cast.curve([(-90, -420), (30, -500), (190, -400), (300, -300), (120, -290), (-60, -320)], True), g, 13)
    c.drawPath(cast.curve([(-60, -400), (-130, -520), (-40, -640), (-90, -760)]), pen(64)); c.drawPath(cast.curve([(-60, -400), (-130, -520), (-40, -640), (-90, -760)]), pen(40, "#ffffff", 0)); shape(c, poly((-140, -800), (-400, -770), (-140, -748)), "#f2a53c", 11); shape(c, cast.curve([(-150, -780), (-110, -830), (-40, -800), (-60, -740), (-130, -736)], True), "#ffffff", 12); c.drawPath(cast.curve([(-120, -816), (-40, -826), (40, -790)]), pen(15, wob=0)); c.drawCircle(-106, -786, 11, fill(INK))
    if i.get("fish"): c.save(); c.translate(-330, -700); c.rotate(80); shape(c, cast.curve([(-70, 0), (-10, -40), (60, 0), (110, -34), (104, 34), (60, 6), (-10, 40)], True), "#f08a2c", 10); c.drawCircle(-36, -8, 7, fill(INK)); c.restore()


@bit
def cat(c, i, p):
    """It was not the cat."""
    shape(c, cast.curve([(-120, 0), (-130, -170), (-80, -260), (80, -260), (130, -170), (120, 0)], True), "#5a5a5a", 12); c.drawPath(cast.curve([(110, -30), (210, -40), (220, -150), (180, -200)]), pen(28)); shape(c, poly((-130, -470), (-60, -430), (60, -430), (130, -470), (140, -310), (70, -230), (-70, -230), (-140, -310)), "#5a5a5a", 12)
    for x in (-54, 54): shape(c, oval(x, -350, 30, 30), "#ffffff", 8); c.drawCircle(x + 8, -346, 12, fill(INK))
    c.drawPath(poly((-14, -300), (14, -300), (0, -284)), fill("#f3b9c4")); c.drawPath(cast.curve([(-36, -262), (0, -272), (36, -262)]), pen(8, wob=0)); [c.drawLine(s * 80, -290 + d, s * 190, -300 + 2.4 * d, pen(5, wob=0)) for s in (-1, 1) for d in (-14, 6)]


@bit
def block(c, i, p):
    """A block of flats, 560 wide. "who" is on the third floor."""
    from . import classic as C
    shape(c, box(-280, -950, 560, 950), "#e9c9a0", 13); shape(c, box(-300, -980, 600, 44), "#8a5a34", 12)
    for f in range(4):
        for k in (-1, 1):
            y = -200 - f * 200 + (30 if f == 0 else 0); b = rect(k * 135 - 75, y - 100, 150, 140)
            if f == 0 and k == 1: continue
            c.drawRect(b, fill("#d9effa"))
            if f == 2 and k == 1: c.save(); c.clipRect(b); C.wojak(c, C.who(i.get("who", "sleepy_bed_blanket"), p), 135, y + 42, 128); c.restore()
            shape(c, box(k * 135 - 75, y - 100, 150, 140), None, 9)
    shape(c, box(70, -190, 130, 190), "#5fa36a", 11)


@bit
def spinner(c, i, p):
    """A salad spinner. It goes round."""
    shape(c, cast.curve([(-210, -230), (-210, -230), (-190, -60), (-110, 0), (110, 0), (190, -60), (210, -230), (210, -230)], True), "#dff3d8", 13)
    for k in range(6): x = 150 * math.sin(p.now * 5 + k * 1.05); shape(c, cast.curve([(x - 40, -110), (x, -170 + 14 * (k % 2)), (x + 40, -110), (x, -70)], True), "#3da64a", 8, k)
    shape(c, box(-230, -270, 460, 50), "#ffffff", 12); a = p.now * 5; x = 90 * math.cos(a); c.drawLine(0, -276, x, -316, pen(18)); shape(c, oval(x, -330, 26, 26), RED, 10)


@bit
def plant(c, i, p):
    """Alive."""
    for a, r in ((-2.5, 210), (-2.05, 270), (-1.57, 300), (-1.1, 270), (-.65, 210)): x, y = r * math.cos(a), -170 + r * math.sin(a); line(c, (0, -170), (x * .5, -170 + (y + 170) * .7), (x, y), w=11, color="#2f9a45", smooth=True); shape(c, oval(x, y, 44, 44), "#3da64a", 10)
    shape(c, poly((-120, -180), (120, -180), (86, 0), (-86, 0)), "#d9713c", 13); shape(c, box(-136, -200, 272, 50), "#d9713c", 12)


@bit
def sock(c, i, p):
    """One."""
    q = cast.curve([(-80, -400), (-80, -400), (-76, -170), (-90, -60), (-40, 0), (150, 0), (230, -30), (220, -110), (110, -130), (80, -190), (84, -400), (84, -400)], True); shape(c, q, "#ffffff", 13); c.save(); c.clipPath(q); [c.drawLine(-120, y, 120, y, pen(24, RED, 0)) for y in (-360, -300)]; c.drawOval(rect(150, -130, 120, 150), fill(RED)); c.drawOval(rect(-130, -100, 100, 130), fill(RED)); c.restore(); c.drawPath(q, pen(13))


@bit
def button(c, i, p):
    """SEND, and a thumb over it. "press": the beat it comes down; before that it only thinks about it."""
    on = "press" in i and p(i["press"]); shape(c, box(-330, -230, 660, 230), "#1f5fb5", 13); shape(c, box(-330, -262 + 30 * on, 660, 200), "#2f7de0", 13); text(c, i.get("t", "SEND"), 0, -162 + 30 * on, 600, 180, 150, "#ffffff")
    if i.get("thumb", 1): y = -250 if on else -330 + 12 * math.sin(p.now * 9); q = cast.curve([(150, y), (120, y - 90), (150, y - 200), (330, y - 420), (560, y - 420), (560, y - 200), (300, y - 60), (230, y + 10)], True); shape(c, q, "#ffffff", 13); c.drawPath(cast.curve([(146, y - 20), (170, y - 90), (236, y - 74), (226, y - 6)]), pen(9, wob=0)); [c.drawPath(cast.curve([(300 + k * 26, y - 210 + k * 8), (330 + k * 22, y - 180 + k * 8)]), pen(8, wob=0)) for k in range(2)]


@bit
def hum(c, i, p):
    """A fridge, shut, being loud about it."""
    j = 3 * (int(p.now * 14) % 2) if i.get("on", 1) else 0; c.translate(j, 0); shape(c, box(-190, -780, 380, 780), "#eef3f6", 13); c.drawLine(-186, -520, 186, -520, pen(11)); [c.drawLine(-140, a, -140, b, pen(18)) for a, b in ((-690, -580), (-460, -290))]; t = i.get("t", "soon!")
    if t: c.save(); c.rotate(5); shape(c, box(10, -760, 130, 150), "#fff27a", 8); text(c, t, 75, -686, 120, 90, 38); c.restore()


@bit
def hundred(c, i, p):
    """A hundred of something in ten rows of ten, 900 square. "n": how many are filled in, from beat "from" to beat "to". "what": "envelope" or a coin. "half": a line at fifty."""
    n = i["n"]; g = 90; n = round(n * p.u(i["from"], i["to"])) if "from" in i else n; col = i.get("color", "#ffd93b")
    for k in range(100):
        x, y = (k % 10 - 4.5) * g, -855 + k // 10 * g; on = k < n
        if i.get("what") == "envelope": q = rect(x - 36, y - 25, 72, 50); c.drawRect(q, fill(col if on else "#ffffff")); c.drawRect(q, pen(5 if on else 4, INK if on else "#9a9a9a", 0)); c.drawPath(poly((x - 36, y - 25), (x, y + 5), (x + 36, y - 25), close=False), pen(5 if on else 4, INK if on else "#9a9a9a", 0))
        else: c.drawCircle(x, y, 34, fill(col if on else "#ffffff")); c.drawCircle(x, y, 34, pen(6 if on else 4, INK if on else "#9a9a9a", 0))
    if i.get("half"): c.drawLine(-470, -450, 470, -450, pen(9, RED, 1)); text(c, "50", 520, -450, 90, 70, 56, RED)


# ---------- 006: the mug with its own weather ----------
def _cloud(c, x, y, k, col="#cfd6da"):
    c.save(); c.translate(x, y); c.scale(k, k); shape(c, cast.curve([(-190, 40), (-250, -10), (-200, -80), (-130, -80), (-90, -160), (20, -170), (80, -110), (170, -120), (230, -50), (210, 30), (150, 50)], True), col, 12 / max(k, .5)); c.restore()


@bit
def cloud(c, i, p): _weather(c, i.get("sky", "rain"), p.now)


def _weather(c, sky, now):
    """What is going on above it, centred on (0, 0), about 460 wide."""
    n = int(now * 6)
    if sky == "sun":
        [c.drawLine(112 * math.cos(a), 112 * math.sin(a), 168 * math.cos(a), 168 * math.sin(a), pen(15, "#f2a51b", 0)) for a in (k * math.pi / 5 + .3 * (n // 3 % 2) for k in range(10))]; shape(c, oval(0, 0, 90, 90), "#ffe23d", 12); return
    dark = sky == "storm"
    if sky in ("rain", "storm"):
        for k in range(7): x = -170 + k * 56; y = 60 + (k * 53 + n * 34) % 170; c.drawLine(x, y, x - 14, y + 44, pen(13, "#2f7de0", 0))
    if sky == "snow": [shape(c, oval(-170 + k * 56 + 8 * math.sin(now * 3 + k), 70 + (k * 67 + n * 12) % 180, 13, 13), "#ffffff", 6) for k in range(7)]
    if dark and n % 5 != 3: shape(c, poly((20, 40), (90, 40), (52, 118), (104, 118), (-20, 250), (14, 150), (-36, 150)), "#ffe23d", 11)
    _cloud(c, 0, 0, 1, "#7a828a" if dark else "#ffffff" if sky in ("cloud", "snow") else "#cfd6da")


@bit
def wmug(c, i, p):
    """One of Kevin's four mugs, 300 wide. "sky": rain, storm, snow, cloud, sun, "sy" how high up. "label": what is written on it."""
    if i.get("sky"): c.save(); c.translate(i.get("sx", 0), i.get("sy", -600)); _weather(c, i["sky"], p.now); c.restore()
    col = i.get("color", "#e23b32"); q = cast.curve([(130, -240), (240, -236), (244, -90), (120, -70)]); c.drawPath(q, pen(50)); c.drawPath(q, pen(26, col, 0)); shape(c, cast.curve([(-140, -290), (-140, -290), (-132, -30), (-90, 0), (90, 0), (132, -30), (140, -290), (140, -290)], True), col, 13); shape(c, oval(0, -290, 141, 32), "#5b3a1c" if i.get("sky") != "sun" else "#8a5a34", 12)
    if i.get("label"): text(c, i["label"], 0, -140, 250, 200, i.get("size", 60), "#ffffff", lead=1.05)


@bit
def grave(c, i, p):
    """Here lies a habit."""
    shape(c, cast.curve([(-230, 0), (-230, 0), (-236, -430), (-150, -590), (0, -630), (150, -590), (236, -430), (230, 0), (230, 0)], True), "#cfd6da", 13); text(c, "R.I.P.", 0, -470, 400, 120, 96); text(c, i.get("word", i["t"]), 0, -270, 410, 260, i.get("size", 72), lead=1.08)
    for x in (-250, -160, 170, 250): line(c, (x - 20, 0), (x - 30, -50), w=10, color="#3da64a"); line(c, (x, 0), (x + 4, -66), w=10, color="#3da64a"); line(c, (x + 20, 0), (x + 34, -46), w=10, color="#3da64a")
    c.drawLine(-360, 2, 360, 2, pen(12))


@bit
def lens(c, i, p):
    """A magnifying glass over something small. "d": what, "dk": how small."""
    c.save(); c.rotate(42); shape(c, box(-32, 280, 64, 330), "#8a5a34", 13); c.restore(); shape(c, oval(0, 0, 290, 290), "#eaf6fc", 26)
    if i.get("what"): c.save(); c.translate(0, i.get("dy", 90)); c.scale(i.get("dk", .3), i.get("dk", .3)); BITS[i["what"]](c, {**i.get("o", {})}, p); c.restore()
    c.drawPath(cast.curve([(-220, -90), (-170, -180), (-90, -226)]), pen(16, "#ffffff", 0))


@bit
def coin(c, i, p):
    """Radius 230. "spin": the beat it is thrown; "land": the beat it stops. "t"."""
    sp = "spin" in i and p(i["spin"]) and not p(i.get("land", 99)); k = abs(math.cos(p.now * 11)) if sp else 1; c.save(); c.translate(0, -230); c.scale(max(.08, k), 1); shape(c, oval(0, 0, 230, 230), "#f2c21b", 14); shape(c, oval(0, 0, 184, 184), "#ffd93b", 8)
    if k > .35: text(c, i.get("t", "?"), 0, 0, 330, 260, i.get("size", 170))
    c.restore()


@bit
def bench(c, i, p):
    """A bus stop bench, 1200 wide, its seat at 0: people go behind the seat and in front of the wall. "sign": the pole at its end."""
    w = i.get("w", 1200)
    if i.get("sign", 1): x = i.get("sx", w / 2 + 170); shape(c, box(x - 13, -560, 26, 760), "#cfcfcf", 10); shape(c, oval(x, -600, 104, 104), "#2a62c9", 13); text(c, i.get("t", "BUS"), x, -600, 190, 90, 74, "#ffffff")
    [shape(c, box(x, 30, 40, 170), "#444444", 11) for x in i.get("legs", (-w / 2 + 110, w / 2 - 150))]; [shape(c, box(-w / 2, y, w, 36), "#4f86c6", 12, k) for k, y in enumerate((-6, 30))]; c.drawLine(-2000, 200, 2000, 200, pen(9))


@bit
def kebab(c, i, p):
    """On the spit, going round."""
    shape(c, box(-13, -900, 26, 900), "#cfcfcf", 9); q = cast.curve([(-210, -800), (-80, -840), (80, -840), (210, -800), (190, -560), (120, -320), (70, -160), (0, -130), (-70, -160), (-120, -320), (-190, -560)], True); shape(c, q, "#b8692f", 14); c.save(); c.clipPath(q); n = p.now * 60 % 120
    for k in range(9): y = -830 + k * 82; c.drawPath(cast.curve([(-230, y), (-60, y + 34), (70, y + 14), (240, y + 40)]), pen(15, "#7d3f17", 0)); c.drawOval(rect(-260 + (k * 137 + n * 4) % 520, y + 28, 90, 24), fill("#e39a5a"))
    c.restore(); c.drawPath(q, pen(14)); shape(c, box(-200, -40, 400, 40), "#cfd6da", 12)


@bit
def boiler(c, i, p):
    """It has been making a noise."""
    j = 4 * (int(p.now * 12) % 2); c.save(); c.translate(j, 0); [shape(c, box(x, -190, 40, 190), "#d98b3a", 10) for x in (-130, -20, 90)]; shape(c, box(-230, -800, 460, 620), "#ffffff", 14); shape(c, oval(0, -600, 100, 100), "#ffffff", 11); a = -2.2 + .5 * math.sin(p.now * 9); c.drawLine(0, -600, 76 * math.cos(a), -600 + 76 * math.sin(a), pen(13, RED, 0)); shape(c, box(-120, -400, 240, 120), "#222222", 11); shape(c, cast.curve([(-60, -290), (-40, -350), (0, -390), (40, -350), (60, -290)], True), "#4aa3e8", 7); c.restore()
    [c.drawPath(cast.curve([(s * 270, -700 + k * 130), (s * 310, -680 + k * 130), (s * 290, -650 + k * 130), (s * 340, -624 + k * 130)]), pen(12, RED, 0)) for s in (-1, 1) for k in range(3)]


@bit
def owl(c, i, p):
    """The night owl. "down": it is not a morning owl."""
    shape(c, cast.curve([(-200, -60), (-220, -330), (-170, -520), (-170, -520), (-190, -610), (-80, -560), (80, -560), (190, -610), (170, -520), (170, -520), (220, -330), (200, -60), (0, 0)], True), "#a5794a", 14); shape(c, cast.curve([(-110, -60), (-120, -260), (0, -320), (120, -260), (110, -60), (0, -30)], True), "#e9cfa4", 9); [c.drawPath(cast.curve([(x - 22, y), (x, y + 18), (x + 22, y)]), pen(8, "#8a5a2c", 0)) for x, y in ((-50, -220), (50, -220), (0, -170), (-50, -120), (50, -120))]
    for x in (-88, 88):
        shape(c, oval(x, -430, 84, 84), "#ffffff", 12); c.drawCircle(x + 10, -426 + 20 * bool(i.get("down")), 36, fill(INK)); c.drawCircle(x + 22, -440 + 20 * bool(i.get("down")), 10, fill("#ffffff"))
        if i.get("down"): c.save(); c.clipPath(oval(x, -430, 84, 84)); c.drawRect(rect(x - 90, -520, 180, 92), fill("#a5794a")); c.restore(); c.drawLine(x - 82, -428, x + 82, -428, pen(11, wob=0))
    shape(c, poly((-26, -400), (26, -400), (0, -340)), "#f2a53c", 10); [line(c, (x + d, 8), (x + d, -26), w=13, color="#f2a53c") for x in (-70, 70) for d in (-24, 0, 24)]


@bit
def early(c, i, p):
    """The early bird, with worm, facing left."""
    shape(c, cast.curve([(150, -230), (330, -330), (340, -250), (190, -140)], True), "#2f7de0", 12); shape(c, cast.curve([(-150, -330), (-120, -440), (0, -470), (90, -410), (120, -300), (200, -200), (140, -70), (-20, -40), (-140, -110), (-170, -220)], True), "#4aa3e8", 14); shape(c, cast.curve([(-130, -110), (-150, -220), (-60, -270), (30, -200), (20, -80), (-40, -56)], True), "#ffb347", 9); shape(c, cast.curve([(10, -250), (120, -270), (170, -180), (60, -140)], True), "#2f7de0", 10); shape(c, oval(-50, -370, 30, 30), "#ffffff", 9); c.drawCircle(-58, -368, 13, fill(INK))
    c.drawPath(cast.curve([(-240, -340), (-280, -290), (-230, -250), (-270, -190)]), pen(30)); c.drawPath(cast.curve([(-240, -340), (-280, -290), (-230, -250), (-270, -190)]), pen(12, "#f3a0b0", 0)); shape(c, poly((-140, -390), (-270, -345), (-140, -320)), "#f2c21b", 11); [line(c, (x, -50), (x, 0), (x - 34, 0), w=12) for x in (-40, 50)]


@bit
def beans(c, i, p):
    shape(c, box(-150, -380, 300, 380), "#4fb3b0", 13); shape(c, oval(0, -380, 150, 36), "#cfd6da", 12); shape(c, oval(0, 0, 150, 24), "#cfd6da", 10); c.drawRect(rect(-143, -300, 286, 236), fill("#4fb3b0")); shape(c, box(-150, -280, 300, 200), "#ffffff", 10); text(c, "BEANS", 0, -210, 280, 100, 76); [c.drawPath(cast.curve([(x, -120), (x + 20, -140), (x + 44, -120), (x + 22, -112)], True), fill("#d9713c")) for x in (-90, -24, 42)]


@bit
def bulb(c, i, p):
    """ "off": nothing."""
    if not i.get("off"): [c.drawLine(230 * math.cos(a), -390 + 230 * math.sin(a), 310 * math.cos(a), -390 + 310 * math.sin(a), pen(15, "#f2a51b", 0)) for a in (-3.0, -2.36, -1.57, -.78, -.14)]
    shape(c, cast.curve([(-80, -150), (-90, -240), (-180, -330), (-170, -480), (0, -580), (170, -480), (180, -330), (90, -240), (80, -150)], True), "#ffffff" if i.get("off") else "#ffe23d", 14); c.drawPath(cast.curve([(-40, -160), (-56, -330), (-16, -290), (0, -340), (20, -290), (56, -330), (40, -160)]), pen(9, wob=0)); [shape(c, box(-84, -150 + k * 44, 168, 40), "#cfd6da", 10, k) for k in range(3)]


@bit
def smiley(c, i, p):
    """ "mood": 1 laughing, 0 not."""
    shape(c, oval(0, -270, 260, 260), "#ffd93b", 14)
    if i.get("mood", 1): [c.drawPath(cast.curve([(x - 50, -320), (x, -370), (x + 50, -320)]), pen(16, wob=0)) for x in (-100, 100)]; shape(c, cast.curve([(-150, -240), (-150, -240), (150, -240), (150, -240), (90, -110), (-90, -110)], True), "#7d1f1f", 12)
    else: [c.drawOval(rect(x - 20, -370, 40, 60), fill(INK)) for x in (-90, 90)]; c.drawLine(-110, -180, 110, -180, pen(18, wob=0))


@bit
def crowns(c, i, p):
    """Twenty people in four rows, 1000 wide, and "n" of them, from beat "from" to "to", in crowns. Somebody counted."""
    from . import classic as C
    n = i["n"]; n = round(n * p.u(i["from"], i["to"])) if "from" in i else n
    for k in range(20): C.wojak(c, "winner_crown_smirk" if k < n else "neutral_npc", (k % 10 - 4.5) * 172 if i.get("wide") else (k % 5 - 2) * 200, (-330 + 330 * (k // 10)) if i.get("wide") else -540 + 180 * (k // 5), 230 if i.get("wide") else 140)


@bit
def stars(c, i, p):
    """The astrology book from the newsstand."""
    shape(c, box(-270, -760, 540, 760), "#5b3fa0", 14); shape(c, box(-300, -760, 40, 760), "#3f2a78", 12); text(c, i.get("t", "ASTROLOGY"), 0, -660, 500, 120, 84, "#ffe23d"); c.drawPath(poly(*[(r * math.sin(k * math.pi / 5), -400 - r * math.cos(k * math.pi / 5)) for k in range(10) for r in ((150, 64)[k % 2],)]), fill("#ffe23d")); text(c, "what's YOUR sign?", 0, -130, 480, 160, 62, "#ffffff"); [c.drawCircle(x, y, 9, fill("#ffffff")) for x, y in ((-200, -540), (190, -520), (-190, -290), (210, -280))]


@bit
def page7(c, i, p):
    """Kevin's list. 640 by 860. "ticks": how many, or [{at}, ...]; "keep": the row that gets a ring; "keep_at"."""
    R = ("curious about everything", "messy desk", "stays up late", "overthinks", "talks to himself", "would rather be alone", "laughs at dark jokes")
    c.rotate(i.get("tilt", -1)); w = 860; shape(c, box(-w / 2, -860, w, 860), "#ffffff", 13); c.drawRect(rect(-w / 2 + 6, -854, w - 12, 120), fill("#ffd93b")); c.drawLine(-w / 2, -734, w / 2, -734, pen(10)); text(c, "7 high IQ habits", 0, -794, w - 60, 110, 82); tk = i.get("ticks", ())
    for k, q in enumerate(R):
        y = -672 + k * 100; shape(c, box(-w / 2 + 40, y - 30, 60, 60), "#ffffff", 8, k); D.draw_text(c, q, -w / 2 + 130, y - 48, w - 160, 96, FONT, 56, INK if "keep" not in i or not p(i.get("keep_at", 0)) or k == i["keep"] else "#a9a9a9")
        if (k < tk if isinstance(tk, int) else k < len(tk) and p(tk[k]["at"])): c.save(); c.translate(-w / 2 + 74, y - 8); BITS["tick"](c, {"w": 84, "pen": 17}, p); c.restore()
    if "keep" in i and p(i.get("keep_at", 0)): c.save(); c.translate(0, -672 + 100 * i["keep"]); circle(c, {"w": w + 40, "h": 130, "color": "#17a02a", "pen": 14}, p); c.restore()


@bit
def bio(c, i, p):
    """Kevin's profile, 1000 by 620. "lines": [{t, at, cut}]"""
    from . import classic as C
    shape(c, box(-500, -640, 1000, 640), "#ffffff", 13); c.drawRect(rect(-494, -634, 988, 150), fill("#8ccdf2")); q = oval(-330, -450, 120, 120); c.drawPath(q, fill("#ffe9b8")); c.save(); c.clipPath(q); C.wojak(c, C.who(i.get("face", "winner_crown_smirk"), p), -332, -326, 190); c.restore(); c.drawPath(q, pen(11)); D.draw_text(c, "Kevin", -180, -470, 500, 110, FONT, 92, INK)
    for k, l in enumerate(i["lines"]):
        if not p(l.get("at", 0)): continue
        y = -300 + k * 120; D.draw_text(c, l["t"], -440, y, 900, 110, FONT, l.get("size", 80), INK)
        if "cut" in l and p(l["cut"]): c.save(); c.translate(-440 + len(l["t"]) * 28, y + 58); strike(c, {"w": len(l["t"]) * 62, "pen": 18}, p); c.restore()


@bit
def article(c, i, p):
    """Where the list came from, 760 by 860: headline, seven bold bits, a lot of grey, seven links. "kevin": how far down he got (0 to 1), "links": a ring round them."""
    shape(c, box(-380, -860, 760, 860), "#ffffff", 13); text(c, "7 HIGH IQ HABITS", 0, -800, 700, 90, 70)
    for k in range(7): y = -724 + k * 74; c.drawLine(-330, y, -330 + (250, 180, 220, 160, 260, 290, 270)[k], y, pen(18, wob=0)); [c.drawLine(-330, y + 22 + d * 16, 330 - 40 * ((k + d) % 3), y + 22 + d * 16, pen(6, "#c4c4c4", 0)) for d in (0, 1)]
    text(c, "SOURCES", -240, -186, 200, 46, 36)
    for k in range(7): x, y = -330 + (k % 2) * 340, -146 + k // 2 * 36; c.drawLine(x, y, x + 280 - 30 * (k % 3), y, pen(9, "#2f7de0", 0))
    if "kevin" in i: y = -860 + 860 * i["kevin"]; c.drawLine(-440, y, 440, y, pen(14, RED, 1))
    if "links" in i and p(i["links"]): c.save(); c.translate(0, -112); circle(c, {"w": 800, "h": 230, "pen": 15}, p); c.restore()


@bit
def rating(c, i, p):
    """Five stars, 1000 wide, "v" of them full."""
    q = [skia.Path() for _ in range(5)]
    for k in range(5):
        x = (k - 2) * 205; q[k] = poly(*[(x + r * math.sin(j * math.pi / 5), -100 - r * math.cos(j * math.pi / 5)) for j in range(10) for r in ((104, 46)[j % 2],)]); c.drawPath(q[k], fill("#ffffff")); u = max(0, min(1, i["v"] - k)); c.save(); c.clipPath(q[k]); c.drawRect(rect(x - 100, -210, 200 * u, 220), fill("#ffd93b")); c.restore(); c.drawPath(q[k], pen(12))


@bit
def country(c, i, p):
    """A whole one, 1000 wide, sunny. "wet": the beat somebody's street turns out not to be."""
    shape(c, cast.curve([(-480, -330), (-400, -480), (-230, -520), (-90, -470), (60, -540), (260, -500), (420, -420), (480, -260), (380, -120), (200, -60), (40, -110), (-120, -30), (-300, -70), (-450, -170)], True), "#8fd07a", 14)
    for x, y in ((-280, -330), (20, -290), (290, -330)): c.save(); c.translate(x, y); c.scale(.62, .62); _weather(c, "sun", p.now); c.restore()


@bit
def waterfall(c, i, p):
    """A holiday photograph of one, 700 by 760."""
    c.rotate(i.get("tilt", 3)); shape(c, box(-350, -800, 700, 800), "#ffffff", 13); b = box(-305, -755, 610, 580); c.drawPath(b, fill("#d9effa")); c.save(); c.clipPath(b); shape(c, box(-320, -640, 210, 480), "#8a8f94", 11); shape(c, box(110, -640, 210, 480), "#8a8f94", 11); c.drawRect(rect(-110, -640, 220, 480), fill("#4aa3e8")); n = int(p.now * 8) % 4
    [c.drawLine(x, -640 + (k * 90 + n * 24) % 460, x, -590 + (k * 90 + n * 24) % 460, pen(12, "#ffffff", 0)) for k, x in enumerate((-80, -40, 0, 40, 80, -60, 20, 60))]; [shape(c, oval(x, -190, 60, 40), "#ffffff", 9) for x in (-120, -30, 60, 130)]; c.restore(); c.drawPath(b, pen(9)); i.get("t") and text(c, i["t"], 0, -88, 620, 130, i.get("size", 80))


@bit
def web(c, i, p):
    """In the corner of something, spreading right and down from (0, 0). 300 wide."""
    an = (0, .4, .8, 1.2, 1.57); [c.drawLine(0, 0, 300 * math.cos(a), 300 * math.sin(a), pen(6, i.get("color", INK), 0)) for a in an]; [c.drawPath(cast.curve([(r * (1 - .1 * (k % 2)) * math.cos(a), r * (1 - .1 * (k % 2)) * math.sin(a)) for k, a in enumerate(an)]), pen(6, i.get("color", INK), 0)) for r in (90, 170, 250)]


@bit
def bust(c, i, p):
    """Anybody, where only a drawing can go: in a message, say."""
    from . import classic as C
    h = i.get("h", 420); q = i.get("cut", 0) * h   # "cut": how much of the bottom to leave out: an onion without its lawn (.224), a tin without its table (.172)
    if q: c.clipRect(rect(-h, -2 * h, 2 * h, 2 * h))
    C.wojak(c, C.who(i["w"], p), 0, q + (0 if q else 14), h)


@bit
def pies(c, i, p):
    for k in range(i.get("n", 1)): c.save(); c.translate((k - (i.get("n", 1) - 1) / 2) * 20, -60 - k * 118); BITS["thing"](c, {"what": "pie"}, p); c.restore()


@bit
def window(c, i, p):
    """Night, 420 by 420, with a moon in it."""
    shape(c, box(-210, -420, 420, 420), "#26355e", 14); shape(c, oval(80, -300, 56, 56), "#ffe23d", 9); [c.drawCircle(x, y, 7, fill("#ffffff")) for x, y in ((-140, -350), (-60, -240), (-150, -130), (60, -120), (150, -190))]; c.drawLine(0, -416, 0, -4, pen(12)); c.drawLine(-206, -210, 206, -210, pen(12))


@bit
def knife(c, i, p):
    """Put down."""
    shape(c, cast.curve([(-60, -30), (-60, -30), (240, -46), (330, -10), (330, -10), (-60, 0), (-60, 0)], True), "#cfd6da", 11); shape(c, box(-240, -40, 190, 44), "#444444", 11)


@bit
def rule(c, i, p):
    """A line down the page, from under the bar to where the source goes."""
    line(c, (0, 0), (4, i.get("h", 780)), w=8)


@bit
def patchy(c, i, p):
    """Red words on a white patch, over whatever is there: "t", "w", "size"."""
    c.rotate(i.get("tilt", -4)); w = i.get("w", 420); z, rs = D.fit(i["t"], FONT, w - 40, 400, i.get("size", 84), lead=1.12); h = len(rs) * z * 1.12 + 40; shape(c, box(-w / 2, -h / 2, w, h), "#ffffff", 10); text(c, i["t"], 0, 0, w - 40, h - 20, z, RED, 1.12)


# ---------- 009: the wedding ----------
PINK, NAPKIN = "#ffc4d8", "#fff2a6"


@bit
def wcake(c, i, p):
    """The wedding cake: 460 wide, 700 to the top of the groom, standing on (0, 0). It is never dented, whatever happens to it, and nothing about it
    is ever pointed out. "mid": turn it about its middle. "cut": only the second one, at the end: somebody has had a slice, and it was lemon."""
    if i.get("mid"): c.translate(0, 300)
    w = 15; shape(c, box(-250, -26, 500, 26), "#d8d8d8", 12)
    for k, (h, y, z, col, ice) in enumerate(((460, -26, 210, PINK, "#ffffff"), (320, -236, 170, "#ffffff", PINK), (190, -406, 140, PINK, "#ffffff"))):
        b = box(-h / 2, y - z, h, z); c.drawPath(b, fill(col)); n = (6, 4, 3)[k]; s = h / n; q = skia.Path(); q.moveTo(-h / 2, y - z); q.lineTo(h / 2, y - z); q.lineTo(h / 2, y - z + 34)
        for j in range(n): x = h / 2 - j * s; d = (54, 30, 44)[(j + k) % 3]; q.cubicTo(x, y - z + 34 + d, x - s, y - z + 34 + d, x - s, y - z + 34)
        q.close(); shape(c, q, ice, 9, k + 3); shape(c, b, None, w, k + 2)
    if i.get("cut"): shape(c, poly((40, -236), (230, -236), (230, -26), (40, -26)), "#ffe36a", 12); c.drawRect(rect(46, -146, 178, 22), fill("#ffffff")); c.drawPath(poly((40, -146), (230, -146), close=False), pen(7, wob=0)); c.drawPath(poly((40, -124), (230, -124), close=False), pen(7, wob=0))
    # him, and her
    shape(c, poly((-64, -546), (-60, -618), (-22, -618), (-18, -546)), "#222222", 7); shape(c, oval(-41, -642, 21, 23), "#ffffff", 8); c.drawRect(rect(-62, -674, 42, 14), fill(INK)); c.drawRect(rect(-54, -696, 26, 26), fill(INK))
    shape(c, poly((4, -546), (30, -622), (52, -622), (80, -546)), "#ffffff", 8); shape(c, oval(41, -642, 21, 23), "#ffffff", 8); shape(c, cast.curve([(30, -666), (30, -666), (74, -660), (92, -570), (92, -570), (62, -600)], True), "#dcecf8", 7)


@bit
def daywindow(c, i, p):
    """A window by day, "w" by "h", standing on its sill. "train": hills, and no sill. "curtains": it is somebody's home. "rain": no sun today."""
    w, h = i.get("w", 420), i.get("h", 460); b = box(-w / 2, -h, w, h); c.drawPath(b, fill("#b9c3cc" if i.get("rain") else "#a9dcf7")); c.save(); c.clipPath(b)
    if not i.get("rain"): shape(c, oval(w * .27, -h * .8, w * .09, w * .09), "#ffe23d", 7); shape(c, cast.curve([(-w * .4, -h * .68), (-w * .34, -h * .77), (-w * .24, -h * .78), (-w * .16, -h * .85), (-w * .06, -h * .76), (-w * .04, -h * .68)], True), "#ffffff", 7)
    shape(c, cast.curve([(-w * .7, -h * .12), (-w * .3, -h * .34), (w * .1, -h * .2), (w * .4, -h * .3), (w * .8, -h * .1), (w * .8, h * .1), (-w * .7, h * .1)], True), "#7cc466", 8); i.get("rain") and (c.translate(0, -h / 2), rain(c, {"w": w, "h": h, "n": 16}, p)); c.restore()
    if not i.get("train"):
        for col, z in ((INK, 26), ("#ffffff", 11)): c.drawLine(0, -h, 0, 0, pen(z, col, 0)); c.drawLine(-w / 2, -h * .5, w / 2, -h * .5, pen(z, col, 0))
    for col, z in ((INK, 36), ("#ffffff", 18)): c.drawPath(b, pen(z, col, .5))
    if i.get("curtains"): c.drawLine(-w * .66, -h - 40, w * .66, -h - 40, pen(16)); [shape(c, cast.curve([(s * w * .62, -h - 36), (s * w * .62, -h - 36), (s * w * .36, -h - 36), (s * w * .36, -h - 36), (s * w * .4, -h * .5), (s * w * .5, -h * .02), (s * w * .5, -h * .02), (s * w * .64, -h * .02), (s * w * .64, -h * .02)], True), "#e23b32", 11) for s in (-1, 1)]
    if not i.get("train"): shape(c, box(-w * .62, 6, w * 1.24, 34), "#ffffff", 12)


def _wad(c, w, h, t, size):
    """A napkin folded up small."""
    shape(c, box(-w / 2, -h, w, h), NAPKIN, 9); [c.drawLine(-w / 2 + 6, -h * q, w / 2 - 6, -h * q, pen(4, wob=0)) for q in (.14,)]; t and text(c, t, 0, -h * .56, w - 14, h, size)


@bit
def napkin(c, i, p):
    """One of the four hundred, 520 square, standing on (0, 0). "t"."""
    c.rotate(i.get("rot2", 0)); shape(c, box(-260, -520, 520, 520), NAPKIN, 13); c.drawPath(box(-228, -488, 456, 456), pen(5, "#e0b400", 0)); text(c, i.get("t", "Nina & Graham"), 0, -262, 430, 400, i.get("size", 100))


@bit
def wtable(c, i, p):
    """The cake table: a cloth, two legs you can see, the left one short. Its top is 400 up and 800 wide. "napkin": the beat it goes under. "wobble": from, to.
    "legs": 0 hides everything below the cloth, for the scenes in between."""
    short = 46; ok = "napkin" in i and p(i["napkin"]); wob = "wobble" in i and p(i["wobble"][0]) and not p(i["wobble"][1]); a = 0 if ok or not wob else (0, -3.4)[int(p.now * 4) % 2]
    c.save(); c.translate(280, 0); c.rotate(a); c.translate(-280, 0)
    if i.get("legs", 1): shape(c, box(-306, -300, 46, 300 - short), "#b87d45", 11); shape(c, box(258, -300, 46, 300), "#b87d45", 11)
    q = skia.Path(); q.moveTo(-400, -400); q.lineTo(400, -400); q.lineTo(420, -180)
    for k in range(6): x = 420 - k * 140; q.quadTo(x - 70, -130 if k % 2 else -150, x - 140, -180)
    q.close(); shape(c, q, "#ffffff", 13); [c.drawLine(x, -350, x + s * 8, -190, pen(5, "#9a9a9a", 0)) for x, s in ((-250, -1), (-90, -1), (110, 1), (270, 1))]
    c.restore()
    if ok: c.save(); c.translate(-284, 0); _wad(c, 214, short + 8, "Graham", 42); c.restore()


@bit
def legshot(c, i, p):
    """Close up, under the cloth, 1920 wide with its floor at 0: the short leg, the napkin, and "hand": the beat somebody finds it."""
    shape(c, box(-90, -760, 150, 680), "#b87d45", 17); q = skia.Path(); q.moveTo(-980, -900); q.lineTo(980, -900); q.lineTo(980, -560)
    for k in range(7): x = 980 - k * 280; q.quadTo(x - 140, -470, x - 280, -560)
    q.close(); shape(c, q, "#ffffff", 16); c.save(); c.translate(-15, 0); _wad(c, 480, 92, "Graham", 76); c.restore(); line(c, (-980, 4), (980, 0), w=12)
    if "hand" in i and p(i["hand"]):
        shape(c, cast.curve([(980, -250), (980, -250), (560, -200), (440, -170), (440, -170), (450, -40), (450, -40), (600, -44), (980, -70), (980, -70)], True), "#7b2d4f", 15); shape(c, box(400, -178, 56, 146), "#ffffff", 12)
        shape(c, cast.curve([(404, -160), (330, -176), (250, -150), (196, -112), (176, -76), (204, -62), (250, -84), (232, -40), (258, -22), (330, -28), (404, -44)], True), "#ffffff", 14); [line(c, (a, -96 + b), (a + 60, -110 + b), w=8) for a, b in ((246, 12), (250, 38))]


@bit
def floor(c, i, p): line(c, (-990, 0), (990, 4), w=i.get("pen", 11))


# Eighty people, none of whom are Kevin. Drawn once, then kept.
HAIR = ("#5a3a22", "#2b2b2b", "#e0a040", "#a8481f", "#cfcfcf", "#8a5a34", "#f0cf63")
CLOTH = ("#4f86c6", "#d9594c", "#3f9560", "#f2b134", "#8e4fa8", "#6a7a88", "#2f8f96", "#e98fb0")


@lru_cache(24)
def _crowd(n, rows, w, mouth, lx, ly, seed):
    per = math.ceil(n / rows); s = w / per; k = s / 150; h = int(rows * 150 * k + 260 * k); f = skia.Surface(int(w + 2 * s), h); c = f.getCanvas(); c.clear(0)
    for r in range(rows):
        for j in range(per):
            m = r * per + j + seed; x = s * 1.0 + j * s + (r % 2) * s * .5 + (m * 37 % 11 - 5) * 2 * k; y = 210 * k + r * 150 * k + (m * 53 % 13 - 6) * 2 * k; hair = HAIR[m * 5 % 7]; c.save(); c.translate(x, y); c.scale(k, k)
            o = lambda q, col, z=8: shape(c, q, col, z, m % 9 + 1)   # noqa: B023
            if m % 4 == 1: o(cast.curve([(-66, 60), (-74, -40), (-40, -104), (40, -104), (74, -40), (66, 60)], True), hair)
            o(cast.curve([(-96, 260), (-96, 260), (-88, 110), (-30, 74), (30, 74), (88, 110), (96, 260), (96, 260)], True), CLOTH[m * 3 % 8]); o(cast.curve([(-54, -40), (-30, -84), (30, -84), (54, -40), (50, 30), (18, 78), (-18, 78), (-50, 30)], True), "#ffffff")
            if m % 4 == 0: o(cast.curve([(-58, -20), (-62, -80), (0, -114), (62, -80), (58, -20), (58, -20), (30, -62), (-30, -62)], True), hair)
            elif m % 4 == 1: o(cast.curve([(-60, 0), (-60, -76), (0, -106), (60, -76), (60, 0), (60, 0), (24, -66), (-30, -60)], True), hair)
            elif m % 4 == 2: o(cast.curve([(-56, -20), (-70, -60), (-46, -76), (-50, -110), (-10, -96), (14, -120), (32, -92), (64, -96), (56, -20), (56, -20), (20, -60)], True), hair)
            elif m % 12 == 3: o(oval(0, -72, 96, 18), "#f08ab4"); o(cast.curve([(-48, -78), (-40, -124), (40, -124), (48, -78), (48, -78)], True), "#f08ab4")
            for e in (-22, 22):
                if mouth == "face": c.drawPath(cast.curve([(e - 13, -16), (e, -24), (e + 13, -16)]), pen(7, wob=0)); continue
                z = 15 if mouth == "oh" else 12; o(oval(e, -18, z, z), "#ffffff", 5); c.drawCircle(e + lx * (z - 6), -18 + ly * (z - 6), 6.5, fill(INK))
            if mouth == "oh": c.drawOval(rect(-17, 18, 34, 44), fill("#1c1c1c"))
            elif mouth == "face": q = cast.curve([(-32, 18), (-32, 18), (0, 26), (32, 18), (32, 18), (24, 46), (-24, 46)], True); o(q, "#ffffff", 7); c.drawLine(-28, 33, 28, 33, pen(4, wob=0)); [c.drawLine(q, 22, q, 46, pen(4, wob=0)) for q in (-12, 2, 16)]
            else: c.drawLine(-16, 38, 16, 38, pen(7, wob=0))
            c.restore()
    return f.makeImageSnapshot(), s


@bit
def guests(c, i, p):
    """ "n" guests in "rows", "w" wide, the front row's shoulders on (0, 0). "mouth": "flat", "oh", or "face" (the one people do for photos). "look": [x, y]."""
    im, s = _crowd(i.get("n", 80), i.get("rows", 4), i.get("w", 1840), i.get("mouth", "flat"), *i.get("look", (0, 0)), i.get("seed", 0)); c.drawImage(im, -i.get("w", 1840) / 2 - s * .75, -im.height(), skia.SamplingOptions(skia.FilterMode.kLinear))


@bit
def bounce(c, i, p):
    """The cake, from the floor at (0, 0) up to "up" and down again in "dur" seconds, as if moved by hand ten times a second. "lean": how far over at the top. "dx": how far it travels."""
    u = min(1, int(p.t(i["at"]) * 12) / 12 / i.get("dur", .8)); z = 4 * u * (1 - u); top = i.get("up", 320)
    c.drawOval(rect(i.get("dx", 0) * u - 230 * (1 - z * .4), -14, 460 * (1 - z * .4), 34), fill("#c4c4c4")); c.translate(i.get("dx", 0) * u, -top * z); k = i.get("ck", 1); c.scale(k, k); c.translate(0, -300); c.rotate(i.get("lean", 0) * z); BITS["wcake"](c, {"mid": 1}, p)


@bit
def thud(c, i, p):
    """Lines coming off the floor either side of whatever landed there."""
    w = i.get("w", 300)
    for s in (-1, 1): [c.drawLine(s * w, y, s * (w + x), y - z, pen(15, wob=1)) for x, y, z in ((130, -10, 20), (110, -60, 74), (66, -110, 118))]


@bit
def hallphoto(c, i, p):
    """The one in the hall, 1180 by 840, in a frame: everybody, the cake a yard off the floor, and Uncle Alan. Kevin is behind the camera."""
    from . import classic as C
    c.rotate(i.get("tilt", 0)); shape(c, box(-590, -840, 1180, 840), "#8a5a34", 15); shape(c, box(-545, -795, 1090, 750), "#ffffff", 9); b = box(-510, -760, 1020, 680); c.drawPath(b, fill("#fff3cf")); c.save(); c.clipPath(b)
    c.save(); c.translate(0, -285); BITS["guests"](c, {"n": 45, "rows": 3, "w": 1030, "mouth": "oh", "look": [0, 1], "seed": 4}, p); c.restore()
    c.drawRect(rect(-520, -290, 1040, 230), fill("#cfe8b8")); c.drawLine(-520, -290, 520, -290, pen(9)); c.save(); c.translate(-330, -96); c.rotate(-24); c.scale(.42, .42); BITS["wtable"](c, {}, p); c.restore()
    c.drawOval(rect(-120, -150, 230, 26), fill("#9dbd84"))
    if p(i.get("cake", 0)): c.save(); c.translate(-90, -400); c.rotate(17); c.scale(.56, .56); BITS["wcake"](c, {"mid": 1}, p); c.restore()
    if p(i.get("alan", 0)): C.wojak(c, "cast:alan:crying", 372, -78, 390, True); c.save(); c.translate(205, -90); c.rotate(-12); shape(c, cast.curve([(-86, 0), (-94, -120), (-30, -150), (60, -136), (92, -40), (70, 6)], True), NAPKIN, 9); text(c, "Graham", 0, -72, 170, 60, 38); c.restore()
    c.restore(); c.drawPath(b, pen(9))


@bit
def posed(c, i, p):
    """The one that isn't: everybody doing the face."""
    c.rotate(i.get("tilt", 0)); shape(c, box(-500, -720, 1000, 720), "#ffffff", 13); b = box(-455, -675, 910, 630); c.drawPath(b, fill("#fff3cf")); c.save(); c.clipPath(b)
    c.save(); c.translate(0, -40); BITS["guests"](c, {"n": 28, "rows": 4, "w": 920, "mouth": "face", "seed": 4}, p); c.restore(); c.save(); c.translate(0, -40); c.scale(.62, .62); BITS["wcake"](c, {}, p); c.restore(); c.restore(); c.drawPath(b, pen(9))


@bit
def phone(c, i, p):
    """Upright, 470 by 860. "top": small, above; "t": big; "napkin": the wrong thing on the lock screen; "off": nothing on it."""
    q = skia.Path(); q.addRoundRect(rect(-235, -860, 470, 860), 54, 54); shape(c, q, "#222222", 13); b = skia.Path(); b.addRoundRect(rect(-207, -826, 414, 792), 30, 30); c.drawPath(b, fill("#3a3a3a" if i.get("off") else i.get("color", "#ffffff"))); c.save(); c.clipPath(b)
    if i.get("napkin"): c.save(); c.translate(0, -120); c.rotate(-5); c.scale(.74, .74); BITS["napkin"](c, {"size": 108}, p); c.restore()
    i.get("top") and text(c, i["top"], 0, -730, 380, 130, i.get("topsize", 104)); i.get("t") and text(c, i["t"], 0, i.get("ty", -390), 380, 560, i.get("size", 74), i.get("ink", INK), 1.12)
    c.restore(); c.drawPath(b, pen(7, wob=0))
    if i.get("ring"): [c.drawPath(cast.curve([(s * (290 + k * 50), -700 - k * 30), (s * (318 + k * 50), -610), (s * (290 + k * 50), -520 + k * 30)]), pen(13, RED, 1)) for s in (-1, 1) for k in (0, 1)]


@bit
def tractor(c, i, p):
    """Going left, 700 long, in no hurry. "in": who is driving."""
    from . import classic as C
    shape(c, box(-40, -520, 24, 170), "#444444", 9); shape(c, poly((60, -560), (330, -560), (350, -250), (40, -250)), "#e6f4fb", 13)
    if i.get("in"): c.save(); c.clipPath(poly((60, -560), (330, -560), (350, -250), (40, -250))); C.wojak(c, i["in"], 205, -236, 270, True); c.restore()
    c.drawPath(poly((60, -560), (330, -560), (350, -250), (40, -250)), pen(13)); shape(c, box(30, -590, 330, 40), "#d23b2e", 12); shape(c, poly((-330, -330), (60, -350), (60, -120), (-330, -120)), "#d23b2e", 14); shape(c, box(40, -260, 310, 150), "#d23b2e", 13); [c.drawLine(-290 + k * 34, -280, -290 + k * 34, -190, pen(9, wob=0)) for k in range(4)]
    c.drawLine(-190, -330, -190, -480, pen(20, wob=0)); [shape(c, oval(-180 + k * 46, -520 - k * 34, 24 + k * 9, 20 + k * 7), "#cfcfcf", 7) for k in range(3)]
    for x, r, h in ((225, 165, 74), (-240, 92, 40)): shape(c, oval(x, -r, r, r), "#2b2b2b", 12); [c.drawLine(x + (r - 26) * math.cos(a), -r + (r - 26) * math.sin(a), x + r * math.cos(a + .12), -r + r * math.sin(a + .12), pen(9, "#777777", 0)) for a in [k * .524 for k in range(12)]]; shape(c, oval(x, -r, h, h), "#f2c21b", 10)


@bit
def van(c, i, p):
    """Some sort of van. Nobody looks at it twice."""
    shape(c, poly((-400, -60), (-404, -210), (-330, -250), (-250, -400), (400, -400), (400, -60)), "#c9c9c4", 13); shape(c, poly((-300, -250), (-226, -372), (-110, -372), (-110, -250)), "#e6f4fb", 10); c.drawLine(-86, -390, -86, -70, pen(8, wob=0)); c.drawLine(-60, -220, -16, -220, pen(10, wob=0))
    for x in (-250, 260): c.drawCircle(x, -60, 74, fill(INK)); c.drawCircle(x, -60, 32, fill("#cfcfcf"))


@bit
def tent(c, i, p):
    """A marquee, 1000 wide, 640 high."""
    shape(c, box(-440, -330, 880, 330), "#ffffff", 13); shape(c, poly((-130, 0), (-100, -300), (100, -300), (130, 0)), "#5a4636", 11); [shape(c, poly((s * 440, -330), (s * 440, 0), (s * 360, 0), (s * 400, -330)), "#f4f4f4", 9) for s in (-1, 1)]
    q = skia.Path(); q.moveTo(-520, -320); q.quadTo(-300, -380, -250, -590); q.quadTo(0, -420, 250, -590); q.quadTo(300, -380, 520, -320); q.close(); shape(c, q, "#ffffff", 14); [shape(c, poly((x, -590), (x, -680), (x + 74, -650), (x, -624)), PINK, 9) for x in (-250, 250)]
    for k in range(8): x = -520 + k * 130; shape(c, cast.curve([(x, -322), (x, -322), (x + 20, -272), (x + 65, -254), (x + 110, -272), (x + 130, -322), (x + 130, -322)], True), PINK if k % 2 else "#ffffff", 9)


@bit
def rain(c, i, p):
    """ "w" by "h", centred. "slant": 1 is sideways."""
    w, h, s = i.get("w", 1800), i.get("h", 800), i.get("slant", .3); f = int(p.now * 8)
    for k in range(i.get("n", 60)): x = (k * 397 + f * 61 * s) % w - w / 2; y = (k * 211 + f * 73) % h - h / 2; c.drawLine(x, y, x - 46 * s, y + 46 * (1.15 - s), pen(8, "#4aa3e8", 0))


@bit
def bins(c, i, p):
    for x, col in ((-140, "#5c6b5c"), (140, "#5b7fae")): shape(c, poly((x - 110, -360), (x + 110, -360), (x + 88, -30), (x - 88, -30)), col, 13); shape(c, poly((x - 124, -400), (x + 110, -416), (x + 126, -360), (x - 124, -352)), col, 13); [c.drawLine(x + q, -310, x + q * .85, -80, pen(8, wob=0)) for q in (-50, 0, 50)]; c.drawCircle(x + 70, -28, 28, fill(INK))


@bit
def crate(c, i, p): [shape(c, box(-220, y, 440, 74), "#d9a066", 12, k + 2) for k, y in enumerate((-260, -172, -84))]; [shape(c, box(x, -270, 48, 270), "#c98f55", 11) for x in (-216, 168)]


@bit
def swan(c, i, p):
    """Facing right, 640 high. It was at the wedding, and it had views."""
    w = 14; shape(c, cast.curve([(-330, -150), (-330, -150), (-250, -260), (-90, -290), (90, -230), (210, -210), (240, -110), (150, -20), (-60, 0), (-230, -40)], True), "#ffffff", w)
    shape(c, cast.curve([(110, -120), (80, -230), (190, -330), (240, -430), (190, -500), (120, -480), (108, -540), (180, -610), (270, -590), (322, -500), (300, -370), (240, -250), (236, -130)], True), "#ffffff", w); c.drawPath(cast.curve([(126, -226), (110, -140), (150, -90), (220, -100)]), pen(26, "#ffffff", 0))
    shape(c, cast.curve([(-300, -160), (-300, -160), (-230, -330), (-60, -350), (60, -200), (60, -200), (-40, -110), (-190, -100)], True), "#ffffff", 12); [c.drawPath(cast.curve([(-240 + k * 40, -150 + k * 10), (-160 + k * 50, -170), (-90 + k * 50, -230)]), pen(8, wob=0)) for k in range(3)]
    shape(c, poly((214, -606), (330, -566), (404, -500), (300, -506), (240, -520)), "#f08a24", 11); c.drawPath(poly((206, -610), (262, -590), (250, -530), (214, -540)), fill(INK)); c.drawCircle(210, -556, 14, fill("#ffffff")); c.drawCircle(214, -554, 9, fill(INK)); c.drawPath(poly((160, -590), (232, -566), close=False), pen(13, wob=0))


@bit
def coat(c, i, p):
    """On a hook."""
    c.drawPath(cast.curve([(0, -640), (30, -680), (0, -710), (-26, -690)]), pen(12, wob=0)); col = "#7d6a4c"
    for s in (-1, 1): shape(c, cast.curve([(s * 110, -590), (s * 110, -590), (s * 230, -520), (s * 280, -200), (s * 280, -200), (s * 190, -180), (s * 190, -180), (s * 130, -420)], True), col, 12)
    shape(c, poly((-70, -640), (70, -640), (160, -580), (190, 0), (-190, 0), (-160, -580)), col, 13); c.drawLine(0, -470, 4, -6, pen(9, wob=0)); shape(c, poly((-70, -640), (0, -470), (-90, -500), (-120, -600)), "#93805f", 10); shape(c, poly((70, -640), (0, -470), (90, -500), (120, -600)), "#93805f", 10)
    for y in (-400, -300, -200): c.drawCircle(34, y, 12, fill(INK))
    for s in (-1, 1): shape(c, box(s * 100 - 50, -230, 100, 28), "#93805f", 9)


@bit
def bag(c, i, p): c.drawPath(cast.curve([(-60, -400), (-50, -490), (50, -490), (60, -400)]), pen(22, wob=0)); shape(c, cast.curve([(-190, 0), (-200, -260), (-140, -400), (140, -400), (200, -260), (190, 0)], True), "#3a6fb5", 14); shape(c, box(-130, -190, 260, 160), "#5b8fd0", 11); c.drawLine(-130, -140, 130, -140, pen(8, wob=0)); c.drawPath(cast.curve([(-150, -300), (0, -330), (150, -300)]), pen(9, wob=0))


@bit
def sandwich(c, i, p):
    """Tuna. "toastie": the good one, with the cheese."""
    t = i.get("toastie"); cr = "#c98a3c" if t else "#f4dfb4"; mid = "#ffc928" if t else "#d9b3a0"
    shape(c, box(-240, -70, 480, 64), cr, 12); shape(c, cast.curve([(-250, -70), (-250, -70), (-200, -34 if t else -60), (-120, -70), (-30, -20 if t else -56), (70, -70), (150, -34 if t else -58), (250, -70), (250, -70), (240, -110), (-240, -110)], True), mid, 11)
    if not t: shape(c, cast.curve([(-262, -110), (-200, -86), (-120, -112), (-40, -88), (50, -112), (140, -88), (262, -110), (240, -134), (-240, -134)], True), "#7cc466", 10)
    y = 0 if t else -24; shape(c, cast.curve([(-240, -112 + y), (-240, -112 + y), (-226, -190 + y), (0, -214 + y), (226, -190 + y), (240, -112 + y), (240, -112 + y)], True), cr, 13)
    if t: [c.drawLine(x, -190, x + 40, -126, pen(11, "#7a4a18", 0)) for x in (-160, -70, 20, 110)]


@bit
def hedge(c, i, p):
    w = i.get("w", 900); n = int(w / 90); top = [(-w / 2 + k * w / n, -250 - 34 * (k % 2) - 16 * (k % 3)) for k in range(n + 1)]; shape(c, cast.curve([(-w / 2, 20), (-w / 2, 20), *top, (w / 2, 20), (w / 2, 20)], True), "#4f9a45", 13)
    [c.drawPath(cast.curve([(x, y), (x + 18, y - 18), (x + 36, y)]), pen(8, "#2f6a2a", 0)) for x, y in ((-w / 2 + 60 + (k * 173) % (w - 140), -40 - (k * 67) % 170) for k in range(int(w / 50)))]


@bit
def directions(c, i, p):
    """Left at the church, right at the other church, past the tree. 720 wide."""
    for x in (-250, 30): shape(c, box(x - 20, -150, 130, 150), "#d8d8d8", 10); shape(c, box(x - 70, -200, 60, 200), "#d8d8d8", 10); shape(c, poly((x - 80, -200), (x - 40, -300), (x, -200)), "#8a5a34", 10); shape(c, box(x + 26, -70, 40, 70), "#5a3a22", 8); c.drawLine(x - 40, -346, x - 40, -300, pen(9, wob=0)); c.drawLine(x - 56, -330, x - 24, -330, pen(9, wob=0))
    shape(c, box(274, -120, 34, 120), "#8a5a34", 10); shape(c, oval(290, -200, 80, 96), "#4f9a45", 12)


@bit
def road(c, i, p):
    """Quite a long one: from the bottom of the page to a dot. Horizon at 0, 700 deep."""
    shape(c, poly((-20, 0), (20, 0), (720, 720), (-520, 720)), "#cfcfcf", 11); [c.drawPath(poly((-w * .5 + 100 * u, 720 * u), (w * .5 + 100 * u, 720 * u), (w * .65 + 100 * v, 720 * v), (-w * .65 + 100 * v, 720 * v)), fill("#ffffff")) for u, v, w in ((.06, .1, 5), (.16, .23, 9), (.32, .43, 16), (.56, .73, 26))]
    line(c, (-960, 0), (960, 2), w=11)


@bit
def forkarm(c, i, p):
    """A black sleeve, a hand, and a fork, pointing right with its tines ending at (0, 0). The tines are in the cake, so draw this before the cake."""
    for y in (-30, 0, 30): c.drawLine(-120, y, 34, y, pen(13, wob=0))
    c.drawPath(cast.curve([(-120, -30), (-160, 0), (-120, 30)]), pen(13, wob=0)); line(c, (-150, 0), (-430, 30), w=19); shape(c, cast.curve([(-1000, 260), (-1000, 260), (-640, -10), (-520, -30), (-520, -30), (-490, 90), (-490, 90), (-700, 230), (-820, 420), (-820, 420)], True), "#1c1c1c", 13)
    shape(c, cast.curve([(-516, -26), (-440, -40), (-352, -20), (-330, 16), (-346, 56), (-400, 84), (-494, 88)], True), "#ffffff", 13); [line(c, (-420 + k * 10, -8 + k * 26), (-346 + k * 2, 0 + k * 24), w=8) for k in range(3)]


@bit
def waiter(c, i, p):
    """An arm held out to the left, a board on it, and what is on the board: the baker, with the other one."""
    shape(c, cast.curve([(200, 60), (200, 60), (130, 120), (40, 40), (40, 40), (-20, 90), (-20, 90), (80, 250), (200, 270), (200, 270)], True), "#ffffff", 12); shape(c, cast.curve([(50, 50), (60, 10), (-10, -6), (-90, 0), (-90, 26), (-30, 40), (-26, 96)], True), "#ffffff", 11); c.translate(-20, -2); c.scale(i.get("ck", .6), i.get("ck", .6)); BITS["wcake"](c, i, p)


@bit
def eyelash(c, i, p): c.drawPath(cast.curve([(-60, 10), (0, 30), (60, 10)]), pen(12, wob=0)); [c.drawLine(x, 16 + (14 - abs(x) * .2), x * 1.35, 62 - abs(x) * .2, pen(9, wob=0)) for x in (-50, -26, 0, 26, 50)]


@bit
def tears(c, i, p):
    for x, y in ((-62, 0), (30, 10)): c.drawPath(cast.curve([(x, y), (x - 8, y + 44), (x, y + 96)]), pen(20, wob=0)); c.drawPath(cast.curve([(x, y), (x - 8, y + 44), (x, y + 96)]), pen(11, "#4aa3e8", 0))


@bit
def trainseat(c, i, p):
    """The other seat. 440 wide."""
    q = skia.Path(); q.addRoundRect(rect(-220, -640, 440, 640), 60, 60); shape(c, q, "#4f86c6", 13); [c.drawLine(x, -560, x, -210, pen(7, "#2f5c8c", 0)) for x in (-110, 0, 110)]; q = skia.Path(); q.addRoundRect(rect(-140, -676, 280, 110), 40, 40); shape(c, q, "#e6e6e6", 12); q = skia.Path(); q.addRoundRect(rect(-260, -190, 520, 230), 40, 40); shape(c, q, "#4f86c6", 13)


@bit
def lane(c, i, p):
    """A road, side on, 1960 wide: its far edge at 0, 190 deep."""
    c.drawRect(rect(-980, 0, 1960, 190), fill("#cfcfcf")); [c.drawRect(rect(-930 + k * 280, 84, 150, 18), fill("#ffffff")) for k in range(7)]; line(c, (-980, 0), (980, 3), w=11)


@bit
def xmastree(c, i, p):
    """A Christmas tree, 420 by 700, lights and star on. Nobody has taken it down."""
    shape(c, box(-34, -90, 68, 90), "#8a5a33", 11)
    for k, (w, y, h) in enumerate(((210, -80, 260), (165, -260, 230), (115, -420, 200))): shape(c, poly((-w, y), (w, y), (0, y - h)), "#3a9a4c", 12, k + 2)
    for k, (x, y) in enumerate(((-110, -120), (20, -140), (110, -110), (-60, -290), (60, -300), (0, -450))): shape(c, oval(x, y, 17, 17), ("#e23b32", "#ffe23d", "#4aa3e8")[k % 3], 7)
    shape(c, poly(*[((46 if k % 2 == 0 else 19) * math.sin(k * math.pi / 5), -640 - (46 if k % 2 == 0 else 19) * math.cos(k * math.pi / 5)) for k in range(10)]), "#ffe23d", 9)
