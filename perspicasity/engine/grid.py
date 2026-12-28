"""The second thumbnail: a few named things on black glass. Optional, from "thumb_b" in episode.json.

"thumb_b": {"title": "lost feelings", "wide": 2, "tiles": [{"t": "banana?", "art": "banana", "hot": true}, ...]}
title  2 to 4 words in the first cell; "wide": how many of the four columns it takes     tiles  fill the other cells in order
t      the label, one or two short lines     wide  2 for the tile worth most room     art  a drawing from ART, or "wojak": a face
hot    this drawing carries the accent. Once per grid, and never on something that would give the answer away

Labels sit at the top because YouTube prints the length over the bottom right corner. Judge it at 246x138: a label
under 42 px is gone at that size, so shorten the label before you shrink it.
"""
import math

import skia

from . import cast
from . import draw as D
from . import scenes as S
from .draw import THEMES, mix, paint, rgb, stroke, surface
from .shorts import light, metal, poly

W, H, M, G, COLS, LABEL = 1280, 720, 28, 18, 4, 43
INK = "#0a0a0a"
rect = skia.Rect.MakeXYWH


def lit(c, p, y0, y1, hot, k=0.0):
    """Silver, or the accent, lit from above, with the ink edge the characters have."""
    if not hot: metal(c, p, y0, y1, k); return
    c.drawPath(p, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [rgb(mix(hot, "#ffffff", .10)), rgb(hot), rgb(mix(hot, "#000000", .30))]))); c.drawPath(p, stroke(INK, 6))


def box(x, y, w, h, r): p = skia.Path(); p.addRoundRect(rect(x, y, w, h), r, r); return p


def oval(x, y, w, h): p = skia.Path(); p.addOval(rect(x, y, w, h)); return p


# ---------- drawings: each fills its own w x h, origin top left ----------
def banana(c, theme, hot):
    c.translate(338, 312); c.rotate(-8); p = skia.Path(); p.moveTo(-330, -190); p.cubicTo(-300, 120, 20, 300, 340, 110); p.lineTo(352, 60); p.cubicTo(150, 120, -130, 20, -236, -226); p.lineTo(-262, -300); p.lineTo(-318, -286); p.close(); lit(c, p, -300, 260, hot)
    c.drawPath(cast.curve([(-282, -190), (-190, 20), (-20, 140), (150, 158), (320, 100)]), stroke(INK, 6, .45)); c.drawPath(poly((336, 112), (354, 58), (318, 70), (306, 126)), paint("#1c1c1c")); c.drawPath(poly((-262, -300), (-318, -286), (-312, -252), (-254, -266)), paint("#1c1c1c"))


def cupboard(c, theme, hot):
    """Somebody is deciding how long to stay in there."""
    metal(c, box(0, 0, 300, 400, 14), -40, 620, .62); c.drawRect(rect(24, 24, 252, 376), paint("#000000"))
    for x in (178, 232): c.drawOval(rect(x - 21, 116, 42, 50), paint("#ffffff")); c.drawCircle(x - 7, 143, 11, paint(INK))
    metal(c, poly((24, 24), (138, 50), (138, 400), (24, 400)), -60, 560); c.drawPath(poly((48, 66), (116, 80), (116, 206), (48, 206)), stroke(INK, 5, .4)); c.drawPath(poly((48, 236), (116, 236), (116, 372), (48, 372)), stroke(INK, 5, .4)); c.drawCircle(122, 222, 9, paint(INK))


def unsent(c, theme, hot):
    """A long message, and what was sent instead."""
    c.drawRoundRect(rect(4, 4, 330, 176), 46, 46, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=8, Color=rgb("#a8a8a8"), PathEffect=skia.DashPathEffect.Make([22, 16], 0)))
    for i, w in enumerate((240, 206, 150)): c.drawLine(48, 50 + i * 42, 48 + w, 50 + i * 42, stroke("#8a8a8a", 13))
    p = skia.Op(box(60, 204, 350, 132, 56), poly((320, 300), (396, 280), (412, 362)), skia.PathOp.kUnion_PathOp); metal(c, p, 180, 420); D.draw_text(c, "haha yeah", 72, 202, 326, 132, "Poppins-SemiBold", 57, INK, align="center")


def photo(c, theme, hot):
    c.translate(24, 26); c.rotate(-5); metal(c, box(0, 0, 330, 380, 10), -60, 700); c.save(); c.clipRect(rect(26, 26, 278, 278)); c.drawPaint(paint("#4a4a4a")); D.figure(c, "cast:mum_young:happy", theme, 26, 26, 278, 278, 9, 0, fill=1.0); c.restore()


def mugs(c, theme, hot):
    """Four mugs, and paper nobody has filed."""
    metal(c, box(-10, 322, 420, 24, 8), 300, 420, .55); c.save(); c.translate(100, 326); c.rotate(12); metal(c, poly((-60, 0), (50, 0), (62, 84), (-48, 84)), -10, 160, .12); [c.drawLine(-34 + i * 4, 24 + i * 20, 24 + i * 4, 24 + i * 20, stroke(INK, 5, .45)) for i in range(3)]; c.restore()
    for i, r in enumerate((-2, 4, -5, 2, -7, 5)): c.save(); c.translate(104 + 9 * math.sin(i * 2.2), 308 - i * 25); c.rotate(r); metal(c, box(-92, -13, 184, 27, 4), -34, 34, .42 * (i % 2)); c.restore()
    for x, y, k, f in ((48, 172, 1.18, 0), (218, 324, 1.3, 0), (222, 172, 1.18, 0)): S.mug(c, x, y, theme, 1, k, f)


def moon(c, theme, hot):
    a, b = oval(0, 0, 330, 330), oval(104, -44, 300, 300); lit(c, skia.Op(a, b, skia.PathOp.kDifference_PathOp), 0, 380, hot)
    for x, y, r in ((286, 60, 13), (214, 132, 8), (330, 156, 9)): c.drawPath(poly((x, y - 2.4 * r), (x + .6 * r, y - .6 * r), (x + 2.4 * r, y), (x + .6 * r, y + .6 * r), (x, y + 2.4 * r), (x - .6 * r, y + .6 * r), (x - 2.4 * r, y), (x - .6 * r, y - .6 * r)), paint("#e8e8e8"))


def lens(c, theme, hot):
    c.save(); c.translate(150, 150); c.rotate(45); metal(c, box(140, -14, 60, 28, 6), -40, 40, .5); metal(c, box(180, -27, 160, 54, 24), -60, 60, .3); c.restore(); metal(c, oval(0, 0, 300, 300), -20, 340); c.drawOval(rect(34, 34, 232, 232), paint("#101010")); c.drawOval(rect(34, 34, 232, 232), stroke(INK, 5))
    D.draw_text(c, "?", 34, 30, 232, 232, "Poppins-SemiBold", 190, "#ffffff", align="center"); c.drawArc(rect(54, 54, 192, 192), 190, 56, False, stroke("#ffffff", 9, .35))


def alone(c, theme, hot):
    c.drawPath(poly((150, 0), (210, 0), (370, 420), (-10, 420)), skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 420)], [D.W_(.30), D.W_(.05)]))); c.drawOval(rect(-10, 392, 380, 56), paint("#ffffff", .10)); S.chair(c, 180, 420, .92, theme)


def skull(c, theme, hot):
    """It has heard this one."""
    top = cast.curve([(150, 0), (270, 40), (306, 150), (276, 236), (236, 258), (64, 258), (24, 236), (-6, 150), (30, 40)], True); metal(c, cast.union(top, box(62, 220, 176, 124, 34)), -20, 460)
    for x in (88, 212): c.drawPath(cast.curve([(x - 44, 172), (x - 30, 122), (x + 30, 122), (x + 44, 172), (x + 26, 160), (x - 26, 160)], True), paint(INK))   # laughing eyes
    c.drawPath(poly((150, 184), (170, 222), (130, 222)), paint(INK)); g = skia.Path(); g.moveTo(74, 248); g.quadTo(150, 276, 226, 248); g.quadTo(218, 326, 150, 326); g.quadTo(82, 326, 74, 248); g.close(); c.drawPath(g, paint(INK)); c.save(); c.clipPath(g, skia.ClipOp.kIntersect, True)
    for i in range(5): c.drawRoundRect(rect(80 + i * 29, 244, 24, 42), 6, 6, paint("#f0f0f0"))
    c.restore()


def selves(c, theme, hot):
    """One man, both ends of the conversation."""
    D.figure(c, "happy_smiling", theme, -74, 10, 330, 350, 9, 0, fill=1.02); D.figure(c, "listening_attentive", theme, 194, 10, 330, 350, 9, 0, flip=True, fill=1.02)


def pelican(c, theme, hot):
    neck = cast.curve([(66, 430), (66, 430), (30, 330), (70, 240), (52, 150), (70, 60), (140, 26), (206, 60), (214, 124), (176, 190), (188, 280), (250, 350), (262, 430), (262, 430)], True); metal(c, neck, 0, 620)
    pouch = skia.Path(); pouch.moveTo(196, 116); pouch.lineTo(470, 146); pouch.cubicTo(430, 250, 330, 330, 246, 290); pouch.cubicTo(200, 262, 186, 190, 196, 116); pouch.close(); metal(c, pouch, 90, 420, .42)
    bill = skia.Path(); bill.moveTo(190, 78); bill.quadTo(340, 92, 486, 132); bill.quadTo(496, 160, 470, 160); bill.quadTo(330, 136, 194, 134); bill.close(); metal(c, bill, 60, 220, .08)
    c.drawCircle(154, 92, 15, paint(INK)); c.drawCircle(159, 87, 5, paint("#ffffff")); c.drawPath(cast.curve([(74, 62), (36, 40), (4, 50)]), stroke("#d0d0d0", 10)); c.drawPath(cast.curve([(80, 48), (54, 16), (22, 12)]), stroke("#d0d0d0", 10))


def pie(c, theme, hot):
    """The last pie, and two forks."""
    def fork(x, r):
        c.save(); c.translate(x, 0); c.rotate(r); p = cast.union(box(-11, 130, 22, 210, 11), box(-42, 84, 84, 62, 28), *[box(-42 + i * 31, 0, 22, 120, 10) for i in range(3)]); metal(c, p, -20, 420); c.restore()
    fork(150, -9); fork(260, 9)
    metal(c, poly((44, 262), (366, 262), (322, 368), (88, 368)), 240, 460, .55); [c.drawLine(92 + i * 45, 288, 108 + i * 39, 352, stroke(INK, 5, .4)) for i in range(6)]
    top = skia.Path(); top.moveTo(34, 250); top.cubicTo(70, 150, 340, 150, 376, 250); top.close(); metal(c, top, 160, 330)
    for x, r in ((150, 14), (205, 0), (260, -14)): c.save(); c.translate(x, 212); c.rotate(r); c.drawLine(0, -13, 0, 13, stroke(INK, 9)); c.restore()
    for i in range(9): metal(c, oval(8 + i * 43, 232, 52, 42), 222, 300, .10)


def mop(c, theme, hot):
    c.translate(0, 32)
    c.save(); c.translate(172, 0); c.rotate(8); metal(c, box(-14, -30, 28, 250, 12), -60, 420, .2); c.restore()
    for i in (0, 6, 1, 5, 2, 4, 3):   # wet string: heavy, curling at the ends
        d = i - 3; q = cast.curve([(140 + d * 15, 206), (140 + d * 34, 262), (140 + d * 42, 322), (140 + d * 40 + 10, 372 + 8 * (i % 2))]); c.drawPath(q, stroke(INK, 46)); c.drawPath(q, stroke(("#f4f4f4", "#bdbdbd")[i % 2], 34)); c.drawPath(q, stroke(INK, 3, .35))
    metal(c, box(74, 182, 132, 46, 18), 160, 270, .6)


def flag(c, theme, hot):
    metal(c, box(0, 0, 24, 356, 12), 0, 460, .5); n = 24; wv = lambda i: 20 * math.sin(i * .42 - 1) * i / n; p = skia.Path(); p.moveTo(24, 22)
    for i in range(n + 1): p.lineTo(24 + 360 * i / n, 22 + wv(i))
    for i in range(n, -1, -1): p.lineTo(24 + 360 * i / n, 250 + wv(i))
    p.close(); c.drawPath(p, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(24, 0), (204, 24)], [rgb("#ffffff"), rgb("#bcbcbc"), rgb("#ffffff")], None, skia.TileMode.kRepeat))); c.drawPath(p, stroke(INK, 6))


def goat(c, theme, hot):
    """On the bus, with its nose on the bell. The bell is the only thing lit."""
    c.save(); c.clipRect(rect(-700, -400, 1400, 820))
    c.translate(0, 80)
    for i in range(8): x = -570 + i * 180; h = 120 + 60 * abs(math.sin(i * 2.3)); c.drawPath(poly((x, 340), (x, 340 - h), (x + 80, 290 - h), (x + 160, 340 - h), (x + 160, 340)), paint("#1b1b1b")); [c.drawRoundRect(rect(x + 34 + j * 58, 366 - h, 30, 38), 4, 4, paint("#6a6a6a" if (i * 3 + j) % 4 == 0 else "#2a2a2a")) for j in range(2)]
    D.figure(c, "cast:goat:bell", theme, 40, -30, 420, 370, 9, 0, fill=1.0); nx, ny = cast.GOAT_NOSE; x, y = 40 + (420 - 415) / 2 + 415 * nx, -30 + 370 * ny; c.restore(); c.translate(0, 80)
    surface(c, "silver", x + 46, -500, 22, 1000, 11, theme, 1, .4); surface(c, "raised", x + 2, y - 62, 110, 124, 24, theme, 1, .6); lit(c, oval(x + 17, y - 40, 80, 80), y - 40, y + 60, hot)


ART = {"banana": (banana, 700, 540), "cupboard": (cupboard, 300, 400), "unsent": (unsent, 414, 364), "photo": (photo, 380, 420), "mugs": (mugs, 400, 412), "moon": (moon, 350, 330), "lens": (lens, 400, 400), "alone": (alone, 360, 430), "skull": (skull, 300, 344),
           "selves": (selves, 450, 360), "pelican": (pelican, 490, 430), "pie": (pie, 410, 370), "mop": (mop, 290, 424), "flag": (flag, 390, 356), "goat": (goat, 505, 420)}
BLEED = ("selves", "pelican", "goat", "cupboard")   # these stand on the bottom edge of the tile


def tile(c, q, x, y, w, h, theme, size):
    th = THEMES[theme]; surface(c, "raised", x, y, w, h, 30, theme, 1, .7); c.save(); c.clipRRect(skia.RRect.MakeRectXY(rect(x + 2, y + 2, w - 4, h - 4), 28, 28), skia.ClipOp.kIntersect, True)
    light(c, x + w / 2, y + h * .66, w * .62, .13); wide = q.get("wide", 1) > 1; tw = w * .6 if wide else w - 30; lines = len(D.layout(q["t"], "Poppins-SemiBold", size, tw)); top = y + 16 + lines * size * 1.08 + 10
    if "wojak" in q: D.figure(c, q["wojak"], theme, x, top, w, y + h - top, 9, 0, fill=q.get("fill", 1.0), flip=bool(q.get("flip")))
    else:
        fn, aw, ah = ART[q["art"]]; base = q["art"] in BLEED; room = y + h - top - (0 if base else 22)
        if wide: top = y; room = h; right = x + w - 36   # a wide tile has room beside its label
        k = min((w - (0 if base else 44)) / aw, room / ah); c.translate(right - aw * k if wide else x + (w - aw * k) / 2, top + (room - ah * k if base else (room - ah * k) / 2)); c.scale(k, k); fn(c, theme, th["accent"] if q.get("hot") else None)
    c.restore(); D.draw_text(c, q["t"], x + 19, y + 14, tw, lines * size * 1.08 + 4, "Poppins-SemiBold", size, "#ffffff", lead=1.08)


def thumbnail_b(e, path):
    t = e["thumb_b"]; theme = t.get("theme", e["theme"]); s = skia.Surface(W, H); c = s.getCanvas(); c.drawImage(D.background(theme, W, H), 0, 0); cw, ch = (W - 2 * M - (COLS - 1) * G) / COLS, (H - 2 * M - G) / 2; n = 0
    for q in [{"wide": t.get("wide", 1)}] + t["tiles"]:
        k = q.get("wide", 1); x, y, w = M + n % COLS * (cw + G), M + n // COLS * (ch + G), k * cw + (k - 1) * G; n += k
        if "t" in q: tile(c, q, x, y, w, ch, theme, t.get("label", LABEL))
        else: D.draw_text(c, t["title"], x + 8, y, w - 16, ch, "Poppins-SemiBold", t.get("size", 150), "#ffffff", THEMES[theme]["accent"], lead=1.0)
    if n != 2 * COLS: raise ValueError(f"thumb_b fills {n} of {2 * COLS} cells")
    s.makeImageSnapshot().save(str(path), skia.kPNG)
