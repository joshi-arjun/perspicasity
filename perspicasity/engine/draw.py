"""Drawing primitives: themes, fonts, sprites, text layout, easing."""
import json, math, re
from functools import lru_cache
from pathlib import Path
import numpy as np
import skia
from PIL import Image
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, gaussian_filter, label
from . import cast

ROOT = Path(__file__).resolve().parent.parent
SPRITES = ROOT.parent / "assets" / "wojaks"
CACHE = ROOT / ".cache"


def mix(a, b, k): return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-k)+int(b[i:i+2],16)*k):02x}" for i in (1, 3, 5))


def _theme(p):
    """Five colours, darkest first, plus one accent -> obsidian: black glass, lit from the top left.

    On black a drop shadow is invisible, so form is carried by light instead: panels are lifted a few
    percent, their top-left edge catches a hairline of light, wells are cut to pure black, and silver
    glows a little. Every grey is strictly neutral (R=G=B): a tinted near-black turns blotchy in 4:2:0 video.
    Text greys are kept at 7:1 or better on a panel.
    """
    c = p["colors"]; bg = c[1]
    return dict(bg=bg, deep=c[0], mid=c[2], soft=mix(c[3], c[4], .38), mute=c[3], ink=c[4], accent=p["accent"],
                panel=(mix(bg, "#ffffff", .060), bg, mix(bg, c[0], .62)), silver=("#ffffff", mix(c[3], c[4], .55), mix(c[3], c[2], .22)),
                shirt=mix(c[2], c[3], .13), prop=c[3], halo=mix(c[2], c[3], .08),
                head="Poppins-Medium", body="Poppins-Medium", light="Poppins-Regular")


THEMES = {k: _theme(v) for k, v in json.loads((ROOT / "palettes.json").read_text()).items()}

# Every sprite's transparent body regions, ordered by area:
# s=shirt  k=skin  b=prop colour  w=white  x=leave transparent
REGIONS = {
    "book_nerd_stack": "sbbkkxb", "boss_angry_pointing": "sxsswss", "broke_empty_wallet": "skkssss",
    "camera_memory": "skks", "chef_healthy_meal": "ssbks", "coffee_corporate_zombie": "ssbk",
    "gambler_stressed_chart": "skkxx", "gym_bro_sweatband": "skkbb", "laptop_midnight_grind": "wwww",
    "mind_blown_realization": "skks", "phone_2am_stare": "skkss", "romantic_rose_nervous": "sskss",
    "smart_glasses_notes": "ss", "smug_shades": "wwwwwwwwwwwwwwwww", "stonks_smug_suit": "ww",
    "stubborn_arms_crossed": "skkkkx", "thinking_chin": "sks", "time_clock_panic": "sk",
    "walking_outdoors_sun": "sswss",
}
NAMES = sorted(p.stem for p in SPRITES.glob("*.png")) + cast.NAMES
WEAR = ("hat", "shades", "tuft", "mask")   # "happy_smiling+hat": put on over any face, so nobody has to change clothes for it (tuft and mask: classic only)
NAMES += [f"{n}+{q}" for n in NAMES for q in WEAR]


def rgb(h, a=255):
    h = h.lstrip("#")
    return skia.ColorSetARGB(a, int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def paint(color, a=1.0, **kw):
    c = rgb(color) if isinstance(color, str) else color
    return skia.Paint(Color=skia.ColorSetA(c, int(255 * max(0, min(1, a)))), AntiAlias=True, **kw)


def stroke(color, w, a=1.0, boil=None):
    p = paint(color, a, Style=skia.Paint.kStroke_Style, StrokeWidth=w)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    if boil is not None:  # hand-drawn wobble, re-seeded ~6x a second
        p.setPathEffect(skia.DiscretePathEffect.Make(26, 2.2, int(boil * 6)))
    return p


# ---------- easing ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def out_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def out_back(x, s=1.7): x = clamp(x) - 1; return x * x * ((s + 1) * x + s) + 1
def prog(t, start, dur): return clamp((t - start) / dur)


# ---------- text ----------
@lru_cache(None)
def face(name): return skia.Typeface.MakeFromFile(str(ROOT / "assets/fonts" / f"{name}.ttf"))


@lru_cache(4096)
def font(name, size):
    f = skia.Font(face(name), size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


MISSING = []  # QA reads this: characters no bundled font can draw


@lru_cache(8192)
def wfont(word, name, size):
    """The requested font, or the first bundled one that has every glyph in this word."""
    for n in (name, "Prompt-Medium"):   # Prompt: same geometry, and it has the arrows Poppins lacks
        if all(face(n).unicharToGlyph(ord(ch)) for ch in word): return font(n, size)
    MISSING.append(word)
    return font(name, size)


TRACK = {"Poppins-Medium": -.022, "Poppins-SemiBold": -.028, "Poppins-Bold": -.03, "Poppins-Regular": -.008}  # em; big type is set tight


@lru_cache(16384)
def word(w, name, size):
    """(drawable blob, advance) for one word, tracked."""
    f = wfont(w, name, size); tr = TRACK.get(name, 0) * size * min(1, size / 60); g = f.textToGlyphs(w); adv = f.getWidths(g)
    xs, x = [], 0.0
    for a in adv: xs.append(x); x += a + tr
    return skia.TextBlob.MakeFromPosTextH(w, xs, 0, f), x - tr


def words_of(text):
    """Split text into (word, highlighted). *Asterisks* mark a highlighted run."""
    out, hl, joined = [], False, False
    for part in re.split(r"(\*)", text):
        if part == "*":
            hl = not hl
            continue
        if not part: continue
        for k, w in enumerate(part.split()):
            if k == 0 and joined and not part[0].isspace() and out:  # "*pick*." stays one word
                out[-1] = (out[-1][0] + w, out[-1][1] or hl)
            else:
                out.append((w, hl))
        joined = not part[-1].isspace()
    return out


@lru_cache(8192)
def layout(text, fname, size, maxw):
    """Balanced wrap -> list of lines, each a list of (word, hl, x_offset), plus widths."""
    f = font(fname, size)
    sp = f.measureText(" ")
    ws = [(w, h, word(w, fname, size)[1]) for w, h in words_of(text)]

    def wrap(limit):
        lines, cur, cw = [], [], 0
        for w, h, m in ws:
            if cur and cw + sp + m > limit:
                lines.append((cur, cw)); cur, cw = [], 0
            x = cw + (sp if cur else 0)
            cur.append((w, h, x)); cw = x + m
        if cur: lines.append((cur, cw))
        return lines
    best = wrap(maxw)
    n = len(best)
    if n > 1:  # tighten to avoid a lonely last word
        lo = maxw
        for k in range(1, 25):
            lim = maxw * (1 - k * 0.025)
            if max((m for *_, m in ws), default=0) > lim: break
            t = wrap(lim)
            if len(t) != n: break
            best = t
    return best


SILVER = ("#ffffff", "#f1f1f1", "#b4b4b4")
OVERFLOW = []  # QA reads this: any text that could not fit its box


def fit(text, fname, maxw, maxh, size, min_size=26, lead=1.22):
    s = size
    while True:
        lines = layout(text, fname, s, maxw)
        if len(lines) * s * lead <= maxh and max((w for _, w in lines), default=0) <= maxw:
            return s, lines
        if s <= min_size:
            OVERFLOW.append(text)
            return s, lines
        s -= 2


def snug(text, fname, maxw, size, floor=.8):
    """Largest size that keeps a title on one line, or the full size if it would have to shrink below floor."""
    for s in range(int(size), int(size * floor) - 1, -2):
        if len(layout(text, fname, s, maxw)) == 1: return s
    return size


def draw_text(c, text, x, y, w, h, fname, size, color, hl=None, align="left", valign="middle",
              reveal=None, alpha=1.0, lead=1.22):
    """Fit text in a box. reveal in 0..1 reveals word by word. Returns drawn block height."""
    s, lines = fit(text, fname, w, h, size, lead=lead)
    H = len(lines) * s * lead
    yy = y + ((h - H) / 2 if valign == "middle" else (h - H if valign == "bottom" else 0))
    total = sum(len(l) for l, _ in lines)
    i = 0
    def ink(col, y0):
        if col != "silver": return None
        return skia.GradientShader.MakeLinear([(0, y0 + s * .15), (0, y0 + s * 1.05)], [rgb(v) for v in SILVER])
    for line, lw in lines:
        x0 = x + ((w - lw) / 2 if align == "center" else (w - lw if align == "right" else 0))
        for wd, is_hl, ox in line:
            p = 1.0 if reveal is None else clamp((reveal * (total + 4) - i) / 4); a = alpha * p
            col = hl if (is_hl and hl) else color
            if a > 0.01:
                pt = skia.Paint(AntiAlias=True, Shader=ink(col, yy), Alphaf=a) if col == "silver" else paint(col, a)
                c.drawTextBlob(word(wd, fname, s)[0], x0 + ox, yy + s * (lead - 1.22) / 2 + s * .92 + (1 - out_cubic(p)) * s * .18, pt)
            i += 1
        yy += s * lead
    return H


# ---------- sprites ----------
EDGE = 30  # transparent margin added around every sprite so its rim light has room
# How far a sprite may outgrow its frame, and which side has to stay visible (props must never be cropped).
CROP = {"book_nerd_stack": (1.22, 1), "boss_angry_pointing": (1.22, 1), "broke_empty_wallet": (1.24, 1), "camera_memory": (1.22, 1), "chef_healthy_meal": (1.3, 1),
        "clown_self_sabotage": (1.28, 0), "coffee_corporate_zombie": (1.28, 1), "gambler_stressed_chart": (1.18, 0), "knight_helmet_chaos": (1.35, 0),
        "laptop_midnight_grind": (1.18, 1), "mind_blown_realization": (1.1, 0), "phone_2am_stare": (1.24, 1), "romantic_rose_nervous": (1.24, 1),
        "stubborn_arms_crossed": (1.2, 0), "thinking_chin": (1.35, 1), "time_clock_panic": (1.2, 1), "gamer_headset_tired": (1.36, 0), "cast:rosie": (1.36, 0),
        "cast:clive": (1.22, 1), "cast:dog": (1.32, 0), "cast:tin": (1.24, 0)}
# The one prop per sprite that may carry the accent (x0, y0, x1, y1 as fractions). Thumbnails only.
POP = {"clown_self_sabotage": (.50, .36, .78, .58), "stonks_smug_suit": (.5, .72, .68, 1), "winner_crown_smirk": (.25, 0, .7, .27), "romantic_rose_nervous": (.8, .47, .96, .65),
       "cast:clive": (.44, .72, .68, 1), "cast:clive:pleased": (.44, .72, .68, 1)}


def _sprite_array(name, th, pop=False, flip=False):
    """Line art -> one lit material. Flipping happens first, so the light always comes from the top left."""
    drawn = name.startswith("cast:"); im = (cast.draw(name) if drawn else np.array(Image.open(SPRITES / f"{name}.png").convert("RGBA"))).astype(np.float32)
    clear = im[..., 3] < 128
    lab, _ = label(clear)
    area = np.bincount(lab.ravel())
    ids = [i for i in np.argsort(-area) if i and area[i] > 250 and not (lab[0] == i).any()]
    codes = REGIONS.get(name, "s" * 20)
    col = {"s": hexrgb(th["shirt"]), "k": [255] * 3, "b": hexrgb(th["prop"]), "w": [255] * 3}
    fill = np.zeros(im.shape, np.float32)
    outside = np.zeros(clear.shape, bool)
    for i in np.unique(lab[0]):
        if i: outside |= lab == i
    if drawn: outside, ids = clear, []   # the cast is drawn with its colours, there is nothing to guess
    for k, i in enumerate(ids):
        code = codes[k] if k < len(codes) else "w"
        if code == "x": outside |= lab == i; continue
        m = binary_dilation(lab == i, iterations=2)
        fill[m] = col[code] + [255]
    rest = ~outside & (fill[..., 3] == 0)
    fill[rest] = [255, 255, 255, 255]
    fill[binary_dilation(outside, iterations=1) & (im[..., 3] < 200)] = 0
    a = im[..., 3:] / 255
    out = np.concatenate([im[..., :3] * a + fill[..., :3] * (1 - a), np.maximum(im[..., 3:], fill[..., 3:])], -1)
    H, W = clear.shape; v = (out[..., :3] @ np.array([.3, .59, .11], np.float32)) / 255; al = out[..., 3] / 255
    if name == "angry_crying_rage": v = np.where(v > .9, v, v + .42 * np.clip((out[..., 0] - out[..., 2]) / 220, 0, 1))   # a red face is mid grey, not a shadow
    # black cloth (hoodies, suits) is lifted off the outline so its folds still read on black
    cloth = gaussian_filter(binary_opening((v < .26) & (al > .8), iterations=11).astype(np.float32), 1.5); cloth[: int(H * .5)] *= name in ("doomer_hoodie", "laptop_midnight_grind")
    if drawn: cloth[:] = 0
    v = v * (1 - cloth) + (hexrgb(th["shirt"])[0] / 255 * .62 + v * .35) * cloth
    v = np.pad(v, ((EDGE, 0), (EDGE, EDGE))); al = np.pad(al, ((EDGE, 0), (EDGE, EDGE)))
    solid = al > .5; lab, n = label(solid)
    if n > 1:  # loose ink (motion lines, the moth) has no body behind it: draw it as light instead
        size = np.bincount(lab.ravel()); size[0] = 0; loose = solid & (lab != size.argmax()); loose = binary_dilation(loose, iterations=2) & (lab != size.argmax()); v = np.where(loose, .92 - .75 * v, v)
        solid &= ~loose
    if flip: v, al, solid = v[:, ::-1], al[:, ::-1], solid[:, ::-1]
    # light: a soft key from the top left models the body, the bottom sinks into the dark
    S = np.pad(solid, ((0, 120), (0, 0)), mode="edge"); S = np.pad(S, ((0, 0), (90, 90)), mode="edge").astype(np.float32); soft = gaussian_filter(S, 38)
    gy, gx = np.gradient(soft); crop = lambda q: q[:solid.shape[0], 90:-90]; lit = crop(gx * .62 + gy * .78); lit = lit / (np.abs(lit).max() + 1e-6)
    yy = np.linspace(0, 1, solid.shape[0])[:, None]; v = v * (.955 + .16 * np.minimum(lit, 0)) * (1 - .42 * np.clip((yy - .66) / .34, 0, 1) ** 1.4)
    # rim: a thin edge of light outside the outline, strongest where it faces the key, a weaker kicker behind
    fine = gaussian_filter(S, 5); gy, gx = np.gradient(fine); m = np.hypot(gx, gy) + 1e-6; key = crop(np.clip((gx * .55 + gy * .84) / m, 0, 1)); kick = crop(np.clip((-gx * .97 + gy * .24) / m, 0, 1))
    w = .16 + .84 * key ** 1.2 + .42 * kick ** 2; d = distance_transform_edt(~solid); line = np.clip(4.6 - d, 0, 1) * (d > 0); glow = np.exp(-d / 9) * .20 * (d > 0)
    ra = np.clip(np.maximum(line * w * .92, glow * w), 0, 1) * (1 - .8 * np.clip((yy - .55) / .45, 0, 1)); ra[:, :EDGE] *= np.linspace(0, 1, EDGE); ra[:, -EDGE:] *= np.linspace(1, 0, EDGE)
    A = al + ra * (1 - al); rgbv = np.repeat(((v * al + .97 * ra * (1 - al)) / np.maximum(A, 1e-4))[..., None], 3, -1)
    if pop and name in POP:
        x0, y0, x1, y1 = POP[name]; sat = (im[..., :3].max(-1) - im[..., :3].min(-1)) * a[..., 0]; box = np.zeros((H, W), np.float32); box[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 1
        k = np.pad(np.clip((sat - 40) / 60, 0, 1) * box, ((EDGE, 0), (EDGE, EDGE)))[..., None]; g = np.pad(im[..., :3].max(-1) / 255, ((EDGE, 0), (EDGE, EDGE)))[..., None]
        if flip: k, g = k[:, ::-1], g[:, ::-1]
        rgbv = rgbv * (1 - k) + np.array(hexrgb(th["accent"]), np.float32) / 255 * np.clip(g * 1.08, 0, 1) * k
    return (np.concatenate([rgbv, A[..., None]], -1) * 255).clip(0, 255).astype(np.uint8)


@lru_cache(None)
def sprite(name, theme, flip=False, pop=False):
    CACHE.mkdir(exist_ok=True); name = name.split("+")[0]; name = cast.ALIAS.get(name, name)
    th = THEMES[theme]; pop = pop and name in POP
    p = CACHE / f"{name.replace(':', '-') + cast.VERSION if name.startswith('cast:') else name}_{REGIONS.get(name, 's')}_{th['shirt'][1:]}{'_' + th['accent'][1:] if pop else ''}{'_f' if flip else ''}_lit9.png"
    if not p.exists():
        tmp = p.with_suffix(f".{np.random.randint(1 << 30)}.png"); im = _sprite_array(name, th, pop, flip)
        Image.fromarray(im).save(tmp)
        tmp.rename(p)
    return skia.Image.fromarray(np.array(Image.open(p).convert("RGBA")), skia.kRGBA_8888_ColorType)


SAMPLING = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


CROWN = {"cast:onions": (556, 52), "cast:dan": (478, 22), "doomer_hoodie": (478, 22), "cast:stranger": (490, 24), "cast:rosie": (510, 276)}   # where a hat sits


def wear(c, what, crown):
    """Something put on over a finished sprite, in sprite pixels, facing right."""
    ink = rgb("#0a0a0a"); pen = stroke("#0a0a0a", 7)
    if what == "shades":
        c.drawPath(cast.curve([(446, 266), (380, 256), (330, 246), (316, 254), (318, 272)]), stroke("#0a0a0a", 9)); c.drawPath(cast.curve([(560, 262), (592, 250), (626, 262)]), stroke("#0a0a0a", 8))
        for x in (505, 678): c.drawCircle(x, 277, 62, paint(ink)); c.drawArc(skia.Rect.MakeLTRB(x - 48, 229, x + 48, 325), 195, 60, False, stroke("#ffffff", 5, .38))
        return
    c.save(); c.translate(*crown); c.rotate(-9); c.scale(.84, .84); cone = skia.Path(); cone.moveTo(-104, 14); cone.quadTo(0, 52, 104, 14); cone.lineTo(6, -206); cone.lineTo(-6, -206); cone.close()
    c.drawPath(cone, stroke("#ffffff", 13, .34)); c.drawPath(cone, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(-90, 0), (90, 20)], [rgb("#f4f4f4"), rgb("#8c8c8c")])))
    c.save(); c.clipPath(cone, skia.ClipOp.kIntersect, True)
    for y in (-10, -84, -158): c.drawPath(cast.curve([(-130, y + 26), (0, y + 34), (130, y - 26)]), stroke("#3a3a3a", 24))
    c.restore(); c.drawPath(cone, pen); c.drawCircle(0, -214, 27, paint("#dcdcdc")); c.drawCircle(0, -214, 27, pen); c.restore()


def figure(c, name, theme, x, y, w, h, t, enter=0.0, flip=False, fill=.9, pop=False):
    """Character standing in the box: as large as its props allow, small entrance, then slow breathing."""
    name, *worn = name.split("+"); im = sprite(name, theme, flip, pop); p = prog(t, enter, .4)
    if p <= 0: return
    limit, side = CROP.get(":".join(name.split(":")[:2]), (1.5, 0)); side = -side if flip else side; iw, ih = im.width() - 2 * EDGE, im.height() - EDGE
    k = min(h * fill / (ih + (140 if "hat" in worn else 0)), w * limit / iw); y += max(0, ih * k - h * .965)   # fill > 1 zooms in on the face
    sw, sh = iw * k, ih * k; cx = x + w / 2 - side * max(0, sw - w) / 2; q = out_cubic(p); tt = t - enter
    c.save(); c.translate(cx, y + h + (1 - q) * sh * .06 + 5); c.rotate(math.sin(tt * 1.1) * .4)
    c.scale(.98 + .02 * q, (.98 + .02 * q) * (1 + math.sin(tt * 2.1) * .005))
    c.drawImageRect(im, skia.Rect.MakeXYWH(-sw / 2 - EDGE * k, -sh - EDGE * k, sw + 2 * EDGE * k, sh + EDGE * k + 10), SAMPLING, skia.Paint(AntiAlias=True, Alphaf=clamp(p * 3)))
    for q in worn: c.save(); c.translate(sw / 2 if flip else -sw / 2, -sh); c.scale(-k if flip else k, k); wear(c, q, CROWN.get(":".join(name.split(":")[:2]), (486, 26))); c.restore()
    c.restore()


# ---------- one material: raised, inset, silver, art ----------
PAD = 64
blur = lambda s: skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(.5, s))
W_ = lambda a: rgb("#ffffff", int(255 * a))   # white light at some strength


@lru_cache(1)
def _grain():
    """Fine neutral grain: keeps the dark gradients from banding once YouTube has compressed them."""
    n = np.random.default_rng(3).normal(0, 1, (512, 512)); g = np.zeros((512, 512, 4), np.uint8); a = np.clip(np.abs(n) * 3.2, 0, 9).astype(np.uint8)
    g[..., :3] = np.where(n > 0, a, 0)[..., None]; g[..., 3] = a; return skia.Image.fromarray(g, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)


def grain(c):
    c.drawPaint(skia.Paint(Shader=_grain().makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat)))


@lru_cache(256)
def _surface(kind, w, h, r, theme, depth):
    th = THEMES[theme]; S = skia.Surface(w + 2 * PAD, h + 2 * PAD); c = S.getCanvas(); c.clear(0); d = depth
    R = skia.Rect.MakeXYWH(PAD, PAD, w, h); rr = skia.RRect.MakeRectXY(R, r, r); m = min(w, h)
    def grad(cols, pos=None, p0=(0, 0), p1=(.62, 1)): return skia.GradientShader.MakeLinear([(PAD + w * p0[0], PAD + h * p0[1]), (PAD + w * p1[0], PAD + h * p1[1])], [rgb(x) if isinstance(x, str) else x for x in cols], pos)
    def fill(sh): c.drawRRect(rr, skia.Paint(AntiAlias=True, Dither=True, Shader=sh))
    def rim(sh, sw=2.0, inset=None): i = sw / 2 if inset is None else inset; c.drawRRect(skia.RRect.MakeRectXY(R.makeInset(i, i), max(1, r - i), max(1, r - i)), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=sw, Shader=sh))
    def inner(dx, dy, col, a, s):  # light or shade falling in from the edge
        o = skia.Path(); o.setFillType(skia.PathFillType.kEvenOdd); o.addRect(R.makeOutset(200, 200)); o.addRRect(rr); c.save(); c.translate(dx, dy); c.drawPath(o, paint(col, a, MaskFilter=blur(s))); c.restore()
    ang = lambda *cols: grad(cols, [0, .30, .68, 1], (0, 0), (1, 1)) if w < 3 * h else grad(cols, [0, .30, .68, 1], (.0, -.6), (1, 1.6))
    if kind in ("raised", "art"):
        c.drawRoundRect(R.makeOffset(9 * d, 13 * d), r, r, paint("#000000", .85, MaskFilter=blur(15 * d))); c.drawRoundRect(R.makeOffset(-5 * d, -7 * d), r, r, paint("#ffffff", .050, MaskFilter=blur(17 * d)))
    if kind == "raised":
        fill(grad(th["panel"], [0, .42, 1])); c.save(); c.clipRRect(rr, skia.ClipOp.kIntersect, True)
        inner(3 * d, 5 * d, "#ffffff", .13, 12 * d + 2); inner(-6 * d, -9 * d, "#000000", .55, 16 * d)
        c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((PAD + w * .12, PAD), max(w, h) * .62, [W_(.045), W_(0)]))); grain(c); c.restore()
        rim(ang(W_(.46), W_(.12), W_(.05), W_(.17)))
    elif kind == "silver":
        c.drawRoundRect(R.makeOffset(0, 5 * d), r, r, paint("#000000", .7, MaskFilter=blur(10 * d))); c.drawRoundRect(R, r, r, paint("#ffffff", .13, MaskFilter=blur(22 * d)))
        fill(grad(th["silver"], [0, .45, 1], (.1, 0), (.75, 1))); c.save(); c.clipRRect(rr, skia.ClipOp.kIntersect, True); inner(-2 * d, -4 * d, "#000000", .30, 6 * d + 1); inner(2 * d, 3 * d, "#ffffff", .9, 3 * d + 1); c.restore()
    elif kind == "plate":  # an engraved nameplate: satin, almost flat, no glow
        c.drawRoundRect(R.makeOffset(0, 5 * d), r, r, paint("#000000", .7, MaskFilter=blur(10 * d))); fill(grad(["#f0f0f0", "#dadada", "#bcbcbc"], [0, .5, 1], (0, 0), (1, .6))); c.save(); c.clipRRect(rr, skia.ClipOp.kIntersect, True); inner(-2 * d, -4 * d, "#000000", .22, 6 * d + 1); inner(2 * d, 3 * d, "#ffffff", .9, 3 * d + 1); c.restore()
    elif kind == "art":  # a black record under a soft spot: what every character stands in front of
        fill(grad(["#0c0c0c", "#060606"])); c.save(); c.clipRRect(rr, skia.ClipOp.kIntersect, True); cx, cy = PAD + w * .5, PAD + h * (.46 if h > w * 1.05 else .50); D_ = max(m * .47, min(w * .62, h * .47))
        c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((cx - w * .1, cy - h * .10), max(w, h) * .66, [rgb(th["halo"]), rgb(mix(th["halo"], "#000000", .55)), rgb("#070707")], [0, .5, 1])))
        if m > 260:
            sheen = lambda a, b: skia.GradientShader.MakeSweep(cx, cy, [W_(b), W_(a), W_(b), W_(b * .4), W_(b), W_(a * .75), W_(b), W_(b * .4), W_(b)], [0, .08, .17, .36, .52, .62, .70, .87, 1])
            c.drawCircle(cx, cy, D_, skia.Paint(AntiAlias=True, Dither=True, Color=rgb("#0b0b0b", 215))); c.drawCircle(cx, cy, D_, skia.Paint(AntiAlias=True, Dither=True, Shader=sheen(.13, .008)))
            for k in range(9): c.drawCircle(cx, cy, D_ * (.965 - k * .052), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2, Shader=sheen(.17, .03)))
            c.drawCircle(cx, cy, D_, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2.4, Shader=sheen(.55, .10)))
        inner(0, 0, "#000000", .55, 26); grain(c); c.restore(); rim(ang(W_(.50), W_(.13), W_(.06), W_(.22)))
    else:  # inset well: cut to black, its far lip catches the light
        c.drawRoundRect(R.makeOffset(1.5 * d, 2.5 * d), r, r, paint("#ffffff", .10, MaskFilter=blur(2 + 2 * d))); fill(grad(["#000000", "#070707"]))
        c.save(); c.clipRRect(rr, skia.ClipOp.kIntersect, True); inner(-3 * d, -5 * d, "#ffffff", .07, 8 * d + 1); grain(c); c.restore(); rim(ang(W_(.015), W_(.03), W_(.10), W_(.30)), 1.8)
    return S.makeImageSnapshot()


def surface(c, kind, x, y, w, h, r, theme, a=1.0, depth=1.0):
    a = clamp(a)
    if a > 0: c.drawImage(_surface(kind, round(w), round(h), r, theme, depth), x - PAD, y - PAD, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=a))


def silver_paint(theme, y0, y1): return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [rgb(v) for v in THEMES[theme]["silver"]]))


def portrait(c, name, theme, x, y, w, h, t, enter=0.0, flip=False, r=48, fill=.9, pop=False):
    """The character as album art, in front of a black record."""
    surface(c, "art", x, y, w, h, r, theme); c.save(); c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 2, y + 2, w - 4, h - 4), r - 2, r - 2), skia.ClipOp.kIntersect, True)
    figure(c, name, theme, x, y, w, h, t, enter, flip, fill, pop); c.restore()


def lamp(c, path, col, w, a=1.0):
    """An accent stroke with a little bloom, like a lit filament."""
    for k, q in ((3.4, .07), (2.1, .13), (1, 1)): p = stroke(col, w * k, a * q); c.drawPath(path, p)


def track(c, x, y, w, v, theme, h=10):
    """Scrubber: black groove, lit progress, silver knob."""
    th = THEMES[theme]; surface(c, "inset", x, y - h / 2 - 2, w, h + 4, h // 2 + 2, theme, depth=.4); kx = x + h / 2 + (w - h) * clamp(v); pa = skia.Path(); pa.moveTo(x + h / 2 + 2, y); pa.lineTo(max(x + h / 2 + 3, kx), y)
    lamp(c, pa, th["accent"], h - 2); surface(c, "silver", kx - 15, y - 15, 30, 30, 15, theme, depth=.35)


def ring(c, cx, cy, r, v, theme, width=16, accent=False):
    th = THEMES[theme]; surface(c, "raised", cx - r, cy - r, 2 * r, 2 * r, int(r), theme, depth=.8); g = r - width * .55; surface(c, "inset", cx - g, cy - g, 2 * g, 2 * g, int(g), theme, depth=.6)
    i = g - width * 1.5; surface(c, "raised", cx - i, cy - i, 2 * i, 2 * i, int(i), theme, depth=.5); q = (g + i) / 2; O = skia.Rect.MakeLTRB(cx - q, cy - q, cx + q, cy + q)
    if v > 0:
        pa = skia.Path(); pa.addArc(O, -90, 359.9 * clamp(v))
        if accent: lamp(c, pa, th["accent"], width); return
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=width, StrokeCap=skia.Paint.kRound_Cap); p.setShader(skia.GradientShader.MakeLinear([(cx - q, cy - q), (cx + q, cy + q)], [rgb(z) for z in th["silver"]])); c.drawPath(pa, stroke("#ffffff", width * 2, .05)); c.drawPath(pa, p)


WAVE = None  # [frame, bars] in 0..1, filled from the real mix by build.py


def wave(c, x, y, w, h, T, theme, n=44, a=1.0):
    i = int(T * 30); v = WAVE[min(i, len(WAVE) - 1)] if WAVE is not None else .15 + .6 * np.abs(np.sin(np.arange(64) * .7 + T * 3) * np.cos(np.arange(64) * .23))
    v = np.interp(np.linspace(0, len(v) - 1, n), np.arange(len(v)), v); st = w / n; p = silver_paint(theme, y, y + h); p.setAlphaf(clamp(a)); bw = st * .46; pa = skia.Path()
    for k, q in enumerate(v): bh = max(bw, h * float(q)); pa.addRoundRect(skia.Rect.MakeXYWH(x + k * st + (st - bw) / 2, y + (h - bh) / 2, bw, bh), bw / 2, bw / 2)
    c.drawPath(pa, p)


@lru_cache(16)
def background(theme, W, H):
    """Black, not grey: the top-left light barely reaches it. Nearly flat on purpose, so there is nothing to band."""
    th = THEMES[theme]; s = skia.Surface(W, H); c = s.getCanvas()
    c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((W * .2, 0), max(W, H) * .9, [rgb(mix(th["deep"], "#ffffff", .022)), rgb(th["deep"]), rgb("#020202")], [0, .55, 1]))); grain(c); return s.makeImageSnapshot()
