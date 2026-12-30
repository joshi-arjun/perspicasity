"""The "classic" look, after the channel's first video: "theme": "classic" in episode.json. Same script, same timing, other pictures.

White. A black bar across the top with a plain white title. Plain bold black DejaVu Sans. The original coloured wojaks, big, cut off
by the bottom edge. Things appear by hard cut or one quick pop. If a frame starts to look designed, take something out.

The bar carries the setup or the code's name, so the video can be followed with the sound off: "1/9 Don't Tell Anyone", then
"1/9 Share The Receipt" from the moment the voice says it until the next chapter. A scene that has a title and no code shows that title.

Any scene (and any line of a Short) may have a "classic" object. Its fields replace the scene's own in this look only:
bar     a string, or [[text, at], ...]            pos    [x, h] of the wojak: centre, height (820 is life size). flip turns him round
box     [x, y, w, h] for the words                draw   what else is on the page, in front ("back": true: behind):
        {"d": a drawing from doodles.py, x, y, k, rot, flip}, {"wojak", x, y, h, flip} (y: where the bust ends; "ghost": he is not really there) or {"t", x, y, w, h, size, color}
        or {"say", x, y, w, size, side}: a speech bubble, its tail on that side. A chapter with a "draw" moves its face to the left to make room
        (x, y: the middle). All take at and until
fx      {"type": "punch", at, until, k, x, y}: the picture jumps closer. {"type": "fry", at, until}: deep-fried. Twice a video at most
Staged rooms and objects are not redrawn: flat.py turns the black-glass drawings into line drawings.
"""
import io
import math
from functools import lru_cache

import numpy as np
import skia
from PIL import Image, ImageEnhance
from scipy.ndimage import binary_dilation, label

from . import cast
from . import draw as D
from . import flat as F
from .doodles import BITS, FONT, INK, RED, box, circle, fill, line, oval, pen, poly, shape, strike

W, H, BAR = 1920, 1080, 190
GREY, GREEN = "#6a6a6a", "#17a02a"
rect = skia.Rect.MakeXYWH

# ---------- people ----------
# The cast is drawn in greys; here each grey becomes one flat colour. A list is used up in order: the same grey is a shirt first, then hair.
INKS = {
    "priya": {"#3a3a3a": "#f2b134"}, "sister": {"#a9a9a9": "#b5793a", "#5e5e5e": "#6b431c", "#6f6f6f": "#3f9560"}, "mrsbell": {"#5a5a5a": "#8e4fa8", "#c8c8c8": "#f2c200"},
    "mum": {"#858585": "#e98fb0"}, "mum_young": {"#4a4a4a": "#5a3a22", "#8c8c8c": "#a07a52", "#3a3a3a": "#e98fb0"}, "commuter": {"#6e6e6e": "#a8481f", "#b4b4b4": "#e59a6a", "#303030": "#2a4b8d"},
    "pyjamas": {"#d4d4d4": "#b5d5f3", "#6a6a6a": "#3c6fb0", "#4a4a4a": "#5a3a22", "#8e8e8e": "#a07a52"}, "stranger": {"#4c4c4c": "#4f7a40", "#7a7a7a": "#9a5a2a", "#404040": "#5a3212", "#5a5a5a": "#d23b2e", "#8c8c8c": "#ef6a5c", "#4a4a4a": "#8a1a12"},
    "friend": {"#565656": ["#2f8f96"] * 3 + ["#2b2b2b"]}, "lampman": {"#9a9a9a": "#4f86c6", "#cfcfcf": "#f0cf63", "#7a7a7a": "#a5862a"}, "onions": {"#4a4a4a": "#8a5a34"},
    "clive": {"#444444": "#34507c", cast.TIE: "#e02020", "#6e6e6e": "#a9713a"}, "owen": {"#7c7c7c": "#5b9b6a", "#b2b2b2": "#e0a040", "#646464": "#8a5a10"},
    "dog": {"#b2b2b2": "#e0a040", "#646464": "#8a5a10", "#e6e6e6": "#f6e3bd", "#2a2a2a": "#d02020"}, "onion": {"#8a8a8a": ["#6aa84f"] * 3 + ["#d9b98c"], "#dcdcdc": "#f0b45c", "#7c7c7c": "#a5621a"},
    "tin": {"#8a8a8a": "#d9b98c", "#4a4a4a": "#c09a68", "#d2d2d2": "#d9a35a", "#5a5a5a": "#3a6ea5", "#6e6e6e": "#2f5c8c", "#8e8e8e": "#2f5c8c"}, "rosie": {"#c9c9c9": "#f0a63c", "#6a6a6a": "#a5641a", "#555555": "#e0405a"},
    "nina": {"#c4c4c4": "#f3d36b", "#8f8f8f": "#a5862a", "#ececec": "#e3f0fa", "#b8b8b8": "#9dbdd6", "#f6f6f6": "#ffffff", "#9c9c9c": "#f08ab4", "#767676": "#7a5fb0"}, "nina_home": {"#c4c4c4": "#f3d36b", "#8f8f8f": "#a5862a", "#ececec": "#e3f0fa", "#b8b8b8": "#9dbdd6", "#f6f6f6": "#ffffff", "#9c9c9c": "#f08ab4", "#767676": "#7a5fb0"},
    "alan": {"#4e4e4e": "#7b2d4f", "#d6d6d6": "#dcdcdc", "#8b8b8b": "#f2c21b", "#5d5d5d": "#2f9a45", "#c1c1c1": "#f2c21b", "#a1a1a1": "#4aa3e8", "#f2f2f2": "#ffb3b8"}, "baker": {"#5b5b5b": "#3b2a20", "#bdbdbd": "#6fb7e9", "#a1a1a1": "#4aa3e8"},
}


class Pen(cast.Pen):
    def __init__(self, c, who): super().__init__(c); self.m = {k: list(v) if isinstance(v, list) else [v] for k, v in INKS.get(who, {}).items()}
    def ink(self, h): q = self.m.get(h); return h if not q else q.pop(0) if len(q) > 1 else q[0]
    def line(self, pts, w=6.5, color=cast.INK, closed=False): super().line(pts, w, self.ink(color), closed)
    def fill(self, pts, color, closed=True): super().fill(pts, self.ink(color), closed)
    def dot(self, x, y, rx, ry, color=cast.INK): super().dot(x, y, rx, ry, self.ink(color))


@lru_cache(None)
def sprite(name):
    """The owner's original, untouched but for two things: its see-through body is filled with white, and the small grey star an
    image generator left on some shoulders is painted over."""
    name = name.split("+")[0]; name = cast.ALIAS.get(name, name)
    if name.startswith("cast:"):
        _, who, *mood = name.split(":"); s = skia.Surface(cast.W, cast.H); s.getCanvas().clear(0); cast.PEOPLE[who][0](Pen(s.getCanvas(), who), (mood or [cast.PEOPLE[who][1][0]])[0]); return s.makeImageSnapshot()
    im = np.array(Image.open(D.SPRITES / f"{name}.png").convert("RGBA")).astype(np.float32); h, w = im.shape[:2]
    y0, y1, x0 = int(h * .79), int(h * .93), int(w * .90); b = im[y0:y1, x0:]; solid = b[..., 3] > 200
    if solid.mean() > .25:
        cloth = np.median(b[solid][:, :3], 0); star = (b[..., 3] > 20) & (b[..., :3].mean(-1) > cloth.mean() + 9); lab, n = label(binary_dilation(star, iterations=2))
        for k in range(1, n + 1):
            m = lab == k
            if m.sum() > 150: b[m & (b[..., 3] > 90)] = [*cloth, 255]
    clear = im[..., 3] < 128; lab, _ = label(clear); area = np.bincount(lab.ravel()); ids = [i for i in np.argsort(-area) if i and area[i] > 250 and not (lab[0] == i).any()]; codes = D.REGIONS.get(name, "")
    keep = np.isin(lab, [i for i in np.unique(lab[0]) if i] + [i for k, i in enumerate(ids) if codes[k:k + 1] == "x"]); m = binary_dilation(clear & ~keep, iterations=2) & ~keep; a = im[..., 3:] / 255
    im[m] = np.concatenate([im[..., :3] * a + 255 * (1 - a), np.full_like(a, 255)], -1)[m]
    return skia.Image.fromarray(im.clip(0, 255).astype(np.uint8), skia.kRGBA_8888_ColorType)


def wear(c, what, crown):
    """Shades, a paper hat that has seen better parties, a burglar's mask, or the three hairs he had when he was nine ("tuft")."""
    if what == "tuft": [c.drawPath(cast.curve([(crown[0] + a, crown[1] + 14), (crown[0] + b, crown[1] - 40), (crown[0] + d, crown[1] - e)]), pen(11, wob=0)) for a, b, d, e in ((-26, -50, -96, 66), (0, 6, -14, 104), (24, 46, 78, 74))]; return
    if what == "shades":
        c.drawPath(cast.curve([(446, 266), (380, 256), (330, 246), (316, 254), (318, 272)]), pen(9, wob=0)); c.drawPath(cast.curve([(560, 262), (592, 250), (626, 262)]), pen(8, wob=0)); [c.drawCircle(x, 277, 62, fill(INK)) for x in (505, 678)]; return
    if what == "mask": x, y = crown[0] + 104, crown[1] + 236; c.drawPath(cast.curve([(x - 180, y - 34), (x, y - 48), (x + 170, y - 40), (x + 176, y + 50), (x + 60, y + 58), (x, y + 34), (x - 60, y + 64), (x - 184, y + 52)], True), fill(INK)); [(c.drawOval(rect(x + d - 36, y - 18, 72, 42), fill("#ffffff")), c.drawCircle(x + d + 8, y + 4, 15, fill(INK))) for d in (-88, 88)]; return
    c = getattr(c, "raw", c); c.save(); c.translate(*crown); c.rotate(-9); c.scale(.84, .84); cone = skia.Path(); cone.moveTo(-104, 14); cone.quadTo(0, 52, 104, 14); cone.lineTo(6, -206); cone.lineTo(-6, -206); cone.close(); c.drawPath(cone, fill("#ffd93b")); c.save(); c.clipPath(cone, skia.ClipOp.kIntersect, True)
    for y in (-10, -84, -158): c.drawPath(cast.curve([(-130, y + 26), (0, y + 34), (130, y - 26)]), pen(24, "#e23b32", 0))
    c.restore(); c.drawPath(cone, pen(7, wob=0)); c.drawCircle(0, -214, 27, fill("#4aa3e8")); c.drawCircle(0, -214, 27, pen(7, wob=0)); c.restore()


def wojak(c, name, cx, base, h, flip=False):
    """h is the height of an ordinary bust, so a crown or a wig sticks out above it and a face swap never changes his size."""
    c = getattr(c, "raw", c); name, *worn = name.split("+"); im = sprite(name); k = h / 820; c.save(); c.translate(cx, base); c.scale(-k if flip else k, k)
    c.drawImage(im, -460, -im.height() + 2, D.SAMPLING)
    for q in worn: c.save(); c.translate(-460, -im.height()); wear(c, q, D.CROWN.get(":".join(name.split(":")[:2]), (486, 26))); c.restore()
    c.restore()


def figure(c, name, theme, x, y, w, h, t, enter=0.0, flip=False, fill=.9, pop=False):
    """What the staged scenes call: somebody standing in a box."""
    if t < enter: return
    im = sprite(name); limit, side = D.CROP.get(":".join(name.split("+")[0].split(":")[:2]), (1.5, 0)); side = -side if flip else side; k = min(h * fill / (im.height() + (140 if "+hat" in name else 0)), w * limit / im.width()); sw = im.width() * k
    cx = x + w / 2 - side * max(0, sw - w) / 2 + (-1 if not flip else 1) * (im.width() / 2 - 460) * k; wojak(c, name, cx, y + h + 3, 820 * k, flip)


@lru_cache(1)
def old(): m = F.load(figure, Pen, wear); m.stage.THINGS["pelican"] = _pelican; m.shorts.line = m.shorts.caption = F.nothing; m.scenes.chair = chair; return m


def chair(c, x, y, k, theme="", a=1.0):
    if a < .3: return
    c = getattr(c, "raw", c); c.save(); c.translate(x, y); c.scale(k, k); [shape(c, box(*b), "#d9a066", 6) for b in ((-120, -372, 24, 372), (96, -372, 24, 372), (-96, -364, 192, 34), (-96, -300, 192, 34), (-138, -176, 276, 38))]; c.restore()


def _pelican(c, i, t, at, theme): c.translate(-190, -424); c.tint = "#ffffff"; old().grid.pelican(c, theme, None)


# ---------- words ----------
def put(c, s, x, y, w, h, size, color=INK, align="center", valign="middle", under=False, lead=1.2, cut=False):
    """Plain bold text in a box. under: a red mouse line beneath the *marked* words; cut: a red line through all of them."""
    z, rows = D.fit(s, FONT, w, h, size, lead=lead); hh = len(rows) * z * lead; y0 = y + {"middle": (h - hh) / 2, "bottom": h - hh, "top": 0}[valign]; yy = y0; pt = fill(color)
    for n, (ws, lw) in enumerate(rows):
        x0 = x + {"center": (w - lw) / 2, "right": w - lw, "left": 0}[align]; run = None
        for wd, hl, ox in ws:
            blob, adv = D.word(wd, FONT, z); c.drawTextBlob(blob, x0 + ox, yy + z * .97, pt)
            if hl: run = (run[0] if run else x0 + ox, x0 + ox + adv)
        if run and under: a, b = run; c.drawPath(cast.curve([(a - 4, yy + z * 1.14), (a + (b - a) * .4, yy + z * 1.10), (b + 6, yy + z * 1.15)]), pen(max(5, z * .085), RED, 1, n + 2))
        if cut: c.drawPath(cast.curve([(x0 - 14, yy + z * .70), (x0 + lw * .4, yy + z * .62), (x0 + lw + 14, yy + z * .66)]), pen(max(7, z * .11), RED, 1, n + 7))
        yy += z * lead
    return y0, hh, max((lw for _, lw in rows), default=0)


def patch(c, s, x, y, w, h, size, align="center", valign="middle", under=True, lead=1.2):
    """Words over a drawing: wipe a white patch first, as you would."""
    z, rs = D.fit(s, FONT, w, h, size, lead=lead); lw, hh = max(m for _, m in rs), len(rs) * z * lead; x0 = x + {"center": (w - lw) / 2, "right": w - lw, "left": 0}[align]; y0 = y + {"middle": (h - hh) / 2, "bottom": h - hh, "top": 0}[valign]
    c.drawRect(rect(x0 - 16, y0 - 2, lw + 32, hh + 12), fill("#ffffff")); put(c, s, x, y, w, h, size, INK, align, valign, under, lead)


class Beat:
    """p(beat): has it passed? p.t(beat): seconds since. p.u(a, b): how far between two."""
    def __init__(self, at, t): self.at, self.now = at, t
    def __call__(self, b): return self.now >= (self.at(b) if b > 0 else 0) - 1e-6
    def t(self, b): return self.now - (self.at(b) if b > 0 else -9)
    def u(self, a, b): x, y = self.at(a), self.at(b); return D.clamp((self.now - x) / max(y - x, .01))


class pop:
    """In at 118%, down to size in three frames. That is all the animation there is."""
    def __init__(self, c, x, y, since): self.c, self.x, self.y, self.k = c, x, y, 1 + .18 * max(0, 1 - since / .1)
    def __enter__(self): self.c.save(); self.c.translate(self.x, self.y); self.c.scale(self.k, self.k); self.c.translate(-self.x, -self.y)
    def __exit__(self, *a): self.c.restore()


def who(v, p):
    """The name in a "wojak" field right now."""
    return v if isinstance(v, str) else [n for n, a in v if p(a)][-1:][0] if p(v[0][1]) else v[0][0]


def kevin(c, s, p, cx=430, h=770, base=H + 2, flip=False):
    if not s.get("wojak"): return
    cx, h = s.get("pos", (cx, h)); wojak(c, who(s["wojak"], p), cx, base, h, s.get("flip", flip))


def small(c, s, x=880, w=1010, y=1012, align="center"): s and put(c, s, x, y - 64, w, 116, 46, GREY, align, "bottom", lead=1.12)


def name_strip(c, s, cx, y=1022, w=560):
    if not s: return
    z = 40; lw = min(w, D.layout(s, FONT, z, 9999)[0][1]); shape(c, box(cx - lw / 2 - 20, y - 32, lw + 40, 62), "#ffffff", 4); put(c, s, cx - w / 2, y - 31, w, 60, z)


# ---------- scenes ----------
def say(c, s, p, T):
    kevin(c, s, p, 1490 if s.get("side") == "right" else 430, flip=s.get("side") == "right"); x, y, w, h = s.get("box", (50 if s.get("side") == "right" else 880, 230, 1000, 800)); ls = s.get("lines", [])
    if s.get("swap"): ls = [l for l in ls if p(l.get("at", 0))][-1:]
    size = {"big": 100, "hl": 100, "body": 72, "small": 52}; gap = 46; hs = []
    for l in ls: z = l.get("size", size[l.get("style", "big")]); z, rows = D.fit(l["t"], FONT, w, 420, z, lead=1.16); hs.append((z, len(rows) * z * 1.16))
    tot = sum(q[1] + gap for q in hs) - gap; k = min(1, h / max(tot, 1)); yy = y + (h - tot * k) / 2
    for l, (z, hh) in zip(ls, hs):
        if p(l.get("at", 0)):
            with pop(c, x + w / 2, yy + hh * k / 2, p.t(l.get("at", 0))): put(c, l["t"], x, yy, w, hh * k + 3, z * k, l.get("color", INK), under=l.get("style", "big") != "body", lead=1.16, cut="cut" in l and p(l["cut"]))
        yy += (hh + gap) * k
    small(c, s.get("cite") or s.get("source"))


def bubble(c, x, y, w, h, side, tail=True):
    """Drawn with the mouse, tail towards whoever said it."""
    q = skia.Path(); q.addRoundRect(rect(x, y, w, h), 34, 34)
    if tail: a, b = (x + 8, x - 58) if side == "left" else (x + w - 8, x + w + 58); m = y + h * .5; q = skia.Op(q, poly((a, m - 22), (b, m + 26), (a, m + 26)), skia.PathOp.kUnion_PathOp)
    shape(c, q, "#ffffff", 5, seed=int(y) % 7 + 1)


def talk(c, s, p, x0=600, x1=1320, y0=214, y1=1050):
    """Everything said so far, in order, top to bottom. Too much of it, and the oldest leaves."""
    ls = [l for l in s.get("lines", [])]; hs = []
    for l in ls: z, rows = D.fit(l["t"], FONT, 600, 330, 56, lead=1.18); hs.append((z, max(m for _, m in rows), len(rows) * z * 1.18 + 44))
    shown = [n for n, l in enumerate(ls) if p(l.get("at", 0)) and not ("until" in l and p(l["until"]))]; tot = lambda ns: sum(hs[n][2] + 22 for n in ns)
    while len(shown) > 1 and tot(shown) > y1 - y0: shown = shown[1:]
    y = y0 + (max(0, (y1 - y0) - tot(range(len(ls)))) / 2 if tot(range(len(ls))) < y1 - y0 else 0)
    for n in shown:
        l, (z, mw, h) = ls[n], hs[n]; left = l["who"] == "left"; w = mw + 64; x = x0 if left else x1 - w
        with pop(c, x + w / 2, y + h / 2, p.t(l.get("at", 0))): bubble(c, x, y, w, h, l["who"]); put(c, l["t"], x + 32, y + 18, mw + 4, h - 36, z, under=True, lead=1.18)
        y += h + 22


def duo(c, s, p, T):
    for side, cx in (("left", 292), ("right", W - 292)):
        d = s[side]
        if not p(d.get("at", 0)): continue
        x, h = d.get("pos", (cx, 600)); wojak(c, who(d["wojak"], p), x, H + 2, h, side == "right"); name_strip(c, d.get("name"), x)
    talk(c, s, p, *s.get("talk", (600, 1320, 214, 900 if s.get("steps") else 960 if s.get("source") else 1050)))
    for q in [q for q in s.get("steps", []) if p(q.get("at", 0)) and q.get("t")][-1:]: put(c, q["t"], 600, 908, 720, 60, 40)
    small(c, s.get("source"), 650, 620, 1024)


def odds(c, s, p, T):
    """The bench without anybody talking: one number between them."""
    duo(c, {**s, "steps": []}, p, T); st = [q for q in s.get("steps", []) if p(q.get("at", 0))]; v = [q["v"] for q in st if "v" in q][-1:]; cap = [q["t"] for q in st if q.get("t")][-1:]
    if p(s.get("coin", 0)): put(c, str(round(v[0])) if v else "?", 600, 330, 720, 260, 260); v and put(c, "in 100", 600, 590, 720, 90, 72)
    for q in cap: put(c, q, 620, 720, 680, 200, 58)


def stop(c, s, p, T): (duo if s.get("lines") else odds)(c, s, p, T)


def chat(c, s, p, T):
    """A screenshot, more or less. "draft": {t, at, until}: typed, and not sent."""
    kevin(c, s, p); x, w = s.get("phone", (930, 860)); y0 = BAR; draft = s.get("draft"); bot = H - (130 if draft else 14); top = y0 + 104
    c.drawRect(rect(x, y0, w, H), fill("#ffffff")); [line(c, (q, y0), (q, H + 9), w=5, seed=k) for k, q in enumerate((x, x + w))]; c.drawRect(rect(x + 3, y0, w - 6, 96), fill("#ededed")); c.drawLine(x, y0 + 97, x + w, y0 + 97, pen(3, "#9a9a9a", 0)); line(c, (x + 58, y0 + 28), (x + 36, y0 + 50), (x + 58, y0 + 72), w=7); put(c, s.get("name", ""), x + 90, y0, w - 180, 96, 48)
    hs = []
    for m in s["msgs"]:
        if m.get("d"): hs.append((0, 330, 370)); continue
        z, rows = D.fit(m["t"], FONT, w - 260, 400, 44 if m["who"] == "sys" else 52, lead=1.2); hs.append((z, max(q for _, q in rows), len(rows) * z * 1.2 + (24 if m["who"] == "sys" else 40)))
    on = [n for n, m in enumerate(s["msgs"]) if p(m.get("at", 0))]
    while len(on) > 1 and sum(hs[n][2] + 20 for n in on) > bot - top: on = on[1:]
    y = top + 10
    for n in on:
        m, (z, mw, h) = s["msgs"][n], hs[n]; me = m["who"] == "me"
        if m["who"] == "sys": put(c, m["t"], x + 40, y, w - 80, h, z, GREY if m.get("dim") else RED); y += h + 20; continue
        bw = mw + 52; bx = x + w - 28 - bw if me else x + 28
        with pop(c, bx + bw / 2, y + h / 2, p.t(m.get("at", 0))):
            q = skia.Path(); q.addRoundRect(rect(bx, y, bw, h), 20, 20); c.drawPath(q, fill("#bfe0f7" if me else "#e4e4e4"))
            if m.get("d"): c.drawRect(rect(bx + 14, y + 14, bw - 28, h - 28), fill("#ffffff")); c.save(); c.translate(bx + bw / 2, y + h - 34); c.scale(m.get("k", .68), m.get("k", .68)); BITS[m["d"]](c, m, p); c.restore()
            else: put(c, m["t"], bx + 26, y + 18, mw + 4, h - 34, z, align="left")
        y += h + 20
    if draft:
        y = H - 116; c.drawRect(rect(x + 3, y - 8, w - 6, 130), fill("#ededed")); shape(c, box(x + 24, y + 8, w - 160, 84), "#ffffff", 4); gone = "until" in draft and p(draft["until"]); full = draft["t"]; txt = "" if gone else full[:int(len(full) * D.clamp(p.t(draft["at"]) / draft.get("dur", .9)))] if p(draft["at"]) else ""
        z = D.fit(full, FONT, w - 210, 80, 46)[0]; adv = D.layout(txt, FONT, z, 9999)[0][1] if txt.strip() else 0
        if txt.strip(): put(c, txt, x + 44, y + 8, w - 190, 84, z, align="left")
        if T % 1 < .55: c.drawRect(rect(x + 50 + adv, y + 24, 5, 52), fill(INK))
        shape(c, box(x + w - 118, y + 8, 94, 84), "#2f7de0", 4); c.drawPath(poly((x + w - 92, y + 28), (x + w - 44, y + 50), (x + w - 92, y + 72)), fill("#ffffff"))


def stat(c, s, p, T):
    kevin(c, s, p); a = s.get("at", 0)
    if not p(a): return
    with pop(c, 1380, 440, p.t(a)): put(c, s["value"], 900, 270, 960, 330, 320)
    if p.t(a) > .6: c.save(); c.translate(1380, 440); circle(c, {"w": 860 if len(s["value"]) < 4 else 960, "h": 400, "pen": 13}, p); c.restore()
    if p.t(a) > .35: put(c, s["label"], 900, 680, 960, 230, 72, under=True)
    small(c, s.get("source"), 880, 1000, 985)


def bars(c, s, p, T):
    """The chart somebody makes in Paint to win an argument."""
    has = s.get("wojak"); x0, x1 = (800, 1800) if has else (330, 1590); kevin(c, s, p, 380, 700); n = len(s["items"]); mx = max(i["value"] for i in s["items"]) or 1; note = s.get("note"); base = 800 if has else 830; top = 370 if not note else 420; sl = (x1 - x0) / n; bw = min(250, sl * .5)
    line(c, (x0, 240), (x0 + 3, base), (x1, base + 2), w=8, seed=4)
    for k, i in enumerate(s["items"]):
        cx = x0 + sl * (k + .5); put(c, i["label"], cx - sl / 2 + 12, base + 14, sl - 24, 124, 46, lead=1.1)
        if not p(i.get("at", 0)): continue
        h = max(8, (base - top) * i["value"] / mx); shape(c, box(cx - bw / 2, base - h, bw, h), i.get("color", GREEN if i.get("hl") else "#b9b9b9"), 7, k + 3)
        with pop(c, cx, base - h - 60, p.t(i.get("at", 0))): put(c, i.get("text", str(i["value"])), cx - sl / 2, base - h - 122, sl, 118, 96)
    if note and p(note["at"]): put(c, note["t"], x0 + 30, 208, x1 - x0 - 30, 90, 54, RED)
    small(c, s.get("source"), 860 if has else 200, 1040 if has else 1520, 1022)


def rows(c, items, p, x, y, w, h, size=66, num=True):
    n = len(items); rh = min(h / max(n, 1), 230); y += (h - rh * n) / 2; z = min([D.fit(i["t"], FONT, w - 120, rh - 26, size, lead=1.14)[0] for i in items] or [size])
    for k, i in enumerate(items):
        if p(i.get("at", 0)):
            m = i.get("mark", "num" if num else "-"); yy = y + k * rh
            with pop(c, x + w / 2, yy + rh / 2, p.t(i.get("at", 0))):
                c.save(); c.translate(x + 42, yy + rh / 2)
                if m == "check": BITS["tick"](c, {"w": 70}, p)
                elif m == "x": BITS["cross"](c, {"w": 60, "h": 60, "pen": 12}, p)
                elif m != "none": put(c, "?" if m == "?" else f"{k + 1}." if m == "num" else "-", -46, -60, 92, 120, z)
                c.restore(); put(c, i["t"], x + 108, yy, w - 112, rh, z, align="left", lead=1.14, cut="cut" in i and p(i["cut"]))


def list_(c, s, p, T):
    kevin(c, s, p); x, y, w, h = s.get("box", (860, 230, 1020, 790) if s.get("wojak") else (260, 230, 1400, 790)); rows(c, s["items"], p, x, y, w, h, s.get("size", 68)); small(c, s.get("source"), y=1000)


def study(c, s, p, T): say(c, {"wojak": "smart_glasses_notes", "box": (880, 215, 1000, 750), **s, "lines": [{"style": "body", "size": 66, **q} for q in s["points"]]}, p, T)


def vs(c, s, p, T):
    line(c, (W / 2, BAR), (W / 2 + 4, H), w=8)
    for k, side in enumerate(("left", "right")):
        d = s[side]; x = k * W / 2
        if k and not p(d.get("at", 0)): continue
        wojak(c, who(d["wojak"], p), x + 200, H + 2, 520, False); put(c, d["title"], x + 20, 206, W / 2 - 40, 130, 96, INK if s["left"]["title"] != "STOP" else RED if not k else GREEN); n = len(d["items"])
        for j, i in enumerate(d["items"]):
            if p(i.get("at", 0)):
                yy = 400 + j * 600 / n
                with pop(c, x + 660, yy + 60, p.t(i.get("at", 0))): put(c, i["t"], x + 395, yy, 540, 600 / n - 20, 62)


def loop(c, s, p, T):
    ns = s["nodes"]; n = len(ns); cx, cy, rx, ry = W / 2, 640, 620, 320
    if s.get("wojak"): wojak(c, who(s["wojak"], p), cx, cy + 210, 400)
    pt = lambda a: (cx + rx * math.cos(a), cy + ry * math.sin(a))
    for k, q in enumerate(ns):
        a = -math.pi / 2 + 2 * math.pi * k / n
        if p(ns[k + 1]["at"] if k < n - 1 else s.get("close", ns[-1].get("at", 0) + .6)):
            u = [a + 2 * math.pi / n * (.36 + .28 * j / 4) for j in range(5)]; pts = [pt(v) for v in u]; BITS["arrow"](c, {"a": pts[0], "b": pts[-1], "bend": -20, "color": INK, "pen": 9, "head": 36}, p)
        if p(q.get("at", 0)):
            x, y = pt(a)
            with pop(c, x, y, p.t(q.get("at", 0))): put(c, q["t"], x - 260, y - 75, 520, 150, 56)


def chapter(c, s, p, T):
    """A face, and with "draw" one stupid thing beside it (it stands around x 1400, y 1000). On its own, the face jumps closer halfway, or back."""
    gag = s.get("draw"); x, h = s.get("pos", (500, 800) if gag else (960, 830)); n = s.get("_i", 0); near = not gag and "rosie" not in str(s["wojak"]) and (n % 3 == 1 and p(.5) or n % 3 == 2 and not p(.5)); wojak(c, who(s["wojak"], p), x - 30 * near, H + 2 + 400 * near, h * (1.55 if near else 1), s.get("flip", False))


def crowd(c, s, p, T):
    names = s.get("extras") or ["neutral_npc"]; put_at = [(140 + k * 274 + (r % 2) * 90, 640 + r * 190) for r in range(3) for k in range(-1, 8)]
    for n, (x, y) in enumerate(put_at): wojak(c, names[n % len(names)], x, y, 330)
    wojak(c, who(s["wojak"], p), 960, 900, 460)
    if p(s.get("at", .5)): c.save(); c.translate(972, 660); circle(c, {"w": 470, "h": 500}, p); c.restore()
    c.drawRect(rect(0, 890, W, 200), fill("#ffffff")); line(c, (0, 890), (W, 890)); p(s.get("text_at", 0)) and put(c, s["text"], 60, 900, W - 120, 170, 72, under=True)


def quote(c, s, p, T): say(c, {"box": (880, 230, 1000, 800) if s.get("wojak") else (160, 230, W - 320, 800), **s, "lines": [{**l, "size": int(l.get("size", 118) * (.86 if s.get("wojak") else 1.05)), "style": "big"} for l in s["lines"]]}, p, T)


def curve(c, s, p, T):
    x0, y0, w, h = 210, 930, 1500, 620; line(c, (x0, 240), (x0 + 3, y0), (x0 + w + 60, y0 + 3), w=8); put(c, s["x"], x0, 960, w, 70, 40); c.save(); c.translate(110, 600); c.rotate(-90); put(c, s["y"], -300, -40, 600, 80, 44); c.restore()
    P = [(x0 + a * w, y0 - b * h) for a, b in s["points"]]; q = skia.Path(); q.moveTo(*P[0])
    for (ax, ay), (bx, by) in zip(P, P[1:]): m = (ax + bx) / 2; q.cubicTo(m, ay, m, by, bx, by)
    m = skia.PathMeasure(q, False); u = D.clamp(p.t(s.get("at", 0)) / s.get("dur", 2)); g = skia.Path(); m.getSegment(0, m.getLength() * u, g, True); u > 0 and c.drawPath(g, pen(13, RED, 1.6))   # the mouse, drawing it
    for l in s.get("labels", []):
        if not p(l.get("at", 0)): continue
        x, y = x0 + l["x"] * w, y0 - l["y"] * h; z, rs = D.fit(l["t"], FONT, 640, 150, 58); W2 = max(v for _, v in rs); hh = len(rs) * z * 1.2; up = l.get("up", True); bx = min(max(x0 + 30, x - W2 / 2 if up else x + 60) + l.get("dx", 0), W - 40 - W2); by = max(210, y - hh - 40) if up else y + 26
        c.drawCircle(x, y, 15, fill(INK))
        with pop(c, bx + W2 / 2, by, p.t(l.get("at", 0))): put(c, l["t"], bx, by, W2 + 4, hh + 2, z)


def meter(c, s, p, T):
    kevin(c, s, p); st = [q for q in s["steps"] if p(q.get("at", 0))]; v, cap = st[-1]["v"], [q["t"] for q in st if q.get("t")][-1:]; x, y, w, h = 900, 400, 940, 150; put(c, s["label"] + ":", x, 270, w, 100, 58)
    c.drawRect(rect(x, y, max(6, w * v), h), fill(s.get("color", GREEN if v > .3 and s.get("label", "").startswith("habit") else RED))); shape(c, box(x, y, w, h), None, 8)
    if not s.get("plain"):   # "plain": no number, for a bar that only illustrates
        with pop(c, x + w / 2, 660, p.t(st[-1].get("at", 0))): put(c, f"{round(v * 100)}%", x, 580, w, 150, 120)
    for q in cap: put(c, q, x, 640 if s.get("plain") else 760, w, 220, 76 if s.get("plain") else 68, under=True)


def cta(c, s, p, T):
    kevin(c, s, p); put(c, s["t"], 880, 230, 1000, 460, 104, under=True, lead=1.12)
    if p(s.get("at", .5)):
        with pop(c, 1380, 800, p.t(s.get("at", .5))): put(c, s.get("btn", "Subscribe").lower(), 880, 740, 1000, 120, 84, RED); BITS["arrow"](c, {"a": (1380, 870), "b": (1350, 1040), "bend": -34}, p)


def props(c, s, p, T):
    it = s["items"]; n = len(it); w = (W - 120) / n; o = old(); st = [q for q in s.get("steps", []) if p(q.get("at", 0))][-1:]; bot = 850; tags = []
    for k, i in enumerate(it):
        x = 60 + w * (k + .5)
        if not p(i.get("at", 0)): continue
        a = lambda j: 1.0 if p(i["pieces"][j]) else 0.0   # noqa: B023
        if i.get("set") == "room":
            for j in range(12): r = j % 3; back = j < 6; sd = 1 if j // 3 % 2 else -1; q = i.get("pieces"); (not q or p.t(q[0]) > j * .05) and _old(c, "chair", x + sd * (330 + r * 190 + (0 if back else 40)), 700 if back else bot, .62 if back else .8)
            wojak(c, who(i["wojak"], p), x, bot + 4, 520); c.drawRect(rect(x - 300, bot - 40, 600, 60), fill("#d9a066")); shape(c, box(x - 300, bot - 40, 600, 60), None)
            for j in range(4): (not i.get("pieces") or p.t(i["pieces"][1]) > j * .1) and _old(c, "crisps", x - 200 + 133 * j, bot - 38, .55)
            continue
        if "wojak" in i: wojak(c, who(i["wojak"], p), x, bot + 60, 600, bool(i.get("flip"))); i.get("t") and tags.append((i["t"], x)); continue
        with pop(c, x, 600, p.t(i.get("at", 0))): c.save(); c.translate(x, bot - (80 if i.get("t") else 30)); q = F.Canvas(c); q.tint = PROP.get(i["prop"]); o.scenes.prop(q, i["prop"], 0, 0, 1.25 if n > 1 else 1.4, p.now, a if i.get("pieces") else (lambda j: 1.0), "classic"); c.restore()
        if i.get("t") and p(i.get("t_at", i.get("at", 0))): put(c, i["t"], x - w / 2 + 10, bot - 74, w - 20, 80, 52)
    c.drawRect(rect(0, bot + 18, W, 300), fill("#ffffff")); line(c, (0, bot + 18), (W, bot + 18), w=5)
    for q in tags: name_strip(c, q[0], q[1], bot - 30)
    for q in st: put(c, q["t"], 60, bot + 26, W - 120, 130 if s.get("cite") else 180, 66, under=True)
    small(c, s.get("cite"), 60, W - 120, 1012)


PROP = {"dish": "#8ec5ea", "contract": "#ffffff", "toaster": "#c9d3da", "hats": "#c89a63", "numbers": "#d8d8d8", "words": "#ffffff", "neat": "#d9a066", "messy": "#d9a066"}


def _old(c, what, x, y, k):
    c.save(); c.translate(x, y); q = F.Canvas(c); S = old().scenes
    if what == "chair": chair(c, 0, 0, k)
    else: q.tint = "#f0a63c"; S.bowl(q, 0, 0, k * 1.6, "classic")
    c.restore()


def ride(c, s, p, T):
    """The number 9, a face at a time: the driver's view of who gets on. The street does not move; the goat does."""
    c.save(); c.translate(0, 60); q = F.Canvas(c); s = {**s, "title": ""}; old().scenes.ride(q, {k: v for k, v in s.items() if k not in ("steps", "lines")}, p.now, p.at, "classic", W, H, T); c.restore(); c.drawRect(rect(0, 0, W, BAR + 80), fill("#ffffff")); c.drawRect(rect(0, 850, W, 300), fill("#ffffff"))
    for l in [l for l in s.get("lines", []) if p(l["at"])][-1:]: patch(c, l["t"], l.get("x", 520), l.get("y", 330) + 40, 640, 200, 66)
    for l in [l for l in s.get("steps", []) if p(l["at"])][-1:]: put(c, l["t"], 60, 880, W - 120, 170, 76)


TINT = {"sofa": "#d9594c", "seat": "#d9594c", "table": "#d9a066", "counter": "#d9a066", "chair": "#d9a066", "mug": "#6fb7e9", "toaster": "#c9d3da", "soup": "#f0a63c", "pie": "#eeb356", "bigpie": "#eeb356", "pietop": "#eeb356", "bags": "#ffffff", "mop": "#ffffff", "parcel": "#c89a63", "piano": "#8a5a34", "coats": "#4f7a40",
        "palm": "#ffffff", "bench": "#4f86c6", "pole": "#f2c21b", "lasagne": "#e9783b", "bowls": "#f0a63c", "bay": "#b87d45", "corridor": "#b87d45", "leafdoor": "#b87d45", "door": "#b87d45", "rope": "#d23b2e", "hats": "#ffd93b", "washing": "#dff0fa", "parapet": "#d8d8d8", "bigkey": "#f2c21b", "turnkey": "#ffffff", "mess": "#d9a066"}


def stage(c, s, p, T):
    """Rooms: bare line drawings on white, with the furniture coloured in."""
    o = old().stage; at, t = p.at, p.now; shots = s.get("shots") or [s]; n = max([k for k, q in enumerate(shots) if p(q.get("at", 0))] or [0]); q = {**shots[n], **(shots[n].get("classic") or {})}
    c.save(); dy = q.get("dy", 95); c.translate(0, dy); g = F.Canvas(c); g.tint = None; o.SETS[q.get("set", "plain")](g, q.get("opt", {}), "classic")
    for i in q["put"]:
        g.tint = i.get("tint", TINT.get(i.get("draw"))); i = {**i, "a": 1, "moves": [m for m in i.get("moves", [])]} if i.get("a", 1) >= .3 else i
        if "clip" in i: i = {**i, "clip": [i["clip"][0], i["clip"][1] - (200 if i["clip"][1] < 5 else 0), i["clip"][2], i["clip"][3] + 300]}
        c.save(); o.put(g, i, t, at, "classic"); c.restore()
    c.restore()
    for l in [l for l in q.get("lines", []) if p(l.get("at", 0))][-1:]:
        if "until" in l and p(l["until"]): continue
        y = max(212, l.get("y", 130) + dy)
        with pop(c, l.get("x", 1040) + l.get("w", 800) / 2, y + 80, p.t(l.get("at", 0))): patch(c, l["t"], l.get("x", 1040), y, l.get("w", 800), l.get("h", 300), int(l.get("size", 108) * .84), align=l.get("align", "left"), valign="top", under=True, lead=1.14)


SCENES = dict(say=say, duo=duo, stop=stop, chat=chat, stat=stat, bars=bars, study=study, list=list_, vs=vs, loop=loop, chapter=chapter, crowd=crowd, quote=quote, curve=curve, meter=meter, cta=cta, props=props, ride=ride, stage=stage)


def card(c, s, p, T): wojak(c, who(s["wojak"], p), 430, H + 2, 770); put(c, s["body"], 880, 240, 1000, 780, 76, under=True)
def opener(c, s, p, T): wojak(c, who(s["wojak"], p), 960, H + 2, 830)


SCENES.update(card=card, opener=opener)


# ---------- everything a scene can add ----------
def extras(c, s, p, back):
    for i in s.get("draw", []):
        if bool(i.get("back")) != back or not p(i.get("at", 0)) or "until" in i and p(i["until"]): continue
        if "wojak" in i: "ghost" in i and c.saveLayerAlpha(None, 90); wojak(c, who(i["wojak"], p), i["x"], i.get("y", H + 2), i.get("h", 600), bool(i.get("flip"))); "ghost" in i and c.restore(); i.get("name") and name_strip(c, i["name"], i["x"]); continue
        with pop(c, i["x"], i["y"], p.t(i.get("at", 0)) if i.get("at", 0) > 0 else 9):
            if "say" in i: w = i.get("w", 520); z, rs = D.fit(i["say"], FONT, w, 400, i.get("size", 84), lead=1.16); bw, bh = max(m for _, m in rs) + 80, len(rs) * z * 1.16 + 56; bubble(c, i["x"] - bw / 2, i["y"] - bh / 2, bw, bh, i.get("side", "left")); put(c, i["say"], i["x"] - bw / 2 + 40, i["y"] - bh / 2 + 24, bw - 78, bh - 46, z, under=True, lead=1.16); continue
            if "t" in i and "d" not in i: w, h = i.get("w", 600), i.get("h", 200); put(c, i["t"], i["x"] - w / 2, i["y"] - h / 2, w, h, i.get("size", 60), i.get("color", INK), i.get("align", "center"), under=True, cut="cut" in i and p(i["cut"])); continue
            c.save(); c.translate(i["x"], i["y"]); c.rotate(i.get("rot", 0)); k = i.get("k", 1); c.scale(-k if i.get("flip") else k, k); BITS[i["d"]](c, i, p); c.restore()


def bar(c, text, w=W, h=BAR, size=100, top=0):
    c.drawRect(rect(0, 0, w, h), fill("#000000")); text = text.replace("*", ""); z = size
    while z > size * (.66 if h - top < 300 else .95) and D.layout(text, FONT, z, 99999)[0][1] > w - 90: z -= 2
    j = (sum(map(ord, text)) % 5 - 2) * 2   # nobody lines these up exactly
    put(c, text, 45, top + j, w - 90, h - top, z if D.layout(text, FONT, z, 99999)[0][1] <= w - 90 else size * .8, "#ffffff", lead=1.12)


def codes(s): q = s.get("code") or []; return q if isinstance(q, list) else [q]


def heading(e, tl, k, t, at):
    """What the bar says now."""
    s = tl[k]["s"]; p = Beat(at, t); b = s.get("bar")
    if b is not None: return b if isinstance(b, str) else [q for q, a in b if p(a)][-1:][0] if p(b[0][1]) else b[0][0]
    story = e.get("kind") == "story"; n = s.get("_codes") or 0; tag = lambda q: f"{q['n']}/{n} {q['t']}"
    if s["type"] == "chapter": return s["title"] if not isinstance(s.get("n"), int) else f"{s['n']} o'clock. {s['title']}" if story else f"{s['n']}/{s['_n']} {s['title']}"
    if s["type"] in ("card", "opener"): return s["title"]
    here = [q for q in codes(s) if p(q.get("at", 0))]
    if here: return tag(here[-1])
    if s.get("title"): return s["title"]
    j = k - 1
    while j >= 0:   # back to the last chapter: a code that has been named stays up
        q = tl[j]["s"]
        if codes(q): return tag(codes(q)[-1])
        if q["type"] == "chapter": return q["title"] if story or not isinstance(q.get("n"), int) else f"{q['n']}/{q['_n']} {q['title']}"
        j -= 1
    return e.get("intro_label", "Intro")


@lru_cache(8)
def fried(key):
    """One picture, sent round the group chat forty times."""
    im = Image.fromarray(_raw.pop(key)); w, h = im.size; im = im.resize((w // 3, h // 3))
    im = ImageEnhance.Color(im).enhance(4.5); im = ImageEnhance.Contrast(im).enhance(1.9); a = np.asarray(im).astype(np.float32); a = a * [1.08, .93, .72] + np.random.default_rng(4).normal(0, 20, a.shape); im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    for _ in range(3): b = io.BytesIO(); im.save(b, "JPEG", quality=7); im = Image.open(io.BytesIO(b.getvalue())).convert("RGB")
    im = ImageEnhance.Sharpness(im.resize((w, h), Image.BILINEAR)).enhance(5); return skia.Image.fromarray(np.dstack([np.asarray(im), np.full((h, w), 255, np.uint8)]), skia.kRGBA_8888_ColorType)


_raw = {}


def page(c, e, tl, k, t, at, T, w, h):
    s = tl[k]["s"]; p = Beat(at, t); c.drawColor(skia.ColorWHITE)
    if s["type"] == "clip" or h > w: short(c, s, p, T); return
    c.save(); on = [f for f in s.get("fx", []) if f["type"] == "punch" and p(f["at"]) and not ("until" in f and p(f["until"]))][-1:]
    for f in on: z = f.get("k", 1.4); c.translate(f.get("x", 430), f.get("y", 640)); c.scale(z, z); c.translate(-f.get("x", 430), -f.get("y", 640))
    extras(c, s, p, True); SCENES[s["type"]](c, s, p, T); extras(c, s, p, False); c.restore(); bar(c, heading(e, tl, k, t, at))


def frame(c, e, tl, k, t, at, T, w, h):
    s = tl[k]["s"]; p = Beat(at, t)
    for n, f in enumerate(s.get("fx", [])):
        if f["type"] == "fry" and p(f["at"]) and not ("until" in f and p(f["until"])):
            key = (round(tl[k]["t0"], 3), n, w)
            if key not in _done: q = skia.Surface(w, h); tt = at(f["at"]) + .2; page(q.getCanvas(), e, tl, k, tt, at, tl[k]["t0"] + tt, w, h); _raw[key] = q.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]; _done.add(key)
            c.drawImage(fried(key), 0, 0); return
    page(c, e, tl, k, t, at, T, w, h)


_done = set()


# ---------- Shorts: the line in the bar, one picture under it ----------
SBAR = 470


def short(c, s, p, T):
    look = s.get("look", "frame"); txt = s.get("cap") or s.get("t") or s.get("title") or ""; extras(c, s, p, True)
    if s["type"] in ("card", "opener"): txt = s["title"]; wojak(c, who(s["wojak"], p), 540, 1922, 1000); s.get("body") and put(c, s["body"], 60, SBAR + 30, 960, 420, 76)
    elif s.get("blank"): pass
    elif look == "phone": s_phone(c, s, p, T)
    elif look == "two" or look == "split":
        for side, cx in (("left", 250), ("right", 830)):
            d = s[side]; (d.get("wojak") and wojak(c, who(d["wojak"], p), cx, 1640, 620, side == "right"))
            if d.get("object"): c.save(); c.translate(cx - 540, 500); c.scale(.8, .8); old().shorts.OBJECTS[d["object"]](F.Canvas(c), d, p.now, p.at, "classic", (240, 300, 600, 700)); c.restore()
        c.drawRect(rect(0, 1636, 1080, 300), fill("#ffffff")); line(c, (0, 1636), (1080, 1636), w=8)
        if s.get("speaker"): x = 250 if s["speaker"] == "left" else 830; BITS["arrow"](c, {"a": (x, SBAR + 40), "b": (x, 930), "bend": 24}, p)
    elif look == "object" and s.get("object"): c.save(); c.translate(0, 480); g = F.Canvas(c); g.tint = s.get("tint"); old().shorts.OBJECTS[s["object"]](g, s, p.now, p.at, "classic", None); c.restore()
    elif look in ("feed", "ring", "profile", "lie", "list"): c.save(); c.translate(0, 380); old().shorts.LOOKS[look](F.Canvas(c), s, p.now, p.at, "classic", T if look != "list" else 1080); c.restore()
    elif look == "type": wojak(c, who(s["wojak"], p), 540, 1922, 760); put(c, s.get("big", txt), 60, SBAR + 60, 960, 560, 130, under=True)
    else: wojak(c, who(s["wojak"], p), s.get("pos", (540, 0))[0], 1922, s.get("pos", (0, 1180))[1], bool(s.get("flip")))
    extras(c, s, p, False); bar(c, txt, 1080, SBAR, 92, 90)


def s_phone(c, s, p, T):
    """The same screenshot, full width. The keyboard is off the bottom of the picture."""
    y0 = SBAR; c.drawRect(rect(0, y0, 1080, 130), fill("#ededed")); c.drawLine(0, y0 + 130, 1080, y0 + 130, pen(3, "#9a9a9a", 0)); line(c, (76, y0 + 38), (48, y0 + 66), (76, y0 + 94), w=9); put(c, s.get("name", ""), 120, y0, 840, 130, 62); draft = s.get("draft"); bot = 1500 - (140 if draft else 0); hs = []
    for m in s["msgs"]:
        if m.get("wojak"): hs.append((0, 420, 360)); continue
        z, rs = D.fit(m["t"], FONT, 700, 500, 46 if m["who"] == "sys" else 62, lead=1.2); hs.append((z, max(q for _, q in rs), len(rs) * z * 1.2 + (16 if m["who"] == "sys" else 48)))
    on = [n for n, m in enumerate(s["msgs"]) if m.get("at", 0) <= 0 or p(m["at"])]
    while len(on) > 1 and sum(hs[n][2] + 24 for n in on) > bot - y0 - 150: on = on[1:]
    y = y0 + 156
    for n in on:
        m, (z, mw, h) = s["msgs"][n], hs[n]; me = m["who"] == "me"
        if m["who"] == "sys": put(c, m["t"], 60, y, 960, h, z, GREY); y += h + 24; continue
        o = 100 if m.get("face") else 0; bw = mw + 60; bx = 1044 - bw if me else 36 + o
        if o: c.save(); q = oval(84, y + h - 44, 44, 44); c.drawPath(q, fill("#ededed")); c.clipPath(q, skia.ClipOp.kIntersect, True); wojak(c, m["face"], 82, y + h + 6, 116); c.restore(); c.drawPath(q, pen(4, wob=0))
        with pop(c, bx + bw / 2, y + h / 2, 9 if m.get("at", 0) <= 0 else p.t(m["at"])):
            q = skia.Path(); q.addRoundRect(rect(bx, y, bw, h), 24, 24); c.drawPath(q, fill("#bfe0f7" if me else "#e4e4e4"))
            if m.get("wojak"): c.save(); c.clipRect(rect(bx + 14, y + 14, bw - 28, h - 28)); c.drawColor(skia.ColorWHITE); wojak(c, m["wojak"], bx + bw / 2, y + h - 12, 320); c.restore()
            else: put(c, m["t"], bx + 30, y + 22, mw + 4, h - 42, z, align="left")
        y += h + 24
    if draft:
        c.drawRect(rect(0, bot, 1080, 160), fill("#ededed")); shape(c, box(36, bot + 24, 850, 110), "#ffffff", 4); a = draft.get("at", 0); n = len(draft["t"]); gone = "until" in draft and p(draft["until"]); txt = "" if gone else draft["t"][:int(n * D.clamp(p.t(a) / .5 if draft.get("dur") else 1))] if p(a) else ""; adv = D.layout(txt, FONT, 60, 9999)[0][1] if txt.strip() else 0
        if txt.strip(): put(c, txt, 64, bot + 24, 800, 110, 60, align="left")
        if T % 1 < .55: c.drawRect(rect(72 + adv, bot + 46, 6, 66), fill(INK))
        shape(c, box(916, bot + 24, 128, 110), "#2f7de0", 4); c.drawPath(poly((950, bot + 48), (1016, bot + 79), (950, bot + 110)), fill("#ffffff"))


# ---------- wiring ----------
def adapt(e):
    """The episode as this look tells it: every "classic" object folded into its scene or line. Other looks drop them."""
    on = e.get("theme") == "classic"; f = lambda s: {**{k: v for k, v in s.items() if k != "classic"}, **(s.get("classic") or {} if on else {})}
    e = {**e, "scenes": [f(s) for s in e["scenes"]]}
    for k in ("thumb", "thumb_b"):
        if k in e: e[k] = f(e[k])
    if e.get("short"): e["short"] = {**e["short"], **({"lines": [f(q) for q in e["short"]["lines"]]} if e["short"].get("lines") else {})}
    return e


def warm(names): old(); [sprite(n) for n in names]


# ---------- thumbnails ----------
def _save(s, path): s.makeImageSnapshot().save(str(path), skia.kPNG)


def thumbnail(e, path):
    """Video 1's: a bar, a wojak, one line. Judge it at 246x138."""
    t = e["thumb"]; s = skia.Surface(1280, 720); c = s.getCanvas(); c.drawColor(skia.ColorWHITE); p = Beat(lambda b: 0, 9); x, h = t.get("pos", (330, 500)); two = D.layout(t["title"].replace("*", ""), FONT, 88, 9999)[0][1] > 1190; h = t.get("pos", (0, 410 if two else 500))[1]; hh = t.get("bar_h", 300 if two else 205); extras(c, t, p, True); wojak(c, t["wojak"], x, 722, h, bool(t.get("flip"))); extras(c, t, p, False)
    if t.get("text"): put(c, t["text"], *t.get("box", (610, 225, 650, 470)), t.get("size", 100), under=True)
    bar(c, t["title"], 1280, hh, t.get("bar_size", 132)); _save(s, path)


ART = {"skull": "#ffffff", "banana": "#ffd93b", "cupboard": "#c98f55", "moon": "#ffd93b", "pelican": "#ffffff", "pie": "#eeb356", "mop": "#ffffff", "flag": "#ffffff", "photo": "#ffffff", "mugs": "#6fb7e9", "alone": "#d9a066"}


def thumbnail_b(e, path):
    """The grid, as the kind people make in a hurry: a black bar, thin black lines, a word and a picture in each box."""
    t = e["thumb_b"]; s = skia.Surface(1280, 720); c = s.getCanvas(); c.drawColor(skia.ColorWHITE); top = 150; ch = (720 - top) / 2; ts = t["tiles"]; units = sum(q.get("wide", 1) for q in ts); cols = math.ceil(units / 2); o = old().grid; n = 0; p = Beat(lambda b: 0, 9)
    for k, q in enumerate(ts):
        if q.get("art") == "goat": q = {**q, "wojak": "cast:goat"}
        w1 = 1280 / cols; wide = q.get("wide", 1); wide += (cols - n % cols - wide) if k == len(ts) - 1 else 0; x, y, w = n % cols * w1, top + n // cols * ch, wide * w1; n += wide; c.save(); c.clipRect(rect(x, y, w, ch)); big = t.get("size", 42) if t.get("size", 42) < 90 else 42; lab = 96 if wide < 2 or big > 42 else 60
        if "wojak" in q: wojak(c, q["wojak"], x + w / 2, y + ch + 2, ch - lab)
        elif "d" in q: c.save(); c.translate(x + w / 2, y + ch - 14 + q.get("dy", 0)); c.scale(q.get("k", .5), q.get("k", .5)); BITS[q["d"]](c, q, p); c.restore()
        else: fn, aw, ah = o.ART[q["art"]]; z = min((w - 30) / aw, (ch - lab - 14) / ah); c.save(); c.translate(x + (w - aw * z) / 2, y + lab + (ch - lab - ah * z) * (1 if q["art"] in o.BLEED else .4)); c.scale(z, z); g = F.Canvas(c); g.tint = ART.get(q["art"]); fn(g, "classic", RED if q.get("hot") else None); c.restore()
        put(c, q["t"], x + 10, y + 6, w - 20, lab, big, lead=1.04); c.restore(); shape(c, box(x, y, w, ch), None, 6, k + 1)
    bar(c, t["title"], 1280, top, 104); _save(s, path)
