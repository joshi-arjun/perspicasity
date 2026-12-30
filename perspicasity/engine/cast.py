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
TIE = "#ff8a3c"   # Clive's tie: a mid grey in every scene, the accent on a thumbnail (draw.POP)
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
    return tidy(out)


def tidy(path):
    """Drop the slivers a union leaves inside."""
    m = skia.PathMeasure(path, True); keep = skia.Path()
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
    elif kind == "smirk": p.line([(x - w * .44, y + 2), (x - w * .12, y + 10), (x + w * .26, y + 2), (x + w * .56, y - 20)], 7); p.line([(x + w * .5, y - 30), (x + w * .64, y - 24), (x + w * .66, y - 12)], 5)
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


def mrsbell(p, mood):
    """From upstairs. A white bob, cut last week, and the good earrings."""
    hair, shade = "#e4e4e4", "#8a8a8a"
    p.shape([(560, 40), (660, 60), (724, 140), (744, 260), (740, 380), (722, 452), (722, 452), (660, 440), (400, 500), (330, 400), (340, 160), (430, 60)], hair); body(p, "open", "#5a5a5a"); p.shape(LADY, SKIN); features(p, mood, brow=5.5, my=418)
    p.line([(538, 388), (528, 404), (530, 420)], 4); p.line([(446, 300), (432, 308)], 3.5); p.line([(700, 296), (690, 306)], 3.5)
    p.shape([(640, 60), (640, 60), (560, 96), (490, 150), (446, 220), (436, 300), (430, 380), (440, 470), (440, 470), (392, 506), (330, 500), (292, 470), (292, 470), (286, 360), (290, 240), (330, 130), (410, 56), (520, 22), (620, 30), (700, 90), (736, 190), (742, 270), (742, 270), (708, 180), (640, 60)], hair)
    for q in ([(560, 60), (450, 110), (390, 220), (376, 340), (384, 480)], [(520, 44), (400, 90), (340, 200), (326, 330), (330, 470)], [(600, 60), (500, 110), (430, 200), (410, 320), (416, 460)], [(660, 74), (700, 130), (722, 200)]): p.line(q, 4.5, shade)
    p.dot(438, 498, 17, 17); p.dot(438, 498, 11, 11, "#c8c8c8")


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


# ---------- 007: Clive, Owen, and the dog with Owen's hair ----------
SLIM = [(440, 110), (560, 72), (650, 110), (694, 190), (706, 262), (712, 326), (700, 388), (678, 438), (646, 496), (606, 532), (566, 526), (508, 488), (452, 436), (410, 390), (392, 326), (390, 200)]


def clive(p, mood):
    """Side parting, pencil moustache, suit, clipboard. Panicking is one hair out of place."""
    hair, shine, suit = "#1d1d1d", "#9a9a9a", "#444444"
    body(p, "open", suit, wide=46)
    p.shape([(484, 664), (484, 664), (532, 664), (532, 664), (582, 850), (582, 850), (446, 850), (446, 850)], TIE); p.shape([(468, 612), (468, 612), (550, 610), (550, 610), (534, 672), (534, 672), (484, 674), (484, 674)], TIE)
    p.shape([(352, 556), (352, 556), (486, 624), (486, 624), (430, 706), (430, 706), (334, 600), (334, 600)], WHITE); p.shape([(604, 548), (604, 548), (536, 622), (536, 622), (590, 694), (590, 694), (634, 596), (634, 596)], WHITE)
    p.shape([(336, 584), (336, 584), (300, 630), (322, 690), (322, 690), (362, 690), (362, 690), (340, 724), (340, 724), (440, 850), (440, 850), (428, 760), (386, 670)], suit); p.shape([(632, 580), (632, 580), (668, 630), (656, 680), (656, 680), (622, 686), (622, 686), (640, 716), (640, 716), (560, 850), (560, 850), (574, 750), (606, 660)], suit)
    p.shape(SLIM, SKIN); features(p, mood, lash=0, brow=8, my=436)
    p.fill([(600, 386), (600, 386), (566, 390), (526, 412), (526, 412), (566, 406), (600, 402), (600, 402)], INK); p.fill([(612, 386), (612, 386), (642, 390), (674, 408), (674, 408), (642, 404), (612, 402), (612, 402)], INK)
    p.shape([(702, 214), (702, 214), (690, 160), (640, 128), (560, 122), (480, 148), (480, 148), (446, 200), (430, 250), (424, 320), (424, 320), (398, 322), (398, 322), (392, 372), (376, 430), (376, 430), (340, 372), (318, 300), (314, 220), (336, 130), (396, 66), (440, 46), (440, 46), (520, 20), (610, 32), (680, 84), (712, 150)], hair)
    p.line([(444, 46), (452, 96), (480, 146)], 7, WHITE)
    for q in ([(470, 62), (560, 48), (640, 84), (688, 146)], [(478, 92), (560, 78), (626, 104), (664, 136)], [(420, 78), (366, 140), (346, 230), (356, 320)], [(434, 110), (396, 170), (380, 250)]): p.line(q, 5, shine)
    if mood == "panic": p.line([(520, 24), (500, 6), (470, 8)], 6.5)
    ear(p, -10)
    p.c.save(); p.c.translate(752, 690); p.c.rotate(8)   # everything is going to plan
    box = lambda x, y, w, h, r: (lambda q: (q.addRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r), q)[1])(skia.Path())
    p.shape(box(-122, -186, 244, 420, 16), "#6e6e6e", 7); p.shape(box(-100, -154, 200, 400, 4), WHITE, 5); p.shape(box(-52, -206, 104, 44, 12), "#c4c4c4", 6)
    for y in (-96, -36, 24): p.line([(-76, y + 2), (-62, y + 16), (-36, y - 18)], 9); p.line([(-10, y), (78, y)], 8, "#7a7a7a")
    for k in range(4): p.shape(box(-150 + (6 if k in (0, 3) else 0), -14 + k * 31, 62, 32, 15), SKIN, 6)
    p.c.restore()


def lock(a, b, w, bend=0):
    """One tapering lock of hair from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy); nx, ny = -dy / n, dx / n; mx, my = (a[0] + b[0]) / 2 + nx * bend, (a[1] + b[1]) / 2 + ny * bend; q = skia.Path()
    q.moveTo(a[0] + nx * w * .7, a[1] + ny * w * .7); q.quadTo(mx + nx * w, my + ny * w, *b); q.quadTo(mx - nx * w, my - ny * w, a[0] - nx * w * .7, a[1] - ny * w * .7); q.close(); return q


MOP, MOPSHADE = "#b2b2b2", "#646464"


def mop(p, back=False):
    """The haircut. Owen has it and so does the dog, line for line: that is the joke, so there is only one of it."""
    if back: p.shape(union(curve([(330, 200), (560, 60), (750, 200), (760, 380), (560, 420), (320, 420)], True), *(lock(a, b, w, k) for a, b, w, k in (((350, 330), (268, 560), 50, -16), ((390, 360), (344, 600), 46, -10), ((730, 300), (806, 500), 44, 16), ((700, 340), (752, 548), 40, 10)))), MOP); return
    crown = curve([(300, 290), (286, 200), (330, 100), (420, 40), (540, 16), (660, 40), (744, 110), (776, 200), (764, 260), (700, 214), (600, 206), (480, 214), (420, 260), (380, 330)], True)
    locks = [((430, 130), (452, 286), 32, 14), ((470, 120), (500, 250), 32, 12), ((520, 120), (556, 262), 32, 14), ((570, 120), (598, 304), 30, 14), ((620, 120), (640, 250), 30, 10), ((660, 130), (690, 262), 30, 8), ((700, 130), (722, 292), 30, -6),   # the fringe
             ((400, 170), (418, 350), 36, 16), ((370, 200), (384, 444), 42, 22), ((340, 200), (330, 496), 46, 26), ((320, 190), (268, 440), 44, 28), ((310, 160), (232, 356), 40, 26), ((320, 120), (242, 236), 34, 20),   # the near side
             ((740, 160), (760, 440), 36, -20), ((756, 160), (806, 392), 38, -24), ((750, 130), (828, 268), 34, -20),   # the far side
             ((380, 70), (296, 104), 28, 14), ((470, 40), (398, 22), 26, 10), ((700, 80), (786, 122), 28, -14), ((600, 40), (668, 14), 24, -10)]   # and the top, which has never been told
    p.shape(tidy(union(crown, *(lock(*q) for q in locks))), MOP)
    for q in ([(536, 50), (462, 96), (436, 170), (446, 246)], [(546, 50), (500, 110), (494, 200)], [(560, 52), (546, 130), (554, 220)], [(574, 52), (592, 130), (598, 262)], [(590, 50), (636, 120), (640, 210)], [(606, 48), (680, 120), (694, 220)], [(500, 44), (400, 110), (372, 240), (378, 380)], [(470, 50), (356, 120), (316, 260), (322, 420)],
              [(420, 66), (314, 150), (276, 290), (278, 390)], [(360, 100), (284, 180), (250, 300)], [(640, 56), (738, 150), (758, 300), (758, 390)], [(690, 76), (776, 180), (800, 330)], [(740, 120), (794, 190), (814, 240)]): p.line(q, 5, MOPSHADE)


def owen(p, mood):
    """Kevin's old colleague, under all that."""
    mop(p, True); man(p, "smile" if mood == "neutral" else mood, ("collar", "#7c7c7c")); mop(p)


def dog(p, mood):
    """Tied up outside the bank."""
    mop(p, True); fur, pale = MOP, "#e6e6e6"
    post = skia.Path(); post.addRoundRect(skia.Rect.MakeXYWH(16, 470, 58, 420), 16, 16); p.shape(post, "#5a5a5a"); p.line([(420, 640), (240, 700), (46, 590)], 13, "#8a8a8a"); p.line([(18, 588), (72, 588)], 13, "#8a8a8a")   # the lead, and what it is tied to
    p.shape(union(curve([(420, 480), (690, 470), (740, 640), (760, 850), (330, 850), (360, 640)], True), *(lock(a, b, w, k) for a, b, w, k in (((400, 620), (300, 720), 44, 10), ((380, 700), (268, 812), 46, 12), ((710, 600), (792, 700), 42, -10), ((730, 690), (820, 796), 44, -12)))), fur)
    p.shape(union(curve([(440, 560), (560, 600), (680, 550), (690, 640), (560, 680), (440, 640)], True), *(lock(a, b, 40, 8) for a, b in (((480, 620), (470, 760), ), ((540, 640), (540, 800)), ((600, 640), (612, 770)), ((660, 610), (674, 730))))), pale)
    p.shape([(430, 540), (430, 540), (560, 596), (700, 536), (700, 536), (708, 572), (708, 572), (560, 640), (424, 580), (424, 580)], "#2a2a2a"); p.dot(572, 646, 27, 27); p.dot(572, 646, 20, 20, WHITE)
    p.shape([(420, 200), (560, 120), (700, 190), (724, 300), (720, 440), (640, 540), (540, 550), (450, 500), (410, 380)], pale)
    for x, r in ((512, 20), (646, 17)): p.dot(x, 272, r, r * 1.15); p.dot(x + 5, 264, r * .3, r * .3, WHITE)
    mop(p)
    if mood == "happy": q = curve([(596, 470), (596, 470), (668, 462), (668, 462), (676, 540), (646, 580), (610, 560)], True); p.shape(q, "#8c8c8c"); p.line([(634, 480), (642, 540)], 4.5)
    p.shape(union(curve([(560, 330), (640, 304), (730, 316), (774, 366), (764, 430), (700, 470), (610, 484), (540, 450), (524, 390)], True), lock((560, 440), (530, 520), 34, 8), lock((610, 450), (596, 532), 32, 8)), WHITE)
    p.shape([(684, 318), (724, 300), (772, 312), (786, 344), (758, 374), (716, 372), (688, 350)], "#1c1c1c"); p.dot(716, 326, 13, 6, "#9a9a9a")
    p.line([(738, 374), (734, 408), (690, 432), (626, 430), (600, 410)], 6.5)
    for x, y in ((600, 372), (630, 390), (586, 398), (650, 360)): p.dot(x, y, 4, 4)


# ---------- things that turn up ----------
def step(p, y=640):
    p.shape([(-30, y), (-30, y), (950, y), (950, y), (950, y + 60), (950, y + 60), (-30, y + 60), (-30, y + 60)], "#8a8a8a"); p.shape([(-30, y + 60), (-30, y + 60), (950, y + 60), (950, y + 60), (950, 860), (950, 860), (-30, 860), (-30, 860)], "#4a4a4a")


def onion(p, mood):
    """One onion, on the stairs."""
    step(p); bulb(p)


def bulb(p, w=1.0):
    """The onion itself, standing on y 642. w thickens the line for when it is drawn small."""
    for a, b in (((440, 176), (392, 60)), ((460, 176), (470, 30)), ((480, 176), (548, 74))): p.shape(lock(a, b, 22, 6), "#8a8a8a", 6.5 * w)
    p.shape([(460, 160), (500, 214), (580, 268), (654, 360), (668, 470), (614, 576), (520, 632), (460, 642), (400, 632), (306, 576), (252, 470), (266, 360), (340, 268), (420, 214)], "#dcdcdc", 6.5 * w)
    for q in ([(456, 190), (380, 300), (340, 440), (400, 616)], [(460, 190), (440, 320), (430, 460), (450, 630)], [(466, 190), (520, 310), (540, 450), (500, 624)], [(470, 200), (590, 320), (616, 450), (566, 590)], [(450, 200), (330, 310), (290, 450), (340, 580)]): p.line(q, 5 * w, "#7c7c7c")
    for x in (430, 460, 492): p.line([(x, 640), (x - 8 + (x - 430) / 4, 658)], 5 * w)


def tin(p, mood):
    """The secret biscuit tin, lid off by an inch."""
    step(p, 680)
    box = lambda x, y, w, h, r: (lambda q: (q.addRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r), q)[1])(skia.Path())
    for x in (330, 480): p.dot(x, 346, 92, 92); p.dot(x, 346, 85, 85, "#d2d2d2"); [p.dot(x + a, 346 + b, 7, 7) for a, b in ((-40, -34), (4, -54), (44, -30), (-10, -16))]
    p.shape(box(192, 380, 536, 322, 22), "#5a5a5a"); p.shape(box(300, 470, 320, 146, 12), WHITE, 5)
    for x, y in ((372, 540), (460, 540), (548, 540)):
        p.dot(x, y, 36, 36); p.dot(x, y, 31, 31, "#d2d2d2")
        for a, b in ((-12, -8), (10, -12), (0, 6), (14, 12), (-12, 14)): p.dot(x + a, y + b, 4, 4)
    p.shape(box(180, 376, 560, 46, 14), "#6e6e6e")
    p.c.save(); p.c.translate(632, 262); p.c.rotate(24); p.shape(box(-210, -44, 420, 88, 22), "#8e8e8e"); p.line([(-196, 14), (196, 14)], 5); p.c.restore()


# ---------- 008: the goat ----------
GOAT_NOSE = (.867, .728)   # where its nose is when it rings the bell, as fractions of the canvas: scenes.ride puts the button there


def horn(a, b, w, bend):
    """One ridged horn, sweeping back."""
    q = lock(a, b, w, bend); m = skia.PathMeasure(q, False); n = m.getLength() / 2; rungs = []
    for k in range(1, 7): u = n * (.10 + k * .115); (p0, _), (p1, _) = m.getPosTan(u), m.getPosTan(2 * n - u); rungs.append([(p0.x(), p0.y()), ((p0.x() + p1.x()) / 2 + 5, (p0.y() + p1.y()) / 2 - 7), (p1.x(), p1.y())])
    return q, rungs


def goat(p, mood):
    """It has a season ticket. Upright, unhurried, looking slightly past you."""
    bell = mood == "bell"; wool, shade, dark = "#dedede", "#8a8a8a", "#4a4a4a"
    p.shape(union(curve([(300, 470), (420, 430), (560, 520), (620, 640), (660, 760), (690, 860), (120, 860), (140, 720), (200, 580)], True), *(lock(a, b, w, k) for a, b, w, k in (((230, 560), (150, 680), 44, 10), ((190, 660), (106, 790), 46, 12), ((610, 640), (668, 740), 34, -8), ((640, 720), (712, 830), 36, -8)))), wool)
    for q in ([(300, 560), (280, 620), (292, 670)], [(236, 640), (214, 710), (226, 770)], [(380, 640), (366, 710), (384, 770)], [(470, 690), (462, 750), (478, 800)], [(560, 660), (572, 720), (560, 770)], [(310, 730), (300, 780), (312, 820)]): p.line(q, 5, shade)
    p.c.save()
    if bell: p.c.translate(62, 54); p.c.rotate(9, 400, 480)   # the whole head goes forward, nose first
    for (a, b, w, k), c in ((((560, 176), (420, 16), 34, 34), "#5e5e5e"), (((474, 190), (250, 58), 42, 56), "#6e6e6e")):
        q, rungs = horn(a, b, w, k); p.shape(q, c)
        for r in rungs: p.line(r, 4.5, "#2a2a2a")
    p.shape([(596, 236), (596, 236), (652, 196), (720, 190), (764, 214), (764, 214), (730, 254), (664, 274), (612, 276)], shade)   # far ear
    p.shape([(330, 330), (352, 250), (420, 190), (510, 168), (590, 186), (636, 240), (664, 320), (706, 400), (738, 460), (742, 520), (706, 564), (640, 584), (580, 570), (520, 540), (500, 580), (490, 660), (420, 700), (330, 660), (290, 560), (296, 430)], WHITE)
    tuft = [q for q in ((296, 470), (322, 548), (352, 500), (376, 578), (412, 520), (430, 600), (468, 548), (482, 620), (508, 580)) for _ in (0, 1)]
    p.fill(curve(tuft + [(520, 680), (420, 740), (330, 730), (262, 640)], True), wool); p.line(curve(tuft), 5, shade)
    for q in ([(330, 560), (322, 610), (336, 650)], [(400, 590), (392, 640), (406, 690)], [(446, 560), (450, 610), (438, 650)]): p.line(q, 5, shade)
    p.shape(union(lock((584, 556), (556, 720), 42, 6), lock((620, 566), (606, 748), 30, 6)), wool)   # the beard
    for q in ([(592, 590), (582, 650), (566, 694)], [(618, 590), (614, 660), (606, 712)]): p.line(q, 4.5, shade)
    p.fill([(520, 500), (560, 520), (640, 540), (690, 520), (660, 574), (600, 570), (540, 548)], WHITE)
    p.shape([(414, 262), (414, 262), (340, 226), (252, 226), (184, 268), (184, 268), (232, 316), (320, 330), (400, 312)], WHITE); p.fill([(384, 278), (330, 256), (262, 256), (216, 272), (262, 298), (330, 306)], "#b4b4b4")   # near ear
    p.shape([(470, 196), (500, 160), (548, 158), (584, 184), (584, 184), (578, 232), (578, 232), (556, 214), (548, 262), (548, 262), (524, 222), (510, 270), (510, 270), (494, 224)], wool)   # a fringe, combed
    for x, y, r, far in ((496, 318, 1, 0), (622, 306, .74, 1)):   # sideways pupils under heavy lids
        o = curve([(x - 46 * r, y + 4), (x - 24 * r, y - 20), (x + 20 * r, y - 22), (x + 46 * r, y + 2), (x + 22 * r, y + 22), (x - 24 * r, y + 24)], True); p.fill(o, "#cfcfcf"); p.c.save(); p.c.clipPath(o, skia.ClipOp.kIntersect, True)
        q = skia.Path(); q.addRoundRect(skia.Rect.MakeXYWH(x - 20 * r + (10 if not bell else -12) * r, y - 5, 44 * r, 17), 8, 8); p.fill(q, INK); p.fill([(x - 60, y - 40), (x + 60, y - 40), (x + 60, y - 5), (x + 60, y - 5), (x - 60, y - 3), (x - 60, y - 3)], WHITE); p.c.restore()
        p.line(o, 5.5); p.line([(x - 48 * r, y + 2), (x - 20 * r, y - 5), (x + 22 * r, y - 6), (x + 48 * r, y)], 9)
    p.line([(452, 276), (490, 262), (534, 272)], 6); p.line([(604, 266), (632, 258), (654, 268)], 5)
    p.line([(560, 340), (590, 400), (606, 440)], 4.5, shade); p.line([(440, 400), (456, 440), (490, 470)], 5)   # bridge and cheek
    p.line([(664, 462), (680, 452), (692, 464), (684, 478)], 7); p.line([(716, 448), (728, 444), (732, 456)], 6); p.line([(706, 482), (704, 506)], 5)   # nostrils
    p.line([(738, 510), (704, 508), (660, 522), (610, 520), (566, 494), (552, 470)], 6.5); p.line([(540, 478), (552, 466), (566, 468)], 5)   # not a smile, exactly
    p.c.restore()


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


# ---------- 009: the wedding ----------
def nina(p, mood, veil=True):
    """The bride. Fair hair pinned up in a hurry, pearls, and the veil. nina_home is six weeks later, without it. "mascara": out by the bins."""
    hair, shade = "#c4c4c4", "#8f8f8f"; m = "quiet" if mood == "mascara" else mood
    if veil:
        p.shape([(430, 60), (430, 60), (330, 90), (240, 200), (196, 380), (170, 600), (120, 850), (120, 850), (400, 850), (400, 850), (440, 400), (470, 120)], "#ececec")
        for q in ([(330, 130), (262, 330), (232, 560), (196, 830)], [(350, 220), (310, 430), (290, 620), (270, 830)]): p.line(q, 4, "#b8b8b8")
    p.shape(curls([(300, 250), (290, 320), (310, 390), (350, 430)], [(420, 120), (420, 420), (340, 400), (310, 300), (330, 180)], 44), hair)
    if veil:   # bare shoulders and the top of the dress
        body(p, "none", WHITE); p.shape([(214, 716), (214, 716), (300, 700), (392, 706), (470, 744), (508, 772), (508, 772), (548, 742), (620, 704), (700, 696), (752, 706), (752, 706), (790, 850), (790, 850), (150, 850), (150, 850)], "#f6f6f6")
        for x, y in ((250, 714), (296, 706), (342, 706), (388, 712), (432, 732), (472, 756), (548, 754), (588, 730), (632, 712), (678, 704), (722, 706)): p.line([(x - 20, y + 4), (x, y + 24), (x + 20, y + 4)], 4)
    else: body(p, "crew", "#767676")
    p.shape(LADY, SKIN); features(p, m, brow=7, my=418)
    for k in range(8): u = k / 7; p.dot(404 + 188 * u, 588 + 50 * math.sin(math.pi * u) - 8 * u, 11, 11); p.dot(404 + 188 * u, 588 + 50 * math.sin(math.pi * u) - 8 * u, 7, 7, WHITE)
    p.shape([(636, 66), (636, 66), (676, 100), (706, 170), (712, 260), (712, 260), (688, 200), (650, 150), (596, 112), (596, 112), (580, 160), (530, 204), (470, 226), (438, 262), (428, 330), (420, 400), (420, 400), (380, 390), (340, 330), (322, 250), (334, 160), (390, 90), (470, 48), (560, 36)], hair)
    p.shape([(376, 100), (352, 58), (390, 18), (460, 11), (512, 34), (520, 74), (470, 96), (420, 108)], hair)   # the bun
    for q in ([(384, 74), (400, 30), (462, 24), (496, 54)], [(414, 84), (430, 52), (468, 52)], [(596, 112), (560, 84), (480, 92), (400, 140)], [(570, 164), (510, 140), (430, 160), (372, 220)], [(430, 262), (400, 220), (360, 260)], [(420, 380), (394, 330), (360, 300)]): p.line(q, 4.5, shade)
    p.line([(412, 392), (404, 440), (420, 480), (408, 520)], 8, hair); p.line([(412, 392), (404, 440), (420, 480), (408, 520)], 3)
    if veil:
        for x, y in ((342, 128), (386, 104), (430, 98)): [p.dot(x + 15 * math.cos(a), y + 15 * math.sin(a), 13, 13) for a in (0, 1.26, 2.5, 3.8, 5)]; [p.dot(x + 15 * math.cos(a), y + 15 * math.sin(a), 9, 9, "#9c9c9c") for a in (0, 1.26, 2.5, 3.8, 5)]; p.dot(x, y, 7, 7, WHITE)
    if mood == "mascara":
        for q in ([(484, 286), (478, 330), (488, 372), (482, 410)], [(512, 288), (514, 330), (508, 356)], [(660, 290), (664, 330), (656, 366)]): p.line(q, 7, "#1c1c1c")


def alan(p, mood):
    """Uncle Alan: silver hair, silver beard, a bow tie and a buttonhole. Thirty weddings. "crying": laughing too much."""
    man(p, "happy" if mood == "crying" else mood, ("collar", "#4e4e4e"), brow=0.1); beard(p, "#d6d6d6", "#929292"); mouth(p, MOODS["happy" if mood == "crying" else mood][5], 602, 428, 88)
    bi, bo = MOODS["happy" if mood == "crying" else mood][3:5]
    for a, b, d in (((452, 222 + bo), (496, 196 + (bi + bo) / 2), (552, 206 + bi)), ((622, 206 + bi), (656, 194 + (bi + bo) / 2), (694, 216 + bo))): p.line([a, b, d], 25); p.line([a, b, d], 14, "#d6d6d6")
    p.shape(SHORT[:3] + [(560, 116), (500, 122)] + SHORT[4:] + [(290, 150), (322, 84), (390, 40), (480, 20), (580, 22), (660, 60), (708, 120), (712, 190), (712, 190)], "#d6d6d6"); ear(p, -10)
    for q in ([(660, 90), (580, 60), (470, 70), (380, 120), (340, 200)], [(640, 118), (560, 92), (470, 106), (400, 160), (366, 250)], [(330, 250), (340, 330), (352, 400)]): p.line(q, 4.5, "#929292")
    for x in (462, 676): p.dot(x, 336, 30, 17, "#f2f2f2")
    for q in ([(508, 660), (508, 660), (420, 614), (412, 716), (412, 716)], [(508, 660), (508, 660), (596, 612), (606, 712), (606, 712)]): p.shape(q, "#8b8b8b")
    p.dot(508, 662, 21, 24); p.dot(508, 662, 15, 18, "#8b8b8b")
    p.line([(706, 700), (700, 760)], 9, "#5d5d5d"); [p.dot(708 + 20 * math.cos(a), 690 + 20 * math.sin(a), 19, 19) for a in (0, 1.26, 2.5, 3.8, 5)]; [p.dot(708 + 20 * math.cos(a), 690 + 20 * math.sin(a), 14, 14, WHITE) for a in (0, 1.26, 2.5, 3.8, 5)]; p.dot(708, 690, 11, 11, "#c1c1c1")
    if mood == "crying":
        for q in ([(470, 284), (446, 330), (452, 392)], [(692, 284), (712, 330), (706, 384)]): p.line(q, 17); p.line(q, 9, "#a1a1a1")


def baker(p, mood):
    """He did tell him. "wet": he has been behind a tractor since."""
    wet = mood == "wet"; man(p, "quiet" if wet else mood, ("crew", WHITE), brow=11); p.shape(SHORT + [(290, 170), (400, 120), (560, 100), (690, 150), (690, 190)], "#5b5b5b"); ear(p, -10)
    p.shape([(606, 392), (566, 386), (520, 402), (486, 440), (486, 440), (548, 440), (604, 420), (604, 420), (656, 438), (706, 424), (706, 424), (676, 396), (640, 386)], "#5b5b5b")
    if wet: p.shape([(300, 160), (300, 160), (250, 150), (196, 210), (180, 300), (214, 340), (256, 300), (290, 230), (330, 150), (440, 110), (560, 90), (680, 110), (680, 110), (640, 44), (540, 20), (420, 40), (340, 90)], WHITE)
    else: p.shape(curls([(326, 92), (400, 62), (490, 74), (580, 60), (664, 84)], [(320, 170), (310, 90), (490, 60), (690, 80), (690, 150)], 46), WHITE)
    p.shape([(292, 214), (292, 214), (288, 150), (288, 150), (400, 112), (560, 92), (704, 116), (704, 116), (708, 178), (708, 178), (560, 152), (420, 172)], WHITE)
    p.shape([(330, 850), (330, 850), (350, 700), (350, 700), (505, 716), (656, 690), (656, 690), (690, 850), (690, 850)], "#bdbdbd"); p.line([(352, 704), (330, 590)], 9); p.line([(656, 694), (670, 588)], 9)
    if wet:
        for x, y in ((206, 380), (232, 460), (470, 540), (620, 548), (744, 330), (760, 440), (250, 690), (730, 640), (430, 770), (580, 790), (452, 316), (690, 330)): p.shape([(x, y - 26), (x, y - 26), (x + 15, y + 6), (x, y + 20), (x - 15, y + 6)], "#a1a1a1", 4)


ADULT = tuple(MOODS)
MOODS.update(smug=(.72, 34, .34, 3, -12, "smirk"), pleased=(.72, 34, .42, -3, -10, "smile"), panic=(.72, 34, .30, 1, -13, "flat"))   # Clive only. Look again: that is panic
PEOPLE = {"rosie": (rosie, ("neutral", "happy", "sorry", "puzzled")), "priya": (priya, ADULT), "sister": (sister, ADULT), "mum": (mum, ADULT), "mum_young": (lambda p, m: mum(p, m, True), ADULT), "commuter": (commuter, ADULT), "mrsbell": (mrsbell, ADULT),
          "stranger": (stranger, ADULT), "pyjamas": (pyjamas, ADULT), "friend": (friend, ADULT), "lampman": (lampman, ADULT), "onions": (onions, ADULT),
          "clive": (clive, ("smug", "pleased", "panic")), "owen": (owen, ADULT), "dog": (dog, ("neutral", "happy")), "onion": (onion, ("neutral",)), "tin": (tin, ("neutral",)), "goat": (goat, ("neutral", "bell")),
          "nina": (nina, ADULT + ("mascara",)), "nina_home": (lambda p, m: nina(p, m, False), ADULT), "alan": (alan, ADULT + ("crying",)), "baker": (baker, ADULT + ("wet",))}
NAMES = sorted([f"cast:{n}:{m}" for n, (_, ms) in PEOPLE.items() for m in ms] + [f"cast:{n}" for n in PEOPLE] + list(ALIAS))


def draw(name):
    _, who, *mood = name.split(":"); s = skia.Surface(W, H); s.getCanvas().clear(0); PEOPLE[who][0](Pen(s.getCanvas()), (mood or [PEOPLE[who][1][0]])[0])
    return s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
