"""A staged scene for 16:9: one full-frame picture instead of a portrait and a card. {"type": "stage", ...}

A scene is one shot, or "shots": [{"at": beat, ...}, ...], cut hard. A shot has
set    where we are, from SETS: plain, kitchen, landing, stairwell, cutaway, upstairs, flat, floor, boards, doorway. "opt" adjusts it
light  [x, y, radius, strength] of the soft light on the back wall             zoom  [from, to, x, y] a slow push over the shot
put    what stands in it, back to front. {"wojak", x, y, h} is a person (x centre, y where the bust ends, h height);
       {"draw", x, y, k} is a thing from THINGS, standing on y. Both take: at, until, a, flip, rot, clip [x, y, w, h],
       moves [{at, x, y, rot, a, dur, ease}], jolts [{at, dx}] (a knock, then still)
shade  [{at, x, y, r, a}] the room goes dark except for one place
lines  [{t, at, until, x, y, w, size, align}] only the newest is on screen, so there is never more than one short line

cues   [{at, sfx}] a sound with no picture of its own

Any "at" counts from 0 at the first beat of the scene, like everywhere else. Add "sfx" next to an "at" to hear it; without one it is silent.
Sets are line drawings and are cached; people and things are lit. Busts end in the dark or behind furniture, never in mid air.
"""
import json, math
from functools import lru_cache
import skia
from . import cast, draw as D, scenes as S, shorts as V
from .draw import THEMES, clamp, draw_text, mix, out_cubic, paint, prog, rgb, stroke, surface
from .shorts import metal, poly, rect

W, H, FLOOR = 1920, 1080, 960   # the footer lives below FLOOR
PEN = 4.5


def ink(c, *pts, g="#8a8a8a", pen=PEN, a=.62): c.drawPath(poly(*pts) if pts[0] == pts[-1] else _open(pts), stroke(g, pen, a))
def _open(pts): p = skia.Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]; return p
def frame(c, x, y, w, h, r=6, fill=None, g="#8a8a8a", pen=PEN, a=.62):
    if fill: c.drawRoundRect(rect(x, y, w, h), r, r, paint(fill))
    c.drawRoundRect(rect(x, y, w, h), r, r, stroke(g, pen, a))
def down(y0, y1, a, b): return skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [rgb(a), rgb(b)])
def ease(q, kind): return q if kind == "line" else q * q if kind == "fall" else q * q * (3 - 2 * q) if kind == "walk" else out_cubic(q)


# ---------- sets: drawn once, then kept ----------
def plain(c, o, theme): pass


def kitchen(c, o, theme):
    """Window, two wall cupboards, a worktop. Each is left out unless "win" or "cup" says where it goes ("n": how many cupboards); "day" lights the window."""
    top = o.get("top", 640); x = o.get("win", -900); w, h = 430, 330; y = 120
    c.drawRect(rect(x, y, w, h), skia.Paint(Dither=True, Shader=down(y, y + h, "#3c3c3c" if o.get("day") else "#0c0c0c", "#1c1c1c" if o.get("day") else "#050505"))); frame(c, x, y, w, h); frame(c, x - 16, y - 16, w + 32, h + 32, 8, a=.34); ink(c, (x + w / 2, y), (x + w / 2, y + h)); ink(c, (x, y + h * .4), (x + w, y + h * .4)); ink(c, (x - 40, y + h + 34), (x + w + 40, y + h + 34), a=.62)
    if "cup" in o:
        for k in range(o.get("n", 2)): q = o["cup"] + k * 250; frame(c, q, 90, 240, 320, 8, "#0d0d0d", a=.42); frame(c, q + 24, 114, 192, 272, 5, a=.22, pen=3); c.drawCircle(q + (212 if k % 2 == 0 else 28), 340, 8, paint("#a0a0a0"))
    c.drawRect(rect(0, top, W, H - top), paint("#0a0a0a")); ink(c, (0, top), (W, top), g="#b0b0b0", a=.7); ink(c, (0, top + 26), (W, top + 26), a=.4)
    for q in range(-60, W, 290): frame(c, q, top + 56, 270, 420, 8, a=.24); c.drawLine(q + 100, top + 92, q + 170, top + 92, stroke("#8a8a8a", 6, .42))


def leaf(c, x, y, w, h, num=None, theme="obsidian", knob=1):
    """A closed front door."""
    frame(c, x - 22, y - 22, w + 44, h + 60, 6, "#0c0c0c", a=.5); frame(c, x, y, w, h + 40, 4, "#181818", a=.75)
    for k in range(2): frame(c, x + w * .16, y + h * (.24 if k == 0 else .58), w * .68, h * (.26 if k == 0 else .34), 4, a=.3, pen=3.5)
    c.drawCircle(x + w * (.88 if knob > 0 else .12), y + h * .54, 11, paint("#c8c8c8"))
    if num: draw_text(c, num, x, y + h * .06, w, h * .15, THEMES[theme]["head"], 72, "#d0d0d0", align="center")


def landing(c, o, theme):
    """Two front doors and the end of a banister."""
    for q in o.get("doors", [[1290, "5"]]): leaf(c, q[0], 130, 330, 830, q[1], theme)
    for x in range(-20, 400, 92): c.drawLine(x, 520 + x * .30, x, H, stroke("#8a8a8a", PEN, .38))
    c.drawLine(-40, 500, 380, 626, stroke("#0a0a0a", 34)); c.drawLine(-40, 500, 380, 626, stroke("#6e6e6e", 24)); frame(c, 366, 560, 50, 460, 10, "#1a1a1a", a=.7)


N, RUN, RISE, SX, SY = 6, 104, 41, 1030, 160   # the stairwell: three flights, seen as a cutaway


def tread(i):
    """Where step i of the whole way down is (its middle). Each flight ends on a small landing."""
    f, j = divmod(i, N + 1); x = SX + RUN * (j + .5); return (x if f % 2 == 0 else 2 * SX + RUN * (N + 1) - x), SY + RISE * (f * N + j)


def stairwell(c, o, theme):
    X0, X1 = SX, SX + RUN * (N + 1)
    for f in (2, 1, 0):
        y = SY + RISE * N * f; s = 1 if f % 2 == 0 else -1; x = X0 if s > 0 else X1; pts = [(x, y)]
        for j in range(N): pts += [(x + s * RUN * (j + 1), y + RISE * j), (x + s * RUN * (j + 1), y + RISE * (j + 1))]
        pts += [(x + s * RUN * (N + 1), y + RISE * N)]; far = pts[-1]; q = [(far[0], far[1] + 30), (x + s * RUN * N, far[1] + 30), (x, y + 44)]
        c.drawPath(poly(*pts, *q), skia.Paint(AntiAlias=True, Shader=down(y, far[1] + 40, "#242424", "#141414"))); ink(c, *q, pts[0], a=.3); ink(c, *pts, g="#c4c4c4", a=.95, pen=5.5)
        rail = [(x + s * RUN * .5, y - 96), (x + s * RUN * (N + .5), y + RISE * N - 96)]; ink(c, *rail, a=.30); [c.drawLine(x + s * RUN * (j + .5), y + RISE * j, x + s * RUN * (j + .5), y + RISE * j - 96, stroke("#8a8a8a", 3, .17)) for j in range(N + 1)]
    ink(c, (X0 - 26, 0), (X0 - 26, H), a=.5); ink(c, (X1 + 26, 0), (X1 + 26, H), a=.5)


CX, CY, CR, CH = 1010, 890, 124, 70   # the cutaway's stairs, going up to the right


def cutaway(c, o, theme):
    """A living room, a wall with a door in it, and the stairs on the other side."""
    c.drawRect(rect(880, 0, W - 880, H), paint("#070707")); pts = [(904, CY)]
    for j in range(8): pts += [(CX + CR * j, CY - CH * j), (CX + CR * j, CY - CH * (j + 1))]
    pts += [(W + 40, pts[-1][1])]; c.drawPath(poly(*pts, (W + 40, H), (904, H)), skia.Paint(AntiAlias=True, Shader=down(300, 980, "#202020", "#0c0c0c"))); ink(c, *pts, g="#c4c4c4", a=.95, pen=5.5)
    c.drawRect(rect(852, 0, 52, H), paint("#1e1e1e")); ink(c, (852, 0), (852, H), g="#b0b0b0", a=.8); ink(c, (904, 0), (904, H), g="#b0b0b0", a=.8); c.drawRect(rect(850, 250, 56, CY - 250), paint("#050505")); frame(c, 868, 250, 20, CY - 250, 3, "#303030", a=.8); c.drawCircle(858, 590, 9, paint("#c8c8c8")); c.drawCircle(898, 590, 9, paint("#c8c8c8"))
    frame(c, 90, 110, 210, 150, 4, a=.42); ink(c, (110, 240), (170, 170), (214, 216), (244, 190), (284, 240), a=.3, pen=3.5); c.drawLine(0, CY, 852, CY, stroke("#8a8a8a", PEN, .6))


def flight(c, cx, y0, y1, w0, w1, n, a=1.0):
    """Stairs going up and away from us, y0 to y1."""
    e = [(1 - (1 - k / n) ** 1.35) for k in range(n + 1)]
    for k in range(n):
        ya, yb = y0 + (y1 - y0) * e[k], y0 + (y1 - y0) * e[k + 1]; wa, wb = w0 + (w1 - w0) * e[k], w0 + (w1 - w0) * e[k + 1]; m = ya + (yb - ya) * .66; g = lambda v: mix("#050505", v, a * (1 - .5 * k / n))   # noqa: B023
        c.drawPath(poly((cx - wa / 2, ya), (cx - wa / 2, m), (cx + wa / 2, m), (cx + wa / 2, ya)), paint(g("#141414"))); c.drawPath(poly((cx - wa / 2, m), (cx - wb / 2, yb), (cx + wb / 2, yb), (cx + wa / 2, m)), paint(g("#303030"))); c.drawLine(cx - wa / 2, m, cx + wa / 2, m, stroke(g("#b8b8b8"), PEN)); c.drawLine(cx - wa / 2, ya, cx - wa / 2, m, stroke(g("#6a6a6a"), 3)); c.drawLine(cx + wa / 2, ya, cx + wa / 2, m, stroke(g("#6a6a6a"), 3))


def upstairs(c, o, theme):
    """Some stairs, and a small door at the top of them with the light on behind it."""
    cx, y, w, h = 960, 480, 150, 250; ink(c, (cx - 260, 0), (cx - 260, y), (cx - 760, H), a=.34); ink(c, (cx + 260, 0), (cx + 260, y), (cx + 760, H), a=.34)
    flight(c, cx, 1040, y, 1240, 400, 8); frame(c, cx - w / 2 - 14, y - h - 14, w + 28, h + 14, 4, "#0a0a0a", a=.6); frame(c, cx - w / 2, y - h, w, h, 3, "#1a1a1a", a=.8)
    for k in range(2): frame(c, cx - w * .32, y - h * (.88 - .45 * k), w * .64, h * .34, 3, a=.3, pen=3)
    c.drawCircle(cx + w * .36, y - h * .46, 6, paint("#c8c8c8")); c.drawRect(rect(cx - w / 2 + 3, y - 8, w - 6, 7), paint("#f4f4f4")); c.drawPath(poly((cx - w / 2, y), (cx + w / 2, y), (cx + w, y + 60), (cx - w, y + 60)), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, y), (0, y + 60)], [skia.ColorSetARGB(90, 255, 255, 255), skia.ColorSetARGB(0, 255, 255, 255)])))


def flat(c, o, theme):
    """The whole room, from the far side of it. "bare": no window and no door. "moon": it is late."""
    y = 800; ink(c, (0, y), (W, y), a=.5); ink(c, (0, y - 24), (1440 if not o.get("bare") else W, y - 24), a=.22, pen=3); x, w, h = 200, 360, 300
    if o.get("bare"): return
    c.drawRect(rect(x, 210, w, h), paint("#060606")); frame(c, x, 210, w, h, a=.5); ink(c, (x + w / 2, 210), (x + w / 2, 210 + h), a=.5); ink(c, (x - 26, 210 + h + 26), (x + w + 26, 210 + h + 26), a=.5)
    if o.get("moon"): c.drawCircle(x + 262, 290, 24, paint("#b8b8b8")); c.drawCircle(x + 272, 284, 22, paint("#060606"))
    frame(c, 1470, 250, 270, y - 250, 5, "#0a0a0a", a=.55)


def floor(c, o, theme):
    """Tiles, from low down, and a doorway with the stairs in it."""
    y = 560; vx = 960; c.drawRect(rect(0, y, W, H - y), skia.Paint(Dither=True, Shader=down(y, H, "#101010", "#262626")))
    for k in range(-14, 15): c.drawLine(vx + k * 96, y, vx + k * 400, H, stroke("#8a8a8a", 3.5, .30))
    for k in range(7): q = y + (H - y) * (k / 6) ** 1.7; c.drawLine(0, q, W, q, stroke("#8a8a8a", 3.5, .30))
    ink(c, (0, y), (W, y), a=.7); ink(c, (0, y - 40), (W, y - 40), a=.35)
    x, w = 1230, 380; c.save(); c.clipRect(rect(x, 0, w, y + 3)); c.drawRect(rect(x, 0, w, y + 3), paint("#030303")); flight(c, x + w / 2, y + 6, 90, 360, 220, 9, .85); c.restore(); ink(c, (x, 0), (x, y), g="#b0b0b0", a=.8); ink(c, (x + w, 0), (x + w, y), g="#b0b0b0", a=.8); ink(c, (x - 34, 0), (x - 34, y), a=.45); ink(c, (x + w + 34, 0), (x + w + 34, y), a=.45)


def boards(c, o, theme):
    """A plain floor, seen a little from above."""
    y = 690; c.drawRect(rect(0, y, W, H - y), skia.Paint(Dither=True, Shader=down(y, H, "#0e0e0e", "#282828"))); ink(c, (0, y), (W, y), a=.7); ink(c, (0, y - 46), (W, y - 46), a=.35)
    for k in range(-9, 10): c.drawLine(960 + k * 190, y, 960 + k * 330, H, stroke("#8a8a8a", 3.5, .22))


def doorway(c, o, theme):
    """Our own front door, open, with the landing light behind."""
    x, w = 620, 680; c.drawRect(rect(x, 60, w, H), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((x + w / 2, 420), 620, [rgb("#8c8c8c"), rgb("#4a4a4a"), rgb("#161616")], [0, .5, 1])))
    for k in range(3): frame(c, x - k * 18, 60 - k * 18, w + k * 36, H + 60, 4, g="#c0c0c0" if k == 0 else "#8a8a8a", a=.9 if k == 0 else .4)
    for k in range(3): c.drawLine(1500 + k * 110, 300, 1500 + k * 110, 336, stroke("#c0c0c0", 9, .8))   # coat pegs
    ink(c, (1440, 300), (1780, 300), a=.6)


SETS = dict(plain=plain, kitchen=kitchen, landing=landing, stairwell=stairwell, cutaway=cutaway, upstairs=upstairs, flat=flat, floor=floor, boards=boards, doorway=doorway)


@lru_cache(24)
def backdrop(name, opt, light, theme):
    s = skia.Surface(W, H); c = s.getCanvas(); c.drawImage(V._room(*light, W, H), 0, 0); SETS[name](c, json.loads(opt), theme); return s.makeImageSnapshot()


@lru_cache(1)
def dusk():
    """The foot of the picture goes dark, so busts end nowhere in particular and the footer keeps its black."""
    s = skia.Surface(W, 260); s.getCanvas().drawRect(rect(0, 0, W, 260), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 160)], [skia.ColorSetARGB(0, 4, 4, 4), rgb("#040404")]))); return s.makeImageSnapshot()


# ---------- things: fn(c, i, t, at, theme), drawn standing on (0, 0) ----------
THINGS = {}
def thing(f): THINGS[f.__name__] = f; return f


@thing
def chair(c, i, t, at, theme): S.chair(c, 0, 0, 1, theme)


@thing
def mug(c, i, t, at, theme): S.mug(c, -46, 0, theme)


@thing
def counter(c, i, t, at, theme):
    """A worktop in front of whoever is behind it, "w" wide, from its left end."""
    w = i.get("w", 800); surface(c, "raised", 0, 30, w, 420, 10, theme); surface(c, "raised", -20, 0, w + 40, 38, 12, theme); c.drawLine(-6, 2, w + 6, 2, stroke("#c4c4c4", PEN, .9))


@thing
def table(c, i, t, at, theme):
    """A small kitchen table, "w" wide. "cloth" hides what is behind it."""
    w = i.get("w", 700); h = i.get("h", 300)
    if i.get("cloth"): c.drawPath(poly((-w / 2 + 6, 8), (w / 2 - 6, 8), (w / 2 + 14, h * .8), (-w / 2 - 14, h * .8)), skia.Paint(AntiAlias=True, Shader=down(0, h * .8, "#343434", "#0e0e0e"))); [c.drawLine(q, 30, q * 1.05, h * .8 - 8, stroke("#8a8a8a", 3, .22)) for q in range(int(-w / 2) + 70, int(w / 2), 110)]; ink(c, (-w / 2 + 6, 20), (-w / 2 - 14, h * .8), (w / 2 + 14, h * .8), (w / 2 - 6, 20), a=.5)
    for q in (-w / 2 + 40, w / 2 - 66): surface(c, "raised", q, 24 if not i.get("cloth") else h * .8, 26, h - (24 if not i.get("cloth") else h * .8), 8, theme, 1, .5); c.drawLine(q + 1, h * .8 if i.get("cloth") else 32, q + 1, h - 4, stroke("#8a8a8a", 3, .5))
    surface(c, "raised", -w / 2, 0, w, 30, 12, theme); c.drawLine(-w / 2 + 12, 1, w / 2 - 12, 1, stroke("#c4c4c4", PEN, .9))


@thing
def toaster(c, i, t, at, theme):
    p = prog(t, at(i["pop"]), .5) if "pop" in i else 0; up = 64 * math.sin(min(p * 1.5, .5) * math.pi) + 44 * math.sin(math.pi * clamp((p - .1) / .7)) * (0 < p < 1)
    for x in (-62, 58): q = skia.Path(); q.addRoundRect(rect(x - 52, -232 - up, 104, 150), 26, 26); metal(c, q, -300, -120, .28)
    S.toaster(c, theme)


@thing
def street(c, i, t, at, theme):
    """The window and the car, from the Short. Its left top corner stands on the point."""
    c.translate(-330, -150); V.street(c, theme, out_cubic(prog(t, at(i.get("come", 0)) - .3, 1.3)), 1 - prog(t, at(i["off"]), .12) if "off" in i else 1)


@thing
def mess(c, i, t, at, theme):
    """The Short's table, without its chair. "gone": when the mugs, the plates, the jumper and the crisps go."""
    c.translate(-540, -1010); V.table(c, theme); V.mess(c, theme, [prog(t, at(g), .32) for g in i.get("gone", [99] * 4)], False)


@thing
def peephole(c, i, t, at, theme): c.translate(-540, -600); V.peephole(c, {}, t, at, theme, None)


@thing
def lamp(c, i, t, at, theme): c.translate(-540, -370); c.drawLine(540, -600, 540, 10, stroke("#6a6a6a", 4)); V.pendant(c)


@thing
def soup(c, i, t, at, theme):
    if i.get("steam", True): c.save(); c.scale(.34, .34); c.translate(-540, -1010); V.steam(c, 400, 740, t); c.restore()
    c.drawOval(rect(-98, -92, 196, 26), paint("#d8d8d8")); c.drawOval(rect(-86, -88, 172, 18), paint("#6a6a6a")); S.dish(c, theme)


@thing
def pie(c, i, t, at, theme):
    """Under glass, on a stand. The one he wanted."""
    metal(c, poly((-30, -40), (30, -40), (60, 0), (-60, 0)), -40, 10, .4); surface(c, "silver", -170, -58, 340, 22, 11, theme, 1, .4)
    p = skia.Path(); p.moveTo(-118, -58); p.lineTo(-138, -112); p.quadTo(0, -206, 138, -112); p.lineTo(118, -58); p.close(); metal(c, p, -190, -40, .22); c.drawPath(cast.curve([(-138, -112), (-104, -98), (-70, -112), (-35, -98), (0, -112), (35, -98), (70, -112), (104, -98), (138, -112)]), stroke("#0a0a0a", 6))
    for x in (-40, 0, 40): c.drawLine(x, -154, x * 1.15, -132, stroke("#0a0a0a", 6))
    g = skia.Path(); g.moveTo(-160, -58); g.lineTo(-160, -150); g.cubicTo(-160, -290, 160, -290, 160, -150); g.lineTo(160, -58); c.drawPath(g, stroke("#d8d8d8", PEN, .8)); c.drawCircle(0, -268, 13, paint("#c8c8c8")); c.drawPath(cast.curve([(-134, -120), (-132, -170), (-100, -214)]), stroke("#ffffff", 7, .5))


@thing
def seat(c, i, t, at, theme):
    """The back of a sofa ("back": true), or the cushion in front of whoever is on it."""
    w = i.get("w", 760)
    if i.get("back"): surface(c, "raised", -w / 2, -430, w, 440, 70, theme); return
    surface(c, "raised", -w / 2 + 70, -130, w - 140, 150, 34, theme); [surface(c, "raised", q, -250, 130, 280, 56, theme) for q in (-w / 2 - 30, w / 2 - 100)]


@thing
def parapet(c, i, t, at, theme):
    w = i.get("w", 900); surface(c, "raised", 0, 30, w, 460, 6, theme); surface(c, "silver", -10, 0, w + 20, 34, 12, theme, 1, .4)


@thing
def bags(c, i, t, at, theme):
    """Carrier bags, hung from one point. "n" of them; they sway, and stop when he does."""
    n = i.get("n", 4)
    for j in range(n):
        s = (j - (n - 1) / 2); c.save(); c.rotate(-s * 17 + 1.5 * math.sin(t * 2.2 + j)); y = 74 + (j % 2) * 42; h = 230
        for q in (-1, 1): c.drawPath(cast.curve([(q * 6, 0), (q * 34, y * .5), (q * 52, y + 6)]), stroke("#d0d0d0", 8))
        p = skia.Path(); p.moveTo(-82, y); p.lineTo(82, y); p.quadTo(108, y + h * .6, 94, y + h); p.quadTo(0, y + h + 22, -94, y + h); p.quadTo(-108, y + h * .6, -82, y); p.close(); metal(c, p, y - 40, y + h + 60, (.10, .42, .22, .5)[j % 4])
        for a, b in ((-44, 40), (10, 70), (48, 30)): c.drawLine(a, y + 34, a * 1.2, y + 34 + b, stroke("#0a0a0a", 4, .4))
        c.restore()


@lru_cache(8)
def _onion(size, theme):
    """The cast's onion in the accent: one warm thing to follow down the stairs."""
    k = size / 640; s = skia.Surface(int(480 * k) + 8, size + 8); c = s.getCanvas(); c.scale(k, k); c.translate(-220 + 4 / k, -16 + 4 / k); cast.bulb(cast.Pen(c), max(1, 120 / size)); ac = THEMES[theme]["accent"]
    c.drawPaint(skia.Paint(Color=rgb(mix(ac, "#ffffff", .10)), BlendMode=skia.BlendMode.kModulate)); return s.makeImageSnapshot()


def bulb(c, size, theme): im = _onion(size * 2, theme); c.drawImageRect(im, rect(-im.width() / 4, -im.height() / 2 + 3, im.width() / 2, im.height() / 2), D.SAMPLING)


@thing
def onion(c, i, t, at, theme):
    """With "down": [from, to] it goes down the stairwell, one step at a time."""
    z = i.get("size", 100)
    if "down" not in i: bulb(c, z, theme); return
    n = (N + 1) * 3 - 1; a, b = at(i["down"][0]), at(i["down"][1]); u = (t - a) / (b - a) * (n + 1); j = math.floor(u)
    if u < 0 or j > n: return
    q = u - j; x1, y1 = tread(j); x0, y0 = tread(j - 1) if j else (x1 - 190, y1 - 60); y1, y0 = y1 - 2, y0 - 2; hop = 58 if y1 != y0 else 40; x = x0 + (x1 - x0) * q; y = y0 + (y1 - y0) * q * q - 4 * hop * q * (1 - q); sq = 1 - .16 * max(0, 1 - min(q, 1 - q) / .13); turn = 24 * math.sin(u * math.pi) * (1 if j // (N + 1) % 2 == 0 else -1)
    c.translate(x, y); c.scale(2 - sq, sq); c.rotate(turn * math.sin(math.pi * q), 0, -z / 2); bulb(c, z, theme)


@thing
def palm(c, i, t, at, theme):
    """A hand held out flat, sleeve and all, with something on it."""
    sl = cast.curve([(120, 20), (120, 20), (250, 60), (420, 190), (420, 190), (330, 330), (330, 330), (190, 190), (84, 118), (84, 118)], True); c.drawPath(sl, skia.Paint(AntiAlias=True, Shader=down(0, 330, "#4a4a4a", "#141414"))); c.drawPath(sl, stroke("#0a0a0a", 7))
    h = cast.curve([(-150, -22), (-168, -2), (-140, 14), (-90, 22), (-50, 48), (10, 84), (84, 112), (84, 112), (124, 24), (124, 24), (70, 6), (20, 2), (-40, -8), (-100, -16)], True); metal(c, h, -40, 420); c.drawPath(cast.curve([(-86, 22), (-40, 24), (4, 34)]), stroke("#0a0a0a", 5)); c.drawPath(cast.curve([(-60, 42), (-20, 44), (16, 54)]), stroke("#0a0a0a", 5))
    if i.get("hold") == "onion": c.translate(-26, 4); c.rotate(-5, 0, 0); bulb(c, i.get("size", 230), theme)


# legs, from the knee down: people we hear, or only half see
def leg(c, hip, foot, kind, back):
    (hx, hy), (fx, fy, r) = hip, foot; an = (fx - 14, fy - 40); mx, my = (hx + an[0]) / 2 + 30, (hy + an[1]) / 2; g = "#3c3c3c" if kind != "lady" else "#8c8c8c"; g = mix(g, "#000000", .45 if back else 0); w = 74 if kind != "lady" else 44
    p = skia.Path(); p.moveTo(hx, hy); p.quadTo(mx, my, *an); sh = lambda v, a=255: skia.GradientShader.MakeLinear([(0, hy), (0, hy + (an[1] - hy) * .62)], [rgb(v, 0), rgb(v, a)])   # noqa: E731
    for v, q in (("#b4b4b4" if not back else "#5a5a5a", w + 8), (g, w)): c.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=q, Shader=sh(v)))
    c.save(); c.translate(fx, fy); c.rotate(r)
    if kind == "lady":
        q = skia.Path(); q.moveTo(-52, -52); q.cubicTo(-40, -34, -10, -30, 14, -34); q.cubicTo(44, -30, 70, -20, 72, -4); q.lineTo(10, -2); q.cubicTo(-10, -8, -24, -18, -30, -18); q.lineTo(-36, 0); q.lineTo(-52, 0); q.close(); metal(c, q, -60, 20, .30 if back else .05)
    else: c.translate(16, 0); c.scale(.25, .25); V.shoe(c, .55 if back else .12)
    c.restore()


def legs(c, hip, a, b, kind): leg(c, (hip[0] - 8, hip[1]), b, kind, True); leg(c, (hip[0] + 6, hip[1]), a, kind, False)


@thing
def climber(c, i, t, at, theme):
    """Somebody on the cutaway's stairs: "steps" [seconds in beats], "by" how many steps at a time, then they stand still."""
    by = i.get("by", 1); T = [at(q) for q in i["steps"]]; d = i.get("dur", .5); f = [i.get("from", 0) - by, i.get("from", 0)]; pos = []
    def spot(n): n = max(n, -2); return CX + CR * (n - .42), CY - CH * max(n, 0)
    cur = [spot(f[0]) + (0,), spot(f[1]) + (0,)]
    for k, a in enumerate(T):
        w = k % 2; q = prog(t, a - d, d); n0, n1 = f[w], f[w] + 2 * by; f[w] = n1; x0, y0 = spot(n0); x1, y1 = spot(n1)
        if q > 0: e = q * q * (3 - 2 * q); cur[w] = (x0 + (x1 - x0) * e, y0 + (y1 - y0) * out_cubic(min(1, q * 1.25)) - 34 * math.sin(math.pi * q), 14 * math.sin(math.pi * q))
    hx = (cur[0][0] + cur[1][0]) / 2 + 10; hy = (cur[0][1] + cur[1][1]) / 2 - i.get("tall", 330); legs(c, (hx, hy), cur[0], cur[1], i.get("kind", "man"))
    if i.get("keys"):
        c.save(); c.translate(hx + 74, hy + 96); c.rotate(12 * math.sin(t * 5.2)); c.drawCircle(0, 0, 17, stroke("#e8e8e8", 5))
        for r in (-24, 6, 34): c.save(); c.rotate(r); c.drawLine(0, 18, 0, 66, stroke("#e8e8e8", 7)); c.drawLine(0, 62, 11, 62, stroke("#e8e8e8", 6)); c.drawLine(0, 50, 9, 50, stroke("#e8e8e8", 6)); c.restore()
        c.restore()


@thing
def walker(c, i, t, at, theme):
    """Legs on a flat floor. "go": [{at, x, dur}] walks them there; standing still otherwise."""
    x = i.get("x0", 0); dist = 0; S_ = 190
    for m in i.get("go", []): q = ease(prog(t, at(m["at"]), m["dur"]), "walk"); dist += abs(m["x"] - x) * q; x += (m["x"] - x) * q
    ph = dist / (2 * S_); left = [math.pi * 2 * ph, math.pi * 2 * ph + math.pi]; amp = min(1, dist / 80) * (1 - clamp((prog(t, at(i["go"][-1]["at"]), i["go"][-1]["dur"]) - .9) / .1) if i.get("go") else 0)
    f = [(x + (S_ / 2 * math.cos(a)) * amp + (42 if n else -42) * (1 - amp), -46 * max(0, -math.sin(a)) * amp - (12 if n else 0), 12 * max(0, -math.sin(a)) * amp) for n, a in enumerate(left)]; legs(c, (x - 6, -i.get("tall", 400)), f[0], f[1], i.get("kind", "man"))


# the spoon
def spoon_shape(c, k=0.0):
    p = skia.Path(); p.moveTo(-60, -7); p.cubicTo(20, -10, 120, -13, 158, -11); p.quadTo(172, 0, 158, 11); p.cubicTo(120, 13, 20, 10, -60, 7); p.cubicTo(-84, 40, -176, 40, -178, 0); p.cubicTo(-176, -40, -84, -40, -60, -7); p.close(); metal(c, p, -44, 60, k); c.drawPath(cast.curve([(-160, -4), (-140, -22), (-104, -24)]), stroke("#ffffff", 5, .9))


@thing
def spoon(c, i, t, at, theme):
    """Falls to (0, 0) at "drop", bounces twice, lies where it fell."""
    a = at(i["drop"]); q = t - a
    if q < 0: return
    fall, b1, b2 = .36, .40, .22; u = q - fall; land = clamp(u / (b1 + b2)); y = -900 * (1 - (q / fall) ** 2) if u < 0 else -150 * 4 * (u / b1) * (1 - u / b1) if u < b1 else -44 * 4 * ((u - b1) / b2) * (1 - (u - b1) / b2) if u < b1 + b2 else 0
    turn = -74 + 40 * q / fall if u < 0 else -34 - 326 * out_cubic(land)   # one lazy turn, and flat
    for d, s in ((0, 1), (b1, .45)):   # the noise: thin rings on the tiles
        r = prog(u, d, .8)
        if 0 < r < 1: [c.drawOval(rect(-R, -R * .24, 2 * R, R * .48), stroke("#ffffff", 3.5, .55 * s * (1 - r))) for R in (130 + 420 * s * out_cubic(r), 90 + 260 * s * out_cubic(r))]
    c.drawOval(rect(-190, -6, 380, 30), paint("#000000", .5 * clamp(1 + y / 300))); c.translate(0, y); c.scale(1, 1 - .38 * land); c.rotate(turn); spoon_shape(c)


@thing
def marks(c, i, t, at, theme):
    """Where four legs stood for three years: pale rings the floor never forgot."""
    for x, y, s in ((-108, 0, 1), (108, 0, 1), (-79, -36, .8), (79, -36, .8)): c.drawOval(rect(x - 22 * s, y - 8 * s, 44 * s, 16 * s), paint("#0a0a0a", .9)); c.drawOval(rect(x - 22 * s, y - 8 * s, 44 * s, 16 * s), stroke("#e8e8e8", 3, .9))


@thing
def inches(c, i, t, at, theme):
    """A dimension line, "w" long."""
    p = out_cubic(prog(t, at(i.get("at", 0)), .5)); w = i["w"] * p; q = stroke("#e8e8e8", PEN, .95); c.drawLine(0, 0, w, 0, q); c.drawLine(0, -16, 0, 16, q); c.drawLine(w, -16, w, 16, q)


@thing
def door(c, i, t, at, theme):
    """A door leaf on its left or right hinge, "w" by "h", standing on y. "swing": [{at, open, dur}] with open 0 to 1."""
    o = i.get("open", 0); w, h = i["w"], i["h"]
    for m in i.get("swing", []): o += (m["open"] - o) * ease(prog(t, at(m["at"]), m.get("dur", .6)), "walk")
    if o < .98: v = w * math.cos(o * math.pi / 2); d = 60 * o; s = 1 if i.get("hinge") != "right" else -1
    else: v, d, s = w * .06, 60, 1 if i.get("hinge") != "right" else -1
    p = poly((0, -h), (s * v, -h - d), (s * v, d * .8), (0, 0)); c.drawPath(p, skia.Paint(AntiAlias=True, Shader=down(-h, 0, mix("#1c1c1c", "#4a4a4a", o), "#121212"))); c.drawPath(p, stroke("#b0b0b0", PEN, .85)); c.drawCircle(s * v * .86, -h * .47, 10, paint("#c8c8c8"))


# ---------- the scene ----------
def place(i, t, at):
    """Where something is now: its start, plus every move that has begun, plus any knock."""
    v = {k: i.get(k, d) for k, d in (("x", 0), ("y", 0), ("rot", 0), ("a", 1))}
    for m in i.get("moves", []):
        q = ease(prog(t, at(m["at"]), m.get("dur", .5)), m.get("ease"))
        for k in v:
            if k in m: v[k] += (m[k] - v[k]) * q
    for j in i.get("jolts", []):
        q = t - at(j["at"])
        if 0 <= q < .9: v["x"] += j.get("dx", 30) * math.exp(-q * 5.5) * math.cos(q * 24); v["rot"] += j.get("dx", 30) * .11 * math.exp(-q * 5.5) * math.cos(q * 24 - .5)
    return v


def put(c, i, t, at, theme):
    if t < at(i.get("at", 0)) and i.get("at", 0) > 0 or "until" in i and t >= at(i["until"]): return
    v = place(i, t, at)
    if v["a"] <= .003: return
    if v["a"] < 1: c.saveLayerAlpha(None, int(255 * clamp(v["a"])))
    c.save()
    if "clip" in i: c.clipRect(rect(*i["clip"]))
    c.translate(v["x"], v["y"])
    if v["rot"]: c.rotate(v["rot"])
    if "wojak" in i: n, _ = S.pick(i["wojak"], at, t); h = i["h"]; D.figure(c, n, theme, -h * .75, -h, h * 1.5, h, t, -1, flip=bool(i.get("flip")), fill=1.0)
    else: k = i.get("k", 1); c.scale(-k if i.get("flip") else k, k); THINGS[i["draw"]](c, i, t, at, theme)
    c.restore()
    if v["a"] < 1: c.restore()


def scene(c, s, t, at, theme, W_, H_, T):
    th = THEMES[theme]; shots = s.get("shots") or [s]; n = max([k for k, q in enumerate(shots) if t >= at(q.get("at", 0)) - 1e-6] or [0]); q = shots[n]; t0 = at(q.get("at", 0)) if n else 0; t1 = at(shots[n + 1]["at"]) if n + 1 < len(shots) else at(len(s["say"]))
    z0, z1, zx, zy = q.get("zoom", [1, 1, 960, 500]); z = z0 + (z1 - z0) * clamp((t - t0) / max(t1 - t0, .1))
    c.save(); c.clipRect(rect(0, 0, W, H)); c.translate(zx, zy); c.scale(z, z); c.translate(-zx, -zy); light = tuple(q.get("light", [900, 420, 1150, 44])); c.drawImage(backdrop(q.get("set", "plain"), json.dumps(q.get("opt", {}), sort_keys=True), light, theme), 0, 0, D.SAMPLING if z != 1 else skia.SamplingOptions())
    for i in q["put"]: put(c, i, t, at, theme)
    for h in q.get("shade", []):
        p = out_cubic(prog(t, at(h["at"]), h.get("dur", 1.2))) * h.get("a", .8)
        if p > 0: c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((h["x"], h["y"]), h["r"], [skia.ColorSetARGB(0, 4, 4, 4), skia.ColorSetARGB(int(110 * p), 4, 4, 4), skia.ColorSetARGB(int(255 * p), 4, 4, 4)], [.35, .65, 1])))
    c.restore(); c.drawImage(dusk(), 0, q.get("dusk", 830)); c.drawRect(rect(0, q.get("dusk", 830) + 250, W, H), paint("#040404"))
    for l in [l for l in q.get("lines", []) if t >= at(l.get("at", 0)) - 1e-6][-1:]:
        out = 1 - prog(t, at(l["until"]), .3) if "until" in l else 1; r = 1 if l.get("at", 0) <= 0 else prog(t, at(l["at"]), l.get("dur", .45))
        if out > 0: draw_text(c, l["t"], l.get("x", 1040), l.get("y", 130), l.get("w", 800), l.get("h", 260), th["head"], l.get("size", 108), "silver", th["accent"], l.get("align", "left"), "top", r, out, lead=1.12)
