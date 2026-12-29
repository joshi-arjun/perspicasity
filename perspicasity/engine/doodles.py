"""Things drawn in Paint, for the classic look: black wobbly line, one or two flat colours, white behind.

fn(c, i, p) draws standing on (0, 0), roughly 300 wide at k 1. i: the item from episode.json, p(beat) -> has that beat passed, and "p.t(beat)" seconds since it.
Marks (circle, arrow, cross, strike, scribble) are the red mouse-drawn ones, centred on (0, 0) or running from "a" to "b".
"""
import math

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
