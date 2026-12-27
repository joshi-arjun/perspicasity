"""The supporting cast: original ink drawings in the same line as the sprites, so nobody shares Kevin's face.

Use "cast:rosie", or "cast:rosie:happy", anywhere a sprite name goes. draw(name) returns 920x820 RGBA, faces turned
to the right like every sprite; draw.py lights them. Rosie leaves the top of her canvas empty, which is what makes her
smaller than whoever she stands next to. Every person has one set of clothes and one head of hair.
"""
import hashlib, math
from pathlib import Path
import skia

VERSION = hashlib.md5(Path(__file__).read_bytes()).hexdigest()[:8]   # redraw cached sprites whenever a drawing changes
W, H = 920, 820
INK, SKIN, SHIRT, WHITE = "#0a0a0a", "#ffffff", "#3a3a3a", "#ffffff"
ALIAS = {"cast:dan": "doomer_hoodie"}   # Dan is one existing sprite, always the same one


def col(h): return skia.ColorSetRGB(*(int(h[i:i + 2], 16) for i in (1, 3, 5)))


def curve(pts, closed=False):
    """Smooth line through points. A point given twice is a corner."""
    p = skia.Path(); n = len(pts); g = (lambda i: pts[i % n]) if closed else (lambda i: pts[max(0, min(n - 1, i))]); p.moveTo(*pts[0])
    for i in range(n if closed else n - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        p.cubicTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, *c)
    if closed: p.close()
    return p


class Pen:
    def __init__(self, c): self.c = c; self.k = 0

    def line(self, pts, w=6.5, color=INK, closed=False):
        self.k += 1; p = skia.Paint(AntiAlias=True, Color=col(color), Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
        p.setPathEffect(skia.DiscretePathEffect.Make(9, .8, self.k))   # the hand
        self.c.drawPath(pts if isinstance(pts, skia.Path) else curve(pts, closed), p)

    def fill(self, pts, color, closed=True): self.c.drawPath(pts if isinstance(pts, skia.Path) else curve(pts, closed), skia.Paint(AntiAlias=True, Color=col(color)))

    def shape(self, pts, color, w=6.5): p = pts if isinstance(pts, skia.Path) else curve(pts, True); self.fill(p, color); self.line(p, w)

    def dot(self, x, y, rx, ry, color=INK): self.c.drawOval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry), skia.Paint(AntiAlias=True, Color=col(color)))


# ---------- adult faces ----------
def union(*paths):
    out = skia.Path()
    for q in paths: out = skia.Op(out, q, skia.PathOp.kUnion_PathOp)
    return out


def curls(pts, body, r=34):
    """A head of curls: a filled shape whose edge is a row of overlapping bumps."""
    out = curve(body, True)
    for n, (x, y) in enumerate(pts): q = skia.Path(); q.addCircle(x, y, r * (1 + .14 * math.sin(n * 2.4))); out = union(out, q)
    m = skia.PathMeasure(out, True); keep = skia.Path()   # drop the slivers left inside
    while True:
        if m.getLength() > 300: m.getSegment(0, m.getLength(), keep, True); keep.close()
        if not m.nextContour(): return keep


def eye(p, x, y, w, h, look, lash, half):
    """The sprites' boxy eye with a heavy iris. half lowers the lid."""
    top = y - h / 2 + h * half; o = [(x - w / 2, y + 2), (x - w * .28, top), (x + w * .2, top), (x + w / 2, y + 3), (x + w * .3, y + h / 2), (x - w * .3, y + h / 2)]; pa = curve(o, True); q = min(h, 34)
    p.fill(pa, WHITE); p.c.save(); p.c.clipPath(pa, skia.ClipOp.kIntersect, True); p.dot(x - w / 2 + w * look, y + 1, q * (.56 if h < 40 else .36), q * (.62 if h < 40 else .40)); p.c.restore(); p.line(pa, 5.5)
    p.line([(x - w / 2 - 1, y + 1), (x - w * .28, top - 1), (x + w * .2, top - 1), (x + w / 2, y + 2)], 8.5 if lash else 7)
    if lash > 1: p.line([(x - w / 2, y), (x - w / 2 - 13, y - 9)], 5.5)


def grin(p, x, y, w): p.line([(x - w / 2, y + 9), (x - w * .22, y - 7), (x + w * .2, y - 8), (x + w / 2, y + 8)], 8); p.line([(x - w * .34, y + 21), (x, y + 25), (x + w * .3, y + 20)], 3.5)


def mouth(p, kind, x, y, w):
    if kind == "open":
        pa = curve([(x - w / 2, y - 14), (x - w / 2, y - 14), (x - w * .1, y - 3), (x + w / 2, y - 16), (x + w / 2, y - 16), (x + w * .3, y + 18), (x - w * .02, y + 28), (x - w * .34, y + 14)], True); p.fill(pa, "#1c1c1c"); p.c.save(); p.c.clipPath(pa, skia.ClipOp.kIntersect, True)
        p.line([(x - w / 2, y - 14), (x - w * .1, y - 1), (x + w / 2, y - 16)], 22, WHITE); p.c.restore(); p.line(pa, 6); p.line([(x - w / 2 - 6, y - 20), (x - w / 2 + 2, y - 10)], 5)
    elif kind == "teeth":
        pa = curve([(x - w / 2, y - 12), (x - w / 2, y - 12), (x, y - 5), (x + w / 2, y - 12), (x + w / 2, y - 12), (x + w * .38, y + 14), (x, y + 20), (x - w * .4, y + 13)], True); p.fill(pa, WHITE); p.line(pa, 6); p.line([(x - w * .42, y + 2), (x, y + 7), (x + w * .42, y + 1)], 4)
        for q in (-.2, .02, .22): p.line([(x + w * q, y - 5), (x + w * q, y + 17)], 3.5)
    elif kind == "oh": pa = curve([(x - 20, y + 2), (x, y - 12), (x + 20, y), (x + 14, y + 22), (x - 14, y + 22)], True); p.fill(pa, "#1c1c1c"); p.line(pa, 6)
    elif kind == "smile": p.line([(x - w / 2, y - 8), (x - w * .1, y + 6), (x + w * .3, y + 3), (x + w / 2, y - 7)])
    elif kind == "press": p.line([(x - w / 2, y + 3), (x - w * .1, y), (x + w / 2, y + 2)]); p.line([(x - w * .16, y + 17), (x + w * .16, y + 17)], 4)
    elif kind == "aside": p.line([(x - w * .4, y - 4), (x, y + 2), (x + w * .4, y + 6)])
    else: p.line([(x - w / 2, y - 1), (x - w * .1, y + 5), (x + w * .3, y + 4), (x + w / 2, y - 2)])


# mood: where the iris sits, eye height, lid, how far the inner and outer brow ends move, mouth
MOODS = {"neutral": (.72, 34, 0, 0, 0, "flat"), "smile": (.72, 34, 0, 0, 0, "smile"), "happy": (None, 0, 0, -8, -4, "open"), "thinking": (.40, 34, 0, 2, -8, "press"), "quiet": (.5, 34, .3, -12, 4, "press"),
         "shocked": (.52, 50, 0, -16, -14, "oh"), "awkward": (.72, 36, 0, -12, 4, "teeth"), "shifty": (.26, 32, .1, -4, 0, "aside"), "tearful": (.72, 34, .15, -14, 6, "smile")}


def features(p, mood, nose="small", brow=7, lash=2, my=426, glasses=False):
    look, h, half, bi, bo, m = MOODS[mood]
    for x, y, w, l in ((506, 264, 78, lash), (656, 267, 54, min(lash, 1))): (grin(p, x, y, w) if look is None else eye(p, x, y, w, h, look, l, half))
    p.line([(456, 216 + bo), (494, 202 + (bi + bo) / 2), (546, 208 + bi)], brow); p.line([(624, 208 + bi), (655, 200 + (bi + bo) / 2), (687, 213 + bo)], brow)
    if nose == "small": p.line([(618, 292), (630, 326), (642, 350), (632, 366), (616, 366)], 5.5); p.line([(582, 362), (588, 368), (596, 367)], 5)
    else:   # Kevin's own nose, and the crease between his eyes
        p.line([(614, 296), (622, 324), (644, 352), (634, 376), (616, 380)], 6); p.line([(560, 352), (544, 362), (548, 378), (564, 382)], 5.5); p.line([(582, 377), (594, 376)], 5.5); p.line([(552, 226), (560, 240)], 4)
    if glasses:
        for x, y, w, h in ((506, 268, 122, 92), (657, 270, 82, 90)): p.c.drawRoundRect(skia.Rect.MakeXYWH(x - w / 2, y - h / 2, w, h), 34, 38, skia.Paint(AntiAlias=True, Color=col(INK), Style=skia.Paint.kStroke_Style, StrokeWidth=6))
        p.line([(567, 262), (590, 254), (616, 262)], 6); p.line([(446, 262), (400, 254)], 6)
    if mood == "tearful": p.line([(482, 284), (478, 330), (484, 372)], 4.5, "#8a8a8a"); p.line([(656, 288), (660, 330)], 4.5, "#8a8a8a")
    mouth(p, m, 602, my, 96)


def body(p, kind, shirt=SHIRT, wide=0, skin=True):
    """Neck, shoulders and one garment. wide pushes the shoulders out."""
    w = wide; L_, R_ = 376 - w * .9, 604 + w * .1
    if skin: p.shape([(404 - w * .6, 330), (404 - w * .6, 440), (400 - w * .7, 515), (L_, 566), (330, 660), (505, 770), (650, 640), (R_, 562), (590, 505), (592, 440), (520, 340)], SKIN)
    left, right = [(L_, 566), (L_, 566), (270 - w, 600), (196 - w, 646), (150 - w, 730), (132 - w, 850), (132 - w, 850)], [(800 + w, 850), (800 + w, 850), (786 + w, 730), (748 + w, 640), (690 + w * .6, 596), (R_, 562), (R_, 562)]
    low = {"open": [(572, 640), (512, 684), (440, 640)], "collar": [(560, 640), (510, 700), (430, 640)]}.get(kind, [(580, 606), (500, 640), (420 - w * .4, 620)]); b = curve(left + right + low, True)
    p.fill(b, WHITE if kind == "open" else shirt)
    if kind == "stripes" or shirt == "#d4d4d4":
        p.c.save(); p.c.clipPath(b, skia.ClipOp.kIntersect, True)
        for k in range(-7, 9): p.line([(505 + k * 46, 560), (505 + k * 56, 850)], 7, "#6a6a6a")
        p.c.restore()
    p.line(b)
    if kind == "crew": p.line([(L_ + 2, 578), (416 - w * .4, 640), (500, 664), (590, 626), (R_ + 14, 574)], 5)
    elif kind == "open":   # cardigan or coat over a white top
        for q in ([*left, (468, 850), (468, 850), (446, 740), (410 - w * .5, 640)], [(R_, 562), (R_, 562), (690 + w * .6, 596), (748 + w, 640), (786 + w, 730), (800 + w, 850), (800 + w, 850), (566, 850), (566, 850), (580, 740), (602, 640)]): p.shape(q, shirt)
        p.line([(236 - w, 720), (246 - w, 780), (240 - w, 830)], 4); p.line([(690 + w, 720), (684 + w, 780), (690 + w, 830)], 4)
    elif kind == "collar":
        p.shape([(L_, 556), (L_, 556), (L_ - 34, 606), (396 - w * .3, 720), (396 - w * .3, 720), (510, 700), (510, 700), (430, 640)], shirt if shirt != "#d4d4d4" else WHITE); p.shape([(R_, 552), (R_, 552), (R_ + 40, 600), (600, 706), (600, 706), (510, 700), (510, 700), (570, 636)], shirt if shirt != "#d4d4d4" else WHITE)
        p.line([(512, 704), (516, 850)], 5); p.dot(536, 762, 9, 9); p.dot(536, 762, 6, 6, WHITE)


LADY = [(452, 96), (560, 70), (650, 110), (692, 190), (700, 262), (706, 318), (692, 376), (668, 428), (632, 474), (590, 496), (552, 490), (505, 460), (455, 416), (418, 366), (404, 300), (402, 200)]
FAMILY = [(452, 96), (560, 70), (650, 110), (694, 190), (704, 262), (712, 330), (700, 392), (682, 440), (652, 488), (604, 512), (556, 508), (505, 480), (450, 430), (412, 376), (398, 300), (398, 200)]   # Kevin's long jaw
MAN = [(440, 110), (560, 70), (655, 110), (700, 190), (712, 262), (721, 330), (708, 400), (692, 446), (660, 496), (606, 522), (552, 520), (500, 494), (448, 446), (406, 400), (390, 330), (390, 200)]


def ear(p, x=0, y=0): p.shape([(x + q, y + r) for q, r in ((424, 284), (404, 276), (390, 294), (394, 326), (410, 346), (424, 338))], SKIN); p.fill([(x + 415, y + 286), (x + 440, y + 286), (x + 440, y + 336), (x + 415, y + 336)], SKIN); p.line([(x + 414, y + 296), (x + 404, y + 300), (x + 408, y + 324)], 4)


# ---------- 004: Kevin's people ----------
def priya(p, mood):
    hair, shine = "#2a2a2a", "#6a6a6a"
    p.shape([(500, 30), (610, 30), (680, 90), (724, 200), (736, 330), (746, 440), (750, 540), (730, 640), (680, 690), (560, 660), (400, 700), (290, 690), (290, 560), (310, 430), (320, 300), (330, 160), (400, 80)], hair)
    body(p, "crew"); p.shape(LADY, SKIN); features(p, "smile" if mood == "neutral" else mood, brow=9, my=418)
    # a side parting: one long fall down the near side of the face, the far side tucked behind the cheek
    near = curve([(588, 30), (588, 30), (520, 64), (456, 130), (424, 220), (412, 320), (404, 430), (410, 540), (420, 650), (392, 744), (392, 744), (330, 768), (262, 748), (262, 748), (238, 650), (264, 540), (292, 430), (298, 300), (306, 170), (370, 60), (480, 12), (600, 14), (600, 14)], True)
    far = curve([(580, 13), (580, 13), (640, 26), (696, 84), (734, 190), (744, 330), (742, 424), (742, 424), (716, 420), (706, 320), (706, 320), (700, 220), (680, 140), (640, 76), (584, 34), (584, 34)], True)
    p.fill(union(near, far), hair); p.c.save(); p.c.clipRect(skia.Rect.MakeLTRB(708, 372, 780, 480), skia.ClipOp.kDifference); p.line(union(near, far)); p.c.restore(); p.line([(588, 30), (560, 14)], 5)
    for q in ([(540, 40), (430, 110), (372, 230), (356, 380), (330, 540), (326, 690)], [(500, 36), (390, 100), (336, 220), (326, 380), (292, 560), (284, 680)], [(420, 180), (388, 300), (380, 430), (370, 560), (376, 680)], [(640, 52), (690, 130), (716, 240), (724, 400), (722, 540)]): p.line(q, 4, shine)


def sister(p, mood):
    """Kevin's nose, brow and long jaw, under swept hair and a loose bun."""
    hair, shade = "#a9a9a9", "#5e5e5e"
    p.shape([(300, 60), (330, 14), (392, 4), (440, 34), (446, 90), (410, 134), (346, 140), (304, 110)], hair)
    for q in ([(322, 84), (346, 40), (398, 34)], [(340, 112), (384, 96), (412, 54)]): p.line(q, 4, shade)
    body(p, "open", "#6f6f6f"); p.shape(FAMILY, SKIN); features(p, mood, "kevin", my=432)
    if mood != "happy": p.line([(470, 296), (500, 302), (528, 297)], 3.5)
    p.shape([(500, 32), (580, 34), (650, 64), (702, 130), (716, 200), (706, 270), (706, 270), (690, 204), (646, 154), (604, 126), (604, 126), (570, 156), (510, 176), (456, 188), (428, 246), (418, 330), (410, 400), (404, 446), (404, 446), (368, 390), (338, 310), (328, 214), (352, 120), (414, 56)], hair)
    for q in ([(604, 126), (570, 90), (500, 62), (430, 70)], [(560, 156), (500, 116), (430, 100), (392, 116)], [(486, 178), (430, 146), (380, 142)], [(424, 256), (394, 210), (358, 180)], [(406, 390), (376, 320), (350, 250)], [(610, 124), (636, 94), (600, 52)]): p.line(q, 4, shade)
    ear(p)


# ---------- 005: the lost property office ----------
def mum(p, mood, young=False):
    """Kevin's nose and jaw again. At thirty-one the same waves are dark and down to her shoulders; the beads never change."""
    hair, shade = ("#4a4a4a", "#8c8c8c") if young else ("#dadada", "#8a8a8a")
    if young: p.shape(curls([(330, 420), (310, 500), (320, 580), (370, 630), (720, 420), (738, 500), (716, 570)], [(400, 80), (640, 80), (720, 260), (730, 580), (560, 600), (360, 640), (310, 500), (320, 260)], 40), hair)
    else: p.shape(curls([(330, 330), (340, 390), (372, 436)], [(400, 80), (640, 80), (690, 260), (420, 440), (330, 380), (320, 260)], 34), hair)
    body(p, "open", "#3a3a3a" if young else "#858585"); p.shape(FAMILY, SKIN); features(p, mood, "kevin", brow=7 if young else 5.5, my=432, glasses=not young)
    if not young:
        p.line([(700, 300), (690, 312)], 3.5); p.line([(538, 392), (528, 410), (530, 428)], 4); p.line([(446, 300), (432, 308)], 3.5); p.line([(450, 312), (440, 324)], 3.5)
    for k in range(9): u = k / 8; p.dot(404 + 190 * u, 596 + 58 * math.sin(math.pi * u) - 8 * u, 9, 9); p.dot(404 + 190 * u, 596 + 58 * math.sin(math.pi * u) - 8 * u, 5.5, 5.5, WHITE)
    top = [(690, 200), (672, 140), (626, 100), (572, 128), (510, 150), (452, 176), (424, 236), (398, 300), (372, 350), (334, 300), (322, 220), (344, 140), (396, 82), (460, 50), (530, 38), (600, 46), (660, 82), (700, 140)]
    p.shape(curls(top, [(690, 180), (640, 110), (560, 130), (440, 180), (400, 300), (340, 300), (330, 180), (420, 60), (560, 40), (670, 90)], 32), hair)
    for q in ([(610, 78), (560, 92), (520, 82), (470, 104)], [(500, 128), (450, 126), (416, 158), (380, 160)], [(410, 210), (384, 222), (376, 262), (356, 276)], [(640, 78), (672, 110), (694, 170)]): p.line(q, 4.5, shade)
    if young:
        for q in ([(352, 400), (336, 450), (346, 490), (340, 540)], [(376, 430), (368, 480), (374, 530)], [(720, 400), (730, 460), (718, 530)]): p.line(q, 4.5, shade)


def commuter(p, mood):
    """The woman on the train: a cloud of curls and a dark coat."""
    ring = [(738, 236), (712, 160), (664, 102), (600, 66), (524, 52), (448, 60), (380, 92), (326, 140), (290, 206), (276, 280), (282, 356), (306, 424), (350, 466), (388, 470)]
    p.shape(curls([(724, 270), (742, 340), (722, 404)], [(640, 120), (724, 200), (740, 330), (700, 430), (600, 420)], 46), "#6e6e6e")
    body(p, "open", "#303030"); p.shape(LADY, SKIN); features(p, mood, brow=8, my=418)
    fringe = curls([(688, 190), (640, 140), (584, 124), (524, 130), (470, 156), (430, 200), (408, 256), (394, 320), (384, 384)], [(690, 150), (560, 120), (440, 170), (400, 260), (384, 400), (350, 380), (350, 200), (440, 90), (620, 80)], 34)
    p.shape(union(curls(ring, [(520, 60), (680, 110), (730, 220), (694, 180), (560, 120), (440, 180), (390, 300), (388, 460), (310, 400), (300, 200), (400, 90)], 46), fringe), "#6e6e6e")
    for n, (x, y) in enumerate(((560, 82), (492, 100), (412, 134), (362, 206), (338, 288), (346, 366), (640, 98), (704, 180), (312, 160), (420, 90))): p.line([(x - 16, y + 6), (x - 4, y - 12), (x + 14, y - 4), (x + 8, y + 10)], 4.5, "#b4b4b4")


def man(p, mood, wear, dome=(), **k):
    body(p, *wear, wide=46); p.shape(MAN, SKIN)
    if dome: p.fill([(440, 190), (440, 60), *dome, (690, 200), (690, 200)], SKIN); p.line(dome)
    features(p, mood, lash=0, **k)


def beard(p, color, shade):
    p.shape([(392, 316), (392, 316), (418, 372), (470, 410), (530, 398), (560, 386), (600, 394), (650, 386), (676, 398), (712, 372), (720, 330), (720, 330), (712, 404), (694, 454), (662, 508), (608, 540), (550, 536), (494, 508), (444, 458), (402, 408)], color)
    for q in ([(440, 412), (470, 452)], [(480, 436), (512, 486)], [(530, 486), (548, 516)], [(590, 494), (592, 520)], [(640, 480), (630, 508)], [(684, 420), (672, 456)], [(416, 380), (428, 412)]): p.line(q, 4, shade)
    p.fill([(538, 424), (562, 408), (600, 404), (640, 408), (664, 422), (648, 448), (600, 462), (556, 450)], SKIN)


SHORT = [(690, 190), (690, 190), (664, 146), (604, 122), (540, 136), (468, 150), (440, 200), (424, 250), (410, 286), (410, 286), (394, 290), (394, 290), (388, 360), (372, 420), (344, 440), (344, 440), (322, 390), (300, 320), (288, 230)]   # hairline, sideburn, nape


def pyjamas(p, mood):
    """Bed hair and striped pyjamas."""
    man(p, "smile" if mood == "neutral" else mood, ("collar", "#d4d4d4"), brow=9)
    spikes = [(296, 150), (296, 150), (252, 120), (252, 120), (318, 96), (318, 96), (304, 40), (304, 40), (384, 54), (384, 54), (400, 2), (400, 2), (466, 36), (466, 36), (522, 6), (522, 6), (560, 40), (560, 40), (630, 24), (630, 24), (638, 66), (638, 66), (706, 84), (706, 84), (694, 124), (694, 124), (712, 190), (712, 190), (690, 214)]
    p.shape(SHORT + spikes, "#4a4a4a"); ear(p, -10)
    for q in ([(330, 130), (400, 110), (440, 160)], [(410, 50), (460, 90), (480, 134)], [(530, 50), (556, 84), (560, 122)], [(630, 70), (640, 100), (650, 130)], [(316, 210), (350, 200), (400, 230)], [(330, 300), (360, 290), (380, 320)]): p.line(q, 4.5, "#8e8e8e")


def stranger(p, mood):
    """The man beside her: beanie and beard."""
    man(p, mood, ("open", "#4c4c4c"), brow=9); p.shape([(396, 220), (396, 220), (418, 260), (416, 320), (392, 350), (372, 420), (344, 440), (322, 390), (300, 300), (300, 190), (300, 190), (396, 170)], "#7a7a7a"); beard(p, "#7a7a7a", "#404040"); mouth(p, MOODS[mood][5], 602, 428, 80); ear(p, -10)
    p.shape([(292, 170), (292, 170), (300, 90), (360, 28), (460, 8), (560, 14), (640, 56), (690, 110), (704, 160), (704, 160), (560, 130), (420, 140)], "#5a5a5a"); p.shape([(280, 170), (292, 150), (400, 118), (540, 104), (660, 126), (714, 152), (722, 186), (706, 200), (600, 172), (480, 174), (360, 202), (296, 232), (280, 210)], "#8c8c8c")
    for x, y in ((316, 158), (356, 142), (398, 130), (442, 122), (488, 117), (534, 116), (580, 121), (626, 130), (668, 142)): p.line([(x, y + 6), (x + 6, y + 46)], 4, "#4a4a4a")


def friend(p, mood):
    """Side parting, full dark beard, open collar."""
    man(p, mood, ("collar", "#565656"), brow=10); beard(p, "#565656", "#8e8e8e"); mouth(p, MOODS[mood][5], 602, 428, 84)
    p.shape(SHORT + [(290, 150), (330, 76), (400, 30), (500, 6), (600, 18), (676, 70), (712, 140), (712, 190), (706, 250), (706, 250)], "#565656"); ear(p, -10)
    for q in ([(440, 40), (520, 60), (600, 60), (660, 110)], [(436, 44), (500, 90), (580, 96), (640, 130)], [(430, 50), (380, 110), (360, 190), (370, 270)], [(400, 60), (340, 130), (322, 230), (340, 330)]): p.line(q, 4.5, "#8e8e8e")


def lampman(p, mood):
    """Glasses and a high fair quiff: whoever 'you' is, it is not Kevin."""
    man(p, mood, ("crew", "#9a9a9a"), brow=7, glasses=True)
    p.shape(SHORT + [(292, 150), (330, 90), (390, 60), (440, 10), (540, 6), (640, 20), (712, 74), (724, 130), (700, 176)], "#cfcfcf"); ear(p, -10)
    for q in ([(470, 140), (500, 70), (580, 34)], [(540, 128), (570, 76), (650, 50)], [(610, 118), (640, 86), (694, 90)], [(430, 170), (420, 110), (460, 50)], [(380, 100), (340, 180), (330, 270)], [(400, 180), (372, 250), (362, 340)]): p.line(q, 4.5, "#7a7a7a")


def onions(p, mood):
    """Receding grey hair, a big moustache, a thick jumper."""
    man(p, mood, ("crew", "#4a4a4a"), dome=[(456, 44), (540, 30), (620, 54), (676, 110), (704, 196)], brow=10, my=442)
    p.shape([(470, 40), (470, 40), (440, 90), (446, 150), (436, 210), (424, 250), (410, 286), (410, 286), (394, 290), (394, 290), (388, 360), (372, 420), (344, 440), (344, 440), (318, 390), (292, 320), (280, 230), (292, 140), (340, 76), (400, 44)], "#b4b4b4")
    p.line([(520, 130), (570, 122), (630, 132)], 4); ear(p, -10)
    for q in ([(420, 70), (380, 140), (392, 230)], [(370, 90), (324, 180), (330, 290)], [(330, 260), (350, 340), (356, 400)]): p.line(q, 4.5, "#6a6a6a")
    p.shape([(606, 388), (570, 384), (532, 402), (508, 436), (508, 436), (552, 432), (604, 416), (604, 416), (650, 430), (688, 424), (688, 424), (668, 396), (636, 384)], "#b4b4b4")
    for q in ([(560, 396), (538, 418)], [(586, 396), (574, 416)], [(630, 394), (640, 414)]): p.line(q, 3.5, "#6a6a6a")


# ---------- Rosie, seven ----------
def rosie(p, mood):
    hair, shade = "#c9c9c9", "#6a6a6a"; p.c.translate(-46, 0)   # centred on her head
    for s, x0 in ((-1, 318), (1, 690)):   # bunches, tied high and hanging
        f = lambda q: [(x0 + s * a, b) for a, b in q]   # noqa: B023
        p.shape(f([(0, 372), (0, 372), (44, 336), (92, 356), (116, 420), (110, 490), (78, 548), (78, 548), (46, 520), (28, 460), (10, 410)]), hair)
        for q in ([(18, 380), (62, 400), (80, 460), (78, 520)], [(20, 390), (46, 430), (56, 490)]): p.line(f(q), 4, shade)
    p.shape([(446, 610), (446, 670), (400, 720), (500, 760), (600, 710), (562, 670), (560, 610)], SKIN)
    b = curve([(432, 690), (432, 690), (370, 706), (322, 744), (300, 850), (300, 850), (704, 850), (704, 850), (686, 748), (636, 706), (574, 690), (574, 690), (556, 716), (504, 728), (454, 718)], True)
    p.fill(b, WHITE); p.c.save(); p.c.clipPath(b, skia.ClipOp.kIntersect, True)
    for y in (742, 790): p.line([(280, y + 12), (400, y + 20), (504, y + 22), (610, y + 20), (720, y + 8)], 20, "#555555")
    p.c.restore(); p.line(b)
    p.shape([(500, 268), (606, 284), (680, 350), (706, 440), (704, 520), (678, 590), (622, 640), (548, 656), (462, 640), (380, 590), (328, 510), (314, 420), (344, 338), (412, 284)], SKIN)
    up = mood == "happy"
    for x, r, look in ((472, 1, 7), (632, .88, 6)):
        if up: p.line([(x - 32 * r, 508), (x, 484), (x + 32 * r, 508)], 8)
        else:
            big = 4 if mood == "sorry" else 0; pa = curve([(x - 32 * r, 502), (x - 17 * r, 478 - big), (x + 14 * r, 476 - big), (x + 31 * r, 500), (x + 18 * r, 521), (x - 17 * r, 522)], True); p.fill(pa, WHITE)
            p.c.save(); p.c.clipPath(pa, skia.ClipOp.kIntersect, True); p.dot(x + look, 499, 17 * r, 24); p.c.restore(); p.line(pa, 5); p.line([(x - 33 * r, 501), (x - 17 * r, 477 - big), (x + 14 * r, 475 - big), (x + 32 * r, 499)], 8)
    if mood == "puzzled": p.line([(440, 446), (470, 442), (502, 452)], 6); p.line([(598, 430), (628, 414), (656, 428)], 6)
    elif mood == "sorry": p.line([(440, 446), (470, 432), (500, 424)], 6); p.line([(600, 424), (630, 432), (656, 446)], 6)
    else: p.line([(442, 440), (470, 428), (500, 434)], 6); p.line([(600, 434), (628, 428), (654, 440)], 6)
    p.line([(566, 532), (578, 542), (566, 550)], 5)
    for x, y in ((432, 548), (448, 560), (464, 548), (640, 548), (654, 558), (666, 546)): p.dot(x, y, 2.6, 2.6)
    if up:
        pa = curve([(500, 572), (500, 572), (554, 586), (612, 570), (612, 570), (594, 612), (548, 622), (514, 604)], True); p.fill(pa, "#1c1c1c"); p.c.save(); p.c.clipPath(pa, skia.ClipOp.kIntersect, True)
        for x in (528, 566): p.c.drawRoundRect(skia.Rect.MakeXYWH(x, 566, 24, 32), 5, 5, skia.Paint(AntiAlias=True, Color=col(WHITE)))   # a tooth is on its way
        p.c.restore(); p.line(pa, 6)
    elif mood == "puzzled": p.line([(526, 592), (556, 586), (590, 596)], 6)
    elif mood == "sorry": p.line([(530, 594), (546, 586), (562, 594), (580, 586), (594, 592)], 6)
    else: p.line([(508, 576), (520, 586), (556, 596), (594, 586), (606, 572)], 6)
    p.shape([(506, 256), (610, 272), (690, 342), (716, 430), (704, 482), (704, 482), (690, 448), (676, 412), (676, 412), (640, 424), (600, 414), (600, 414), (560, 426), (516, 414), (516, 414), (470, 426), (424, 416), (424, 416), (380, 440), (350, 490), (336, 520), (336, 520), (306, 460), (312, 380), (350, 310), (420, 268)], hair)
    for q in ([(510, 262), (440, 320), (400, 400)], [(512, 262), (490, 330), (480, 408)], [(516, 262), (548, 330), (558, 406)], [(522, 262), (610, 320), (636, 404)], [(460, 272), (370, 340), (336, 440)], [(570, 272), (660, 340), (694, 430)]): p.line(q, 4, shade)
    for x in (318, 698): p.dot(x, 376, 17, 19); p.dot(x, 376, 11, 13, WHITE)


ADULT = tuple(MOODS)
PEOPLE = {"rosie": (rosie, ("neutral", "happy", "sorry", "puzzled")), "priya": (priya, ADULT), "sister": (sister, ADULT), "mum": (mum, ADULT), "mum_young": (lambda p, m: mum(p, m, True), ADULT), "commuter": (commuter, ADULT),
          "stranger": (stranger, ADULT), "pyjamas": (pyjamas, ADULT), "friend": (friend, ADULT), "lampman": (lampman, ADULT), "onions": (onions, ADULT)}
NAMES = sorted([f"cast:{n}:{m}" for n, (_, ms) in PEOPLE.items() for m in ms] + [f"cast:{n}" for n in PEOPLE] + list(ALIAS))


def draw(name):
    _, who, *mood = name.split(":"); s = skia.Surface(W, H); s.getCanvas().clear(0); PEOPLE[who][0](Pen(s.getCanvas()), (mood or ["neutral"])[0])
    return s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
