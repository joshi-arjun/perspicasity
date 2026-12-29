"""How a narrated Short is staged. Each spoken line picks a "look"; the next line may pick another.

frame   portrait, text box, player bar (the default; "object" may replace the portrait)
face    one person, full height, the line over the lower third ("text": "top" puts it above). zoom, flip
lie     the same person flat on the sofa. text
phone   a chat, full frame: name, msgs [{who, t | wojak, at, face}], draft {t, until, wojak}. Messages stay for the next phone line with that name
feed    a phone being scrolled: items [{draw, t, at}]          ring     an incoming call: name, wojak
profile somebody's page: name, wojak, bio [{t, at}]             two      left and right {wojak | object}, "speaker": who the balloon belongs to
split   both ends of a call, top and bottom: left, right, speaker
list    title, rows, cols [{wojak, at, mark}], keep: the one row that survives (from "keep_at")
object  a drawn thing from OBJECTS, full frame. text            type     words only

"cap" is what is written on screen when a bubble already carries the rest of the line; it is always cut from the spoken words.
"at" runs from 0 to 1 across the line. Words stay above y 1510 and, low in the frame, left of x 940: YouTube covers the rest.
"""
import math
from functools import lru_cache
import skia
from . import cast, draw as D, scenes as S
from .draw import THEMES, clamp, draw_text, mix, out_cubic, paint, prog, rgb, silver_paint, stroke, surface, wave

LOW, TOP = (84, 1130, 850, 380), (84, 150, 900, 400)
rect = skia.Rect.MakeXYWH


# ---------- shared pieces ----------
def stage(lines):
    """Copy each line's visual fields into a scene and let chats remember what was said earlier."""
    out, past = [], {}
    for l in lines:
        v = {k: q for k, q in l.items() if k not in ("s", "w", "pause", "hold", "mood")}
        if v.get("look") == "phone":
            old = past.get(v.get("name"), []); new = v.get("msgs", []); v["msgs"] = [{**m, "at": 0, "old": True} for m in old] + new; past[v.get("name")] = old + new
        out.append(v)
    return out


def line(c, s, t, theme, box=LOW, size=96, valign="middle", align="left", color="silver", hl=None, face=None):
    txt = s.get("cap", s["t"])
    if txt: draw_text(c, txt, *box, face or THEMES[theme]["head"], size, color, hl or THEMES[theme]["accent"], align, valign, 1 if s.get("_first") else prog(t, 0, max(.4, s["_dur"] * .72)), lead=1.12)


def caption(c, s, t, theme, size=96):
    """The line, low or at the top, on a fade so it never fights the picture."""
    if s.get("text") == "top": line(c, s, t, theme, TOP, size)
    else: sink(c, 930, 1140); line(c, s, t, theme, LOW, size)


def sink(c, y0, y1): c.drawRect(skia.Rect.MakeLTRB(0, y0, 1080, 1920), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [skia.ColorSetARGB(0, 5, 5, 5), skia.ColorSetARGB(250, 5, 5, 5)])))


@lru_cache(8)
def _room(cx, cy, r, v, W=1080, H=1920):
    s = skia.Surface(W, H); c = s.getCanvas(); g = lambda k: skia.ColorSetRGB(*[round(5 + v * k)] * 3)
    c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((cx, cy), r, [g(1), g(.42), g(0)], [0, .5, 1]))); D.grain(c); return s.makeImageSnapshot()


def room(c, cx=430, cy=560, r=1000, v=52): c.drawImage(_room(cx, cy, r, v), 0, 0)


def light(c, x, y, r, a):
    if a > 0: c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeRadial((x, y), r, [skia.ColorSetARGB(int(255 * clamp(a)), 255, 255, 255), skia.ColorSetARGB(int(70 * clamp(a)), 255, 255, 255), skia.ColorSetARGB(0, 255, 255, 255)], [0, .28, 1])))


def poly(*pts):
    p = skia.Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]; p.close(); return p


def metal(c, p, y0, y1, k=0.0, a=1.0):
    """Fill a path with silver, darkened by k, and give it the same ink edge the characters have."""
    c.drawPath(p, skia.Paint(AntiAlias=True, Alphaf=a, Shader=skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [rgb(mix(v, "#101010", k)) for v in ("#ffffff", "#c4c4c4", "#7c7c7c")]))); c.drawPath(p, stroke("#0a0a0a", 6, a))


def inside(c, x, y, w, h, r):
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(rect(x, y, w, h), r, r), skia.ClipOp.kIntersect, True)


def avatar(c, name, theme, cx, cy, r, t=9):
    surface(c, "raised", cx - r, cy - r, 2 * r, 2 * r, int(r), theme, 1, .5); inside(c, cx - r + 4, cy - r + 4, 2 * r - 8, 2 * r - 8, r - 4); c.drawCircle(cx, cy, r, paint("#565656")); D.figure(c, name, theme, cx - r, cy - r * .86, 2 * r, r * (1.9 if r > 90 else 2.3), t, -1, fill=1.0); c.restore()


def label(c, text, x, y, w, h, theme, size=44, a=1.0, r=16):
    if a > 0: surface(c, "plate", x, y, w, h, r, theme, a, .6); draw_text(c, text, x + 16, y, w - 32, h, THEMES[theme]["head"], size, THEMES[theme]["deep"], align="center", alpha=a)


def who(c, d, theme, box, t, on, flip=False, fill=1.0):
    """One side of a conversation; whoever is not talking steps back into the dark."""
    if on < 1: c.saveLayerAlpha(rect(box[0] - 200, box[1] - 60, box[2] + 400, box[3] + 70), int(255 * (.34 + .66 * on)))
    if d.get("object"): OBJECTS[d["object"]](c, d, t, None, theme, box)
    else: D.figure(c, d["wojak"], theme, *box, t, -1, flip=flip, fill=fill)
    if on < 1: c.restore()


# ---------- looks ----------
def frame(c, s, t, at, theme, T):
    if s.get("object"):
        surface(c, "art", 60, 130, 960, 740, 64, theme); inside(c, 62, 132, 956, 736, 62); OBJECTS[s["object"]](c, s, t, at, theme, (60, 130, 960, 740)); c.restore()
    else: D.portrait(c, s["wojak"], theme, 60, 130, 960, 740, t, -1, r=64)
    if s.get("who"): S.tag(c, s["who"], 100, 170, theme)
    surface(c, "raised", 60, 900, 960, 510, 64, theme); line(c, s, t, theme, (124, 950, 830, 410), 104); S.player(c, 60, 1440, 960, 160, T, s["_total"], theme, True)


def face(c, s, t, at, theme, T):
    top = s.get("text") == "top"; room(c, 430, 1080 if top else 560); k = 1 + .035 * out_cubic(t / max(s["_dur"], 1)); box = (0, 620, 1080, 1300) if top else (0, 190, 1080, 1000)
    c.save(); c.translate(540, box[1] + 420); c.scale(k, k); c.translate(-540, -box[1] - 420); D.figure(c, s["wojak"], theme, *box, t, -1, flip=bool(s.get("flip")), fill=(1.0 if top else 1.14) * s.get("zoom", 1)); c.restore(); caption(c, s, t, theme)


def lie(c, s, t, at, theme, T):
    top = s.get("text") == "top"; y = 1440 if top else 1010; room(c, 430, y - 420)
    surface(c, "raised", -120, y - 330, 210, 560, 90, theme); p = skia.Path(); p.moveTo(-60, y - 190); p.cubicTo(80, y - 246, 380, y - 236, 520, y - 196); p.cubicTo(552, y - 190, 556, y - 160, 536, y - 140); p.cubicTo(556, y - 100, 560, y - 40, 540, y); p.lineTo(-60, y); p.close(); metal(c, p, y - 240, y + 60, .60)   # the arm, a pillow
    c.save(); c.translate(70, y - (60 if not top else 20)); c.rotate(-90); D.figure(c, s["wojak"], theme, 0, 0, 800, 1050, t, -1, fill=.98); c.restore()
    surface(c, "raised", -80, y - 50, 1300, 270, 60, theme)   # the seat
    if top: sink(c, 1500, 1800)
    caption(c, s, t, theme)


def handset(c, theme, wide=True):
    surface(c, "raised", 30, 96, 1020, 1900, 120, theme); surface(c, "inset", 52, 118, 976, 1860, 100, theme, depth=.8)


def phone(c, s, t, at, theme, T):
    th = THEMES[theme]; handset(c, theme); cap = s.get("cap", s["t"]); bot = 1110 if cap else 1490; y0 = 330; draft = s.get("draft")
    if s.get("wojak_top"): avatar(c, s["wojak_top"], theme, 160, 222, 62); draw_text(c, s.get("name", ""), 250, 162, 620, 120, th["body"], 58, th["ink"])
    else: draw_text(c, s.get("name", ""), 120, 162, 840, 120, th["body"], 58, th["ink"], align="center")
    c.drawLine(110, 304, 970, 304, paint("#ffffff", .14, StrokeWidth=2))
    if draft: bot -= 400 if draft.get("wojak") else 150
    hs = []
    for m in s["msgs"]:
        if m.get("wojak"): hs.append((0, 470, 350))
        elif m["who"] == "sys": hs.append((46, 0, 44))
        else: sz, lay = D.fit(m["t"], th["body"], 610, 600, 60, lead=1.2); hs.append((sz, max(q for _, q in lay), len(lay) * sz * 1.2 + 54))
    P = [1 if m.get("at", 0) <= 0 else prog(t, at(m.get("at", 0)), .3) for m in s["msgs"]]; tot = sum((h[2] + 24) * out_cubic(p) for h, p in zip(hs, P)); y = y0 + 14 - max(0, tot - (bot - y0 - 20))
    c.save(); c.clipRect(skia.Rect.MakeLTRB(40, y0 - 22, 1040, bot + 30))
    for m, (sz, mw, mh), p in zip(s["msgs"], hs, P):
        if p <= 0: continue
        me = m["who"] == "me"; q = p * clamp((y - y0 + 34) / 34); yy = y + (1 - out_cubic(p)) * 30; y += (mh + 24) * out_cubic(p)
        if q <= 0: continue
        if m["who"] == "sys": draw_text(c, m["t"], 120, yy, 840, mh, th["body"], 46, th["mute"], align="center", alpha=q); continue
        if m.get("wojak"): photo(c, m["wojak"], theme, 970 - mw if me else 110, yy, mw, mh, q); continue
        ox = 86 if m.get("face") else 0; bw = mw + 76; bx = 970 - bw if me else 104 + ox
        if ox and q > .5: avatar(c, m["face"], theme, 130, yy + mh - 46, 46)
        surface(c, "silver" if me else "raised", bx, yy, bw, mh, 44, theme, q * 2, .5); draw_text(c, m["t"], bx + 38, yy + 26, mw + 6, mh - 50, th["body"], sz, th["deep"] if me else th["ink"], th["deep"] if me else th["ink"], alpha=clamp(q * 2), lead=1.2)
    c.restore()
    if draft:   # written, not sent: it sits in the box, with a cursor
        y = bot + 34; left = 1 - prog(t, at(draft["until"]), .2) if "until" in draft else 1; r = prog(t, at(draft.get("at", 0)), max(.3, s["_dur"] * draft.get("dur", 0))) if draft.get("dur") else 1
        if draft.get("wojak"): surface(c, "inset", 92, y, 746, 354, 52, theme); photo(c, draft["wojak"], theme, 116, y + 22, 330, 236, prog(t, at(draft["shot"]), .3) if "shot" in draft else 1); y += 250
        else: surface(c, "inset", 92, y, 746, 104, 52, theme)
        surface(c, "silver", 862, y, 104, 104, 52, theme, 1, .5); c.drawPath(poly((898, y + 30), (936, y + 52), (898, y + 74)), paint(th["deep"]))
        n = int(len(draft["t"]) * r); txt = draft["t"][:n] if left > 0 else ""; sz = D.fit(draft["t"], th["body"], 650, 90, 50)[0]; draw_text(c, txt, 132, y, 700, 104, th["body"], sz, th["ink"], alpha=left) if txt.strip() else None
        if int(T * 1.6) % 2 == 0: x = 136 + (D.layout(txt, th["body"], sz, 900)[0][1] if txt.strip() else 0) + 6; c.drawLine(x, y + 28, x, y + 76, stroke(th["ink"], 4))
    if cap: sink(c, 1090 if draft else 1040, 1180); line(c, s, t, theme, LOW, 88)
    else: sink(c, 1500, 1640)


def photo(c, name, theme, x, y, w, h, a=1.0):
    surface(c, "art", x, y, w, h, 40, theme, a); inside(c, x + 6, y + 6, w - 12, h - 12, 34); c.drawRect(rect(x, y, w, h), paint("#3a3a3a", a)); D.figure(c, name, theme, x, y + 14, w, h - 14, 9, -1 if a > .3 else 99, fill=1.05); c.restore()


def feed(c, s, t, at, theme, T):
    th = THEMES[theme]; handset(c, theme); it = s["items"]; pos = sum(out_cubic(prog(t, at(i.get("at", 0)), .32)) for i in it[1:]); inside(c, 56, 122, 968, 1850, 96); c.clipRect(rect(0, 0, 1080, 1130))
    for k, i in enumerate(it):
        y = (k - pos) * 1010 + 122
        if -900 < y < 1200:
            c.save(); c.clipRect(rect(56, y, 968, 1000)); c.drawRect(rect(56, y, 968, 1000), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeLinear([(0, y), (0, y + 1000)], [rgb("#2c2c2c"), rgb("#101010")])))
            FEED[i["draw"]](c, 540, y + 560, t, theme); label(c, i["t"], 104, y + 66, D.word(i["t"], th["head"], 46)[1] + 70, 84, theme, 46); c.restore()
    c.restore(); caption(c, s, t, theme, 90)


def ring(c, s, t, at, theme, T):
    th = THEMES[theme]; handset(c, theme); shake = math.sin(t * 46) * 5 * (t % 1.3 < .55)
    for k in range(2): q = (t * .8 + k * .5) % 1; c.drawCircle(540, 500, 225 + 110 * q, stroke("#ffffff", 3, .30 * (1 - q)))
    c.save(); c.translate(shake, 0); avatar(c, s["wojak"], theme, 540, 500, 225, t); c.restore(); draw_text(c, s["name"], 120, 770, 840, 130, th["head"], 104, th["ink"], align="center")
    for x, kind in ((330, "raised"), (750, "silver")):
        surface(c, kind, x - 66, 936, 132, 132, 66, theme, 1, .6); c.save(); c.translate(x, 1002); c.rotate(135 if kind == "raised" else 0); ink = th["ink"] if kind == "raised" else th["deep"]; p = skia.Path(); p.addArc(rect(-26, -58, 84, 84), 98, 74); c.drawPath(p, stroke(ink, 13)); c.drawLine(-25, -20, -16, -30, stroke(ink, 22)); c.drawLine(20, 25, 30, 16, stroke(ink, 22)); c.restore()
    line(c, s, t, theme, LOW, 92)


def profile(c, s, t, at, theme, T):
    th = THEMES[theme]; handset(c, theme); inside(c, 56, 122, 968, 300, 96); c.drawRect(rect(56, 122, 968, 250), skia.Paint(Shader=skia.GradientShader.MakeLinear([(56, 122), (1020, 400)], [rgb("#3a3a3a"), rgb("#141414")]))); c.restore()
    avatar(c, s["wojak"], theme, 270, 400, 165, t); draw_text(c, s["name"], 110, 590, 800, 100, th["head"], 84, th["ink"]); y = 712
    for b in s["bio"]:
        p = prog(t, at(b.get("at", 0)), .35) if b.get("at") else 1
        surface(c, "inset", 104, y, 760, 104, 40, theme); draw_text(c, b["t"], 146, y, 690, 104, th["body"], 56, th["ink"], alpha=p)
        y += 126
    line(c, s, t, theme, LOW, 88)


def two(c, s, t, at, theme, T):
    """Face to face. The words are in a balloon over whoever is speaking, or on the bare wall if nobody is."""
    th = THEMES[theme]; sp = s.get("speaker"); room(c, 540, 1040, 900); y, h = 800, 680; txt = s.get("cap", s["t"]); sz, lay = D.fit(txt, th["head"], 790, 400, 92, lead=1.12); bh = len(lay) * sz * 1.12 + 110
    for k, side in enumerate(("left", "right")): d = s[side]; fade = out_cubic(prog(t, at(d["gone"]), 1.0)) if "gone" in d else 0; on = (1 if sp in (None, side) else 0) - 1.6 * fade; fade < 1 and who(c, d, theme, (490 if k else -60, y, 650, h), t, max(on, -.5), k == 1, .98)
    if s.get("between"): OBJECTS[s["between"]](c, s, t, at, theme, (320, y + h - 330, 440, 390))
    surface(c, "raised", -60, y + h - 6, 1200, 640, 30, theme); surface(c, "silver", -60, y + h - 14, 1200, 24, 12, theme, 1, .4)
    if sp:
        by = 730 - bh; w = max(m for _, m in lay) + 120; x = 70 if sp == "left" else 1010 - w; q = out_cubic(prog(t, -.1, .35)); c.save(); c.translate(0, 26 * (1 - q)); tx = 250 if sp == "left" else 830; mine = sp == "right"
        tail = poly((tx - 36, 727), (tx + 36, 727), (tx + (22 if mine else -22), 790)); surface(c, "silver" if mine else "raised", x, by, w, bh, 60, theme); c.drawPath(tail, paint("#a4a4a4" if mine else "#262626"))
        line(c, s, t, theme, (x + 60, by + 54, w - 114, bh - 104), sz, color=th["deep"] if mine else "silver", hl=th["deep"] if mine else None); c.restore()
    else: line(c, s, t, theme, (84, 170, 900, 540), 104)


def split(c, s, t, at, theme, T):
    sp = s.get("speaker"); th = THEMES[theme]
    for k, side in enumerate(("left", "right")):
        y = 1070 if k else 0; h = 850 if k else 740; on = 1 if sp in (None, side) else 0; c.save(); c.clipRect(rect(0, y, 1080, h)); c.drawImage(_room(540, 500 if not k else 1420, 760, 58), 0, 0)
        who(c, s[side], theme, (0, 1110 if k else 120, 1080, 810 if k else 620), t, on, k == 1, 1.0 if k else 1.12); c.restore()
    c.drawRect(rect(0, 740, 1080, 330), paint("#050505"))
    for y in (740, 1070): c.drawLine(0, y, 1080, y, stroke("#ffffff", 2, .28))
    line(c, s, t, theme, (84, 756, 880, 298), 92)


def list_(c, s, t, at, theme, W):
    th = THEMES[theme]; rows = s["rows"]; cols = s.get("cols", []); n = len(rows); y0 = 400 if s.get("title") else 180; rh = min(136, (1072 - y0) / n); keep = s.get("keep"); K = out_cubic(prog(t, at(s.get("keep_at", 0)), .6)) if keep is not None else 0
    if s.get("title"): draw_text(c, s["title"], 84, 150, 900 - 120 * len(cols) if cols else 900, 210, th["head"], 104, "silver", th["accent"], lead=1.08)
    X = [966 - 100 * (len(cols) - 1 - k) for k in range(len(cols))]
    for k, q in enumerate(cols):
        if q.get("wojak"):
            p = 1 if q.get("at", 0) <= 0 else prog(t, at(q["at"]) - .2, .3)
            if p > 0: avatar(c, q["wojak"], theme, X[k], 330 + 20 * (1 - out_cubic(p)), 47, t)
    sz = min(D.fit(r, th["body"], (X[0] - 90 if X else 960) - 130, rh, 54)[0] for r in rows)
    for i, r in enumerate(rows):
        y = y0 + i * rh; dim = 1 - .78 * K * (i != keep); surface(c, "inset", 60, y, 960, rh - 16, 40, theme, dim); draw_text(c, r, 108, y, 760, rh - 16, th["body"], sz, th["ink"], alpha=dim)
        for k, q in enumerate(cols):
            a = 1 if q.get("at", 0) < 0 else prog(t, at(q.get("at", 0) + q.get("dur", .4) * i / n), .25); cy = y + (rh - 16) / 2; R = min(38, rh * .33)
            surface(c, "raised", X[k] - R, cy - R, 2 * R, 2 * R, int(R), theme, dim, .4)
            if a > 0: S.check(c, q.get("mark", "check"), X[k], cy, R, theme, 0, min(a, dim))
        if i == keep and K > 0: c.drawRoundRect(rect(62, y + 2, 956, rh - 20), 38, 38, stroke(th["accent"], 4, K))
    line(c, s, t, theme, LOW, 88)


def object_(c, s, t, at, theme, T): OBJECTS[s["object"]](c, s, t, at, theme, None); caption(c, s, t, theme)


def type_(c, s, t, at, theme, T):
    line(c, s, t, theme, (84, 240, 860, 1060), s.get("size", 168), "middle"); wave(c, 84, 1380, 420, 90, T, theme, 26, .55)


# ---------- objects ----------
def street(c, theme, come, on):
    """A window, and a car outside it. come: how far it has pulled in, on: its headlights. The window is 830 x 800 at (330, 150)."""
    x, y, w, h = 330, 150, 830, 800; surface(c, "raised", x - 34, y - 34, w + 68, h + 68, 26, theme); c.save(); c.clipRect(rect(x, y, w, h)); c.drawRect(rect(x, y, w, h), paint("#080808"))
    for i, (hx, hh) in enumerate(((330, 330), (540, 400), (760, 350), (960, 420))): c.drawPath(poly((hx, y + h), (hx, y + h - hh), (hx + 100, y + h - hh - 70), (hx + 200, y + h - hh), (hx + 200, y + h)), paint("#161616")); c.drawRect(rect(hx + 70, y + h - hh + 36, 46, 58), paint("#4c4c4c" if i == 1 else "#222222"))
    c.drawRect(rect(x, 810, w, 200), paint("#101010")); k = .72 + .28 * come
    c.save(); c.translate(800, 868); c.scale(k, k); body = skia.Path(); body.moveTo(-248, 0); body.lineTo(-256, -110); body.quadTo(-250, -160, -196, -172); body.lineTo(-146, -272); body.quadTo(-136, -290, -110, -290); body.lineTo(110, -290); body.quadTo(136, -290, 146, -272); body.lineTo(196, -172); body.quadTo(250, -160, 256, -110); body.lineTo(248, 0); body.close()
    for q in (-214, 154): c.drawRoundRect(rect(q, -20, 60, 62), 12, 12, paint("#000000"))
    c.drawPath(body, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(0, -290), (0, 0)], [rgb("#5a5a5a"), rgb("#242424")]))); c.drawPath(body, stroke("#8c8c8c", 3, .7)); c.drawPath(poly((-124, -262), (124, -262), (164, -174), (-164, -174)), paint("#0c0c0c")); c.drawRoundRect(rect(-96, -96, 192, 44), 10, 10, paint("#0c0c0c")); surface(c, "plate", -62, -44, 124, 34, 6, theme, 1, .3)
    for q in (-186, 186): c.drawCircle(q, -112, 40, paint("#0a0a0a")); c.drawCircle(q, -112, 33, paint(mix("#4a4a4a", "#ffffff", on))); light(c, q, -112, 330, .85 * on)
    c.restore()
    for q in (x + w * .5 - 40,): surface(c, "raised", q, y - 10, 24, h + 20, 6, theme, 1, .5)
    surface(c, "raised", x - 10, y + 250, w + 20, 24, 6, theme, 1, .5); c.restore(); surface(c, "raised", x - 70, y + h, w + 200, 56, 18, theme)


def car(c, s, t, at, theme, box):
    """Night, a window, two headlights. They go out when the engine does ("off"); with "wojak" somebody is watching."""
    room(c, 760, 620, 900, 30); street(c, theme, out_cubic(prog(t, -.5 if s.get("_first") else -.1, 1.0)), 1 - prog(t, at(s["off"]), .12) if "off" in s else 1)
    if s.get("wojak") and s.get("watch", True): D.figure(c, s["wojak"], theme, -90, 400, 760, 760, t, -1, fill=.98)


def table(c, theme, y=1010, x=60, w=960):
    surface(c, "raised", x, y, w, 40, 16, theme); c.drawLine(x + 18, y + 1, x + w - 18, y + 1, stroke("#b0b0b0", 3, .8)); [surface(c, "raised", q, y + 40, 34, 700, 10, theme, 1, .5) for q in (x + 60, x + w - 94)]


def mess(c, theme, gone, seat=True):
    """The table before anybody tidies it: mugs, plates, a jumper on the chair, crisps. gone: four numbers, 0 there to 1 whisked away."""
    def lift(i, f):
        p = gone[i]
        if p < 1: c.save(); c.translate(-900 * p * p * (1 if i % 2 else -1), -90 * p); c.rotate(0); f(1); c.restore()
    def plates():
        for i in range(5): surface(c, "silver", 392 + (i % 2) * 12, 984 - i * 26, 260, 26, 13, theme, 1, .3)
        c.drawLine(450, 870, 610, 862, stroke("#c8c8c8", 13))
    def jumper():
        p = cast.curve([(250, 600), (330, 560), (400, 600), (500, 600), (570, 560), (650, 600), (720, 760), (640, 790), (610, 740), (610, 860), (290, 860), (290, 740), (260, 790), (180, 760)], True); c.save(); c.translate(146, 128); c.scale(.9, .9); c.rotate(-5); metal(c, p, 560, 860, .55); c.drawPath(cast.curve([(400, 602), (450, 640), (500, 602)]), stroke("#0a0a0a", 6))
        for q in range(320, 600, 28): c.drawLine(q, 826, q, 856, stroke("#0a0a0a", 4, .6))
        c.restore()
    if seat: S.chair(c, 520, 1240, 1.6, theme, .55)
    lift(2, lambda _: jumper()); lift(1, lambda _: plates()); lift(0, lambda _: [S.mug(c, x, y, theme, 1, k, f) for x, y, k, f in ((90, 1010, 1.25, 0), (236, 1010, 1.0, 0), (130, 862, .95, 0))]); lift(3, lambda _: S.bowl(c, 850, 1010, 1.35, theme))
    c.save(); c.translate(720, 996); c.rotate(-12); c.drawOval(rect(-34, -14, 68, 26), paint("#d8d8d8")); c.restore()


def tidy(c, s, t, at, theme, box):
    """Everything on the table goes the moment it is named. One crisp is missed."""
    room(c, 540, 620, 900, 40); table(c, theme); mess(c, theme, [prog(t, at(g), .32) for g in s.get("gone", [.08, .3, .5, .74])])


def pendant(c):
    """A lamp on its cord and the light under it, down to y 1090. The shade hangs at (540, 370)."""
    c.drawRect(skia.Rect.MakeLTRB(538, 0, 542, 330), paint("#6a6a6a")); c.drawPath(poly((470, 410), (505, 328), (575, 328), (610, 410), (1010, 1090), (70, 1090)), skia.Paint(AntiAlias=True, Dither=True, Shader=skia.GradientShader.MakeLinear([(0, 400), (0, 1090)], [S.D.W_(.22), S.D.W_(.02)]))); metal(c, poly((462, 412), (505, 322), (575, 322), (618, 412)), 320, 430)


def alone(c, s, t, at, theme, box):
    """One chair, one mug, one lamp."""
    room(c, 540, 500, 760, 26); c.save(); c.translate(0, -110); pendant(c)
    S.chair(c, 330, 1090, 1.05, theme); surface(c, "raised", 480, 800, 330, 34, 14, theme); c.drawLine(494, 801, 796, 801, stroke("#b0b0b0", 3, .8)); surface(c, "raised", 632, 834, 26, 256, 10, theme, 1, .5); surface(c, "raised", 550, 1074, 190, 20, 10, theme, 1, .5); S.mug(c, 610, 802, theme, 1, .85); c.restore()


def peephole(c, s, t, at, theme, box):
    cx, cy, r = 540, 600, 420; surface(c, "raised", cx - r - 44, cy - r - 44, 2 * r + 88, 2 * r + 88, r + 44, theme); surface(c, "inset", cx - r, cy - r, 2 * r, 2 * r, r, theme); c.save(); q = skia.Path(); q.addCircle(cx, cy, r - 6); c.clipPath(q, skia.ClipOp.kIntersect, True)
    c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((cx, cy - 60), r, [rgb("#6e6e6e"), rgb("#343434"), rgb("#0a0a0a")], [0, .6, 1])))   # the hall, bent by the lens
    c.drawPath(cast.curve([(100, 860), (320, 800), (540, 784), (760, 800), (980, 860), (980, 1100), (100, 1100)], True), paint("#222222")); d = skia.Path(); d.moveTo(400, 786); d.quadTo(384, 520, 408, 330); d.quadTo(540, 300, 672, 330); d.quadTo(696, 520, 680, 786); d.close(); c.drawPath(d, paint("#262626")); c.drawPath(d, stroke("#9a9a9a", 4, .6)); c.drawCircle(650, 580, 12, paint("#c8c8c8")); draw_text(c, "6", 480, 380, 120, 110, THEMES[theme]["head"], 84, "#d0d0d0", align="center")
    c.save(); c.translate(540, 930); k = 1 + .03 * math.sin(t * 1.4); c.scale(k, k); metal(c, poly((-210, 0), (-196, -250), (196, -250), (210, 0)), -250, 60, .34); c.drawPath(poly((-28, -250), (28, -250), (32, 0), (-32, 0)), paint("#ffffff", .22)); label(c, "number 6", -150, -160, 300, 92, theme, 54); c.restore()
    c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((cx, cy), r, [0, 0, rgb("#000000", 215)], [0, .7, 1]))); c.restore()


def seat(c, s, t, at, theme, box): x, y, w, h = box; S.chair(c, x + w / 2, y + h + 250, 1.9, theme)


def tin(c, s, t, at, theme, box): x, y, w, h = box; D.figure(c, "cast:tin", theme, x, y, w, h, t, -1, fill=1)


def tin_full(c, s, t, at, theme, box): room(c, 540, 620, 900, 60); D.figure(c, "cast:tin", theme, 0, 230, 1080, 900, t, -1, fill=1.1)


def counter(c, s, t, at, theme, box):
    """The lost property office."""
    th = THEMES[theme]; room(c, 540, 560, 900, 46)
    for j, y in enumerate((470, 700, 930)):
        surface(c, "raised", -40, y, 1160, 22, 8, theme, 1, .5)
        for i in range(6):
            w = (150, 118, 164, 132, 146, 120)[(i + j * 2) % 6]; h = (120, 150, 96, 138)[(i * 2 + j) % 4]; x = -14 + i * 186 + (j % 2) * 24; surface(c, "raised", x, y - h, w, h, 12, theme, 1, .6); surface(c, "plate", x + w / 2 - 28, y - h * .62, 56, 32, 6, theme, .85, .3); c.drawLine(x + w / 2, y - h, x + w / 2, y - h * .62, stroke("#8c8c8c", 3, .6))
    surface(c, "raised", 170, 140, 740, 132, 30, theme); [c.drawLine(q, 0, q, 142, stroke("#6a6a6a", 5)) for q in (260, 820)]; draw_text(c, "lost property", 190, 140, 700, 132, th["head"], 88, "silver", align="center")
    D.figure(c, s["wojak"], theme, 150, 330, 780, 720, t, -1, fill=.98); surface(c, "raised", -60, 1030, 1200, 960, 26, theme); surface(c, "silver", -60, 1020, 1200, 26, 13, theme, 1, .4); bell(c, 880, 1022, theme)


def bell(c, x, y, theme, k=1.0):
    c.save(); c.translate(x, y); c.scale(k, k); surface(c, "raised", -84, -20, 168, 22, 10, theme, 1, .4); p = skia.Path(); p.addArc(rect(-74, -92, 148, 148), 180, 180); p.close(); metal(c, p, -92, -10); surface(c, "silver", -12, -112, 24, 24, 10, theme, 1, .3); c.restore()


def banana(c, s, t, at, theme, box):
    room(c, 540, 560, 900, 56); c.save(); c.translate(500, 590); c.rotate(-8 + 1.2 * math.sin(t * 1.3)); p = skia.Path(); p.moveTo(-330, -190); p.cubicTo(-300, 120, 20, 300, 340, 110); p.lineTo(352, 60); p.cubicTo(150, 120, -130, 20, -236, -226); p.lineTo(-262, -300); p.lineTo(-318, -286); p.close(); metal(c, p, -300, 260)
    c.drawPath(cast.curve([(-282, -190), (-190, 20), (-20, 140), (150, 158), (320, 100)]), stroke("#0a0a0a", 5, .45)); c.drawPath(poly((336, 112), (354, 58), (318, 70), (306, 126)), paint("#1c1c1c")); c.drawPath(poly((-262, -300), (-318, -286), (-312, -252), (-254, -266)), paint("#1c1c1c")); c.restore()
    c.drawPath(cast.curve([(262, 312), (420, 260), (560, 300), (640, 390)]), stroke("#b0b0b0", 5)); c.save(); c.translate(640, 380); c.rotate(9 + 3 * math.sin(t * 1.7)); surface(c, "plate", -40, 0, 370, 170, 26, theme); c.drawCircle(0, 36, 13, paint("#141414")); draw_text(c, "banana?", -20, 24, 330, 130, THEMES[theme]["head"], 78, "#0a0a0a", align="center"); c.restore()


def under(c, s, t, at, theme, box):
    """The same counter, cut open."""
    th = THEMES[theme]; room(c, 540, 820, 800, 34); D.figure(c, s["wojak"], theme, 60, 150, 640, 450, t, -1, fill=.98); bell(c, 860, 600, theme); surface(c, "silver", -60, 596, 1200, 26, 13, theme, 1, .4); surface(c, "raised", -60, 620, 1200, 52, 16, theme); surface(c, "inset", 60, 690, 960, 400, 30, theme); light(c, 540, 900, 420, .20 * prog(t, at(.35), .8))
    for x, w, h in ((96, 150, 120), (850, 130, 170)): surface(c, "raised", x, 1084 - h, w, h, 12, theme, .7, .6)
    metal(c, poly((370, 1084), (370, 806), (710, 806), (710, 1084)), 800, 1120, .30); [c.drawLine(*q, stroke("#f0f0f0", 7)) for q in ((540, 808, 540, 1082), (372, 900, 708, 900))]; [c.drawPath(cast.curve([(540, 806), (540 + d * 60, 750), (540 + d * 96, 790), (540, 806)]), stroke("#e0e0e0", 7)) for d in (-1, 1)]; c.save(); c.rotate(-4, 540, 980); label(c, "Kevin", 430, 938, 220, 92, theme, 60); c.restore()


def kebab(c, s, t, at, theme, box):
    """The spit keeps turning. The knife does not."""
    room(c, 420, 520, 900, 50); surface(c, "raised", 356, 130, 28, 900, 12, theme, 1, .5); surface(c, "raised", 200, 160, 340, 40, 16, theme); surface(c, "raised", 180, 960, 380, 44, 16, theme)
    for i in range(13):
        w = 330 - 14 * i + 16 * math.sin(i * 2.1 + 1); y = 226 + i * 56; c.save(); inside(c, 370 - w / 2, y, w, 60, 26); c.drawRect(rect(200, y, 340, 60), skia.Paint(Shader=skia.GradientShader.MakeLinear([(370 - w / 2, 0), (370 + w / 2, 0)], [rgb("#b8b8b8"), rgb("#8a8a8a"), rgb("#303030")])))
        for j in range(3): q = ((t * .16 + j / 3 + i * .23) % 1); c.drawOval(rect(370 - w / 2 + w * q - 26, y + 14, 60, 20), paint("#e8e8e8" if j else "#3a3a3a", .30 * math.sin(math.pi * q)))
        c.restore(); c.restore(); c.drawRoundRect(rect(370 - w / 2, y, w, 60), 26, 26, stroke("#0a0a0a", 3, .7))
    table(c, theme, 1004, -40, 1160); p = out_cubic(prog(t, at(s.get("down", .62)), .5)); c.save(); c.translate(600 + 10 * p, 440 + 544 * p); c.rotate(-62 * (1 - p)); b = skia.Path(); b.moveTo(0, -4); b.lineTo(270, -16); b.lineTo(270, 22); b.quadTo(110, 30, 0, -4); b.close(); metal(c, b, -16, 30); surface(c, "raised", 268, -20, 150, 40, 16, theme, 1, .4); c.restore()


def desk(c, s, t, at, theme, box): room(c, 540, 620, 900, 50); S.prop(c, "messy", 540, 1000, 1.42, t, lambda i: prog(t, -.2 + .28 * i, .3), theme)


def shoe(c, k):
    """A running shoe facing right, standing on y 0, 690 wide. k darkens it."""
    up = skia.Path(); up.moveTo(-330, -60); up.cubicTo(-350, -170, -330, -250, -300, -292); up.quadTo(-250, -262, -170, -290); up.lineTo(-130, -300); up.cubicTo(-70, -200, 60, -160, 190, -140); up.cubicTo(300, -124, 340, -100, 338, -56); up.close(); metal(c, up, -300, 20, .10 + k); so = skia.Path(); so.moveTo(-346, -66); so.lineTo(344, -62); so.quadTo(372, -20, 320, 0); so.lineTo(-320, 0); so.quadTo(-366, -8, -346, -66); so.close(); metal(c, so, -120, 60, k)
    c.drawPath(cast.curve([(-300, -100), (-210, -170), (-120, -120), (40, -96), (60, -66)]), stroke("#0a0a0a", 6, .8)); [c.drawLine(-122 + i * 48, -262 + i * 27, -66 + i * 48, -286 + i * 27, stroke("#0a0a0a", 9)) for i in range(5)]; [c.drawLine(-300 + i * 50, -4, -288 + i * 50, -20, stroke("#0a0a0a", 5, .6)) for i in range(13)]


def shoes(c, s, t, at, theme, box):
    """Never worn. The tag is still on."""
    room(c, 540, 640, 900, 56); table(c, theme, 960, -40, 1160)
    c.save(); c.translate(620, 926); c.scale(1.05, 1.05); shoe(c, .5); c.restore(); c.save(); c.translate(490, 962); c.scale(1.28, 1.28); shoe(c, 0); c.restore()
    c.drawPath(cast.curve([(270, 600), (220, 500), (300, 420)]), stroke("#b0b0b0", 5)); c.save(); c.translate(300, 410); c.rotate(-6 + 3 * math.sin(t * 1.6)); surface(c, "plate", -30, -90, 400, 150, 24, theme); c.drawCircle(4, -16, 12, paint("#141414")); draw_text(c, "brand new", 24, -90, 330, 150, THEMES[theme]["head"], 62, "#0a0a0a", align="center"); c.restore()


def medal(c, s, t, at, theme, box):
    th = THEMES[theme]; room(c, 540, 700, 900, 50); c.save(); c.rotate(1.6 * math.sin(t * 1.5), 540, -200)
    for a, b, k in ((230, 380, .72), (850, 700, .55)): p = poly((a - 80, -260), (a + 80, -260), (540 + 80 * (1 if a < 540 else 1), 520), (540 - 80, 520)); metal(c, p, -200, 560, k); c.drawLine(a, -260, 540, 520, stroke("#e8e8e8", 16, .75))
    surface(c, "silver", 500, 486, 80, 60, 24, theme, 1, .5); surface(c, "silver", 290, 530, 500, 500, 250, theme); c.drawCircle(540, 780, 214, stroke("#0a0a0a", 4, .35)); draw_text(c, "runner", 330, 660, 420, 150, th["head"], 116, th["deep"], align="center"); draw_text(c, "0 km", 330, 806, 420, 90, th["body"], 64, th["deep"], align="center"); c.restore()


def receipt(c, s, t, at, theme, box):
    th = THEMES[theme]; room(c, 540, 560, 900, 46); h = 800 * out_cubic(prog(t, at(s.get("at0", .35)), 1.1)); c.save(); c.clipRect(skia.Rect.MakeLTRB(0, 244, 1080, 1200)); c.translate(0, h - 800)
    p = skia.Path(); p.moveTo(250, 200); p.lineTo(830, 200); p.lineTo(830, 1020)
    for i in range(20): p.lineTo(830 - 29 * (i + 1) + (0), 1044 if i % 2 == 0 else 1020)
    p.close(); c.drawPath(p, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(250, 0), (830, 0)], [rgb("#f4f4f4"), rgb("#d8d8d8")]))); draw_text(c, "receipt", 300, 330, 480, 110, th["head"], 84, th["deep"])
    for i, (a, b) in enumerate((("plans", "0"), ("runs", "1"))): y = 480 + i * 104; draw_text(c, a, 300, y, 300, 90, th["body"], 64, th["deep"]); draw_text(c, b, 600, y, 180, 90, th["body"], 64, th["deep"], align="right")
    [c.drawLine(300 + i * 22, 712, 310 + i * 22, 712, stroke("#0a0a0a", 4, .6)) for i in range(22)]; draw_text(c, "done", 300, 730, 480, 120, th["head"], 92, th["deep"], align="right"); x = 300
    for i in range(34): w = (5, 9, 4, 13)[(i * 7 + i // 3) % 4]; c.drawRect(rect(x, 880, w, 100), paint("#0a0a0a")); x += w + 6
    c.restore(); surface(c, "raised", 180, 170, 720, 84, 30, theme); surface(c, "inset", 226, 226, 628, 16, 8, theme, 1, .4)


def fridge(c, s, t, at, theme, box):
    """Midnight, and the only light in the kitchen."""
    room(c, 300, 620, 1000, 40); light(c, 330, 620, 760, .34); surface(c, "raised", 60, 150, 500, 980, 40, theme); inside(c, 90, 180, 440, 960, 20); c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((310, 300), 860, [rgb("#ffffff"), rgb("#d4d4d4"), rgb("#8a8a8a")])))
    for y in (460, 700, 930): c.drawRect(rect(90, y, 440, 12), paint("#8a8a8a"))
    def jar(x, y, w, h, k, lid=True): metal(c, skia.Path().addRoundRect(rect(x, y - h, w, h), 16, 16), y - h, y, k); lid and c.drawRoundRect(rect(x - 4, y - h - 14, w + 8, 26), 6, 6, paint("#141414"))
    jar(120, 460, 74, 140, .55); jar(214, 460, 74, 110, .7); jar(318, 460, 170, 84, .3); jar(130, 700, 210, 90, .62, False); jar(380, 700, 72, 176, .75); jar(120, 930, 90, 120, .4); jar(230, 930, 90, 120, .4); jar(340, 930, 90, 120, .4)
    w = [(440, 640), (440, 640), (500, 700), (350, 700)]; c.drawPath(cast.curve([(150, 610), (150, 610), (330, 572), (330, 610)], True), paint("#f0f0f0")); c.drawPath(cast.curve([(150, 610), (150, 610), (330, 572), (330, 610)], True), stroke("#0a0a0a", 5)); c.restore(); surface(c, "raised", -30, 120, 100, 1040, 26, theme); surface(c, "silver", 30, 480, 18, 240, 9, theme, 1, .4)
    D.figure(c, s["wojak"], theme, 440, 400, 700, 760, t, -1, flip=True, fill=.98)


def flag(c, s, t, at, theme, box):
    """A white flag. "inch": it goes up a little at a time. Otherwise all at once, at "up"."""
    room(c, 540, 460, 900, 44); surface(c, "raised", 236, 130, 26, 1000, 12, theme); surface(c, "silver", 228, 104, 42, 42, 21, theme, 1, .4); v = sum(out_cubic(prog(t, at(q), .25)) for q in (.12, .36, .6, .84)) * .07 if s.get("inch") else .28 + .72 * out_cubic(prog(t, at(s.get("up", .72)), .45)); y = 800 - 630 * v
    n = 24; amp = 10 + 16 * v; wv = lambda i: amp * math.sin(i * .42 - t * 5) * i / n; p = skia.Path(); p.moveTo(262, y); [p.lineTo(262 + 640 * i / n, y + wv(i)) for i in range(n + 1)]; [p.lineTo(262 + 640 * i / n, y + 400 + wv(i)) for i in range(n, -1, -1)]; p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(262 - t * 70 % 300, 0), (562 - t * 70 % 300, 40)], [rgb("#ffffff"), rgb("#c6c6c6"), rgb("#ffffff")], None, skia.TileMode.kRepeat))); c.drawPath(p, stroke("#0a0a0a", 6))


def steam(c, x0, y, t):
    for i in range(3):
        q = (t * .28 + i / 3) % 1; x = x0 + i * 140; c.drawPath(cast.curve([(x + 18 * math.sin(k * 1.5 + t * 2 + i), y - 190 * q - k * 28) for k in range(5)]), stroke("#ffffff", 9, .34 * math.sin(math.pi * q)))


def soup(c, s, t, at, theme, box):
    room(c, 540, 460, 900, 56); D.figure(c, s["wojak"], theme, 90, 130, 900, 760, t, -1, fill=.98); up = 60 * (1 - out_cubic(prog(t, at(.35), .6))); c.save(); c.translate(0, up)
    steam(c, 400, 740, t)
    [c.drawRoundRect(rect(x, 850, 90, 60), 26, 26, stroke("#8c8c8c", 20)) for x in (180, 810)]; p = skia.Path(); p.addRoundRect(rect(224, 790, 632, 330), 60, 60); metal(c, p, 780, 1160, .12); surface(c, "silver", 200, 766, 680, 46, 23, theme, 1, .5); c.restore()


def facedown(c, s, t, at, theme, box):
    """A phone, put down on its face."""
    room(c, 540, 560, 900, 46); q = out_cubic(prog(t, -.1, .5)); c.save(); c.translate(540, 600 - 60 * (1 - q)); c.rotate(-14 - 5 * (1 - q)); p = skia.Path(); p.addRoundRect(rect(-230, -440, 460, 880), 78, 78); surface(c, "raised", -230, -440, 460, 880, 78, theme); metal(c, p, -620, 560, .42); surface(c, "raised", -190, -400, 190, 200, 50, theme, 1, .7)
    for x, y in ((-142, -350), (-52, -350), (-142, -254)): surface(c, "inset", x - 34, y - 34, 68, 68, 34, theme, 1, .5); c.drawCircle(x, y, 17, paint("#2c2c2c")); c.drawCircle(x - 6, y - 6, 5, paint("#ffffff", .8))
    c.drawCircle(-52, -254, 13, paint("#d8d8d8")); c.restore()


def ceiling(c, s, t, at, theme, box):
    """What was on."""
    x, y, w, h = box; cx, cy = x + w * .5, y + h * .47; c.drawPaint(skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial((cx, cy), 720, [rgb("#f4f4f4"), rgb("#bcbcbc"), rgb("#6a6a6a")]))); c.drawPath(cast.curve([(x, y + 130), (x + 90, y + 170), (x + 130, y + 150), (x + 210, y + 230), (x + 250, y + 226)]), stroke("#4a4a4a", 4))
    for r, k in ((170, .16), (146, .05), (74, .3)): c.drawCircle(cx, cy, r, paint(mix("#e4e4e4", "#000000", k))); c.drawCircle(cx, cy, r, stroke("#0a0a0a", 4, .5))
    c.drawCircle(cx, cy, 46, paint("#ffffff")); c.drawCircle(cx, cy, 46, stroke("#0a0a0a", 5))


OBJECTS = dict(car=car, tidy=tidy, alone=alone, peephole=peephole, chair=seat, tin=tin, tin_full=tin_full, counter=counter, banana=banana, under=under, kebab=kebab, desk=desk, shoes=shoes, medal=medal, receipt=receipt, fridge=fridge, flag=flag, soup=soup, facedown=facedown, ceiling=ceiling)


# ---------- what is on the feed ----------
def f_pool(c, x, y, t, theme):
    metal(c, poly((x - 400, y + 190), (x - 230, y - 90), (x + 230, y - 90), (x + 400, y + 190)), y - 100, y + 320, .62); q = poly((x - 330, y + 160), (x - 200, y - 60), (x + 200, y - 60), (x + 330, y + 160)); c.drawPath(q, paint("#0e0e0e")); c.save(); c.clipPath(q, skia.ClipOp.kIntersect, True)
    for i in range(5): c.drawPath(cast.curve([(x - 360 + j * 60, y - 20 + i * 42 + 8 * math.sin(j * 1.7 + t * 3 + i)) for j in range(13)]), stroke("#d8d8d8", 6, .25 + .12 * i))
    c.restore(); D.figure(c, "cast:stranger", theme, x - 210, y - 420, 420, 370, t, -1, fill=1)


def f_pan(c, x, y, t, theme):
    c.drawLine(x + 200, y - 60, x + 460, y - 190, stroke("#5a5a5a", 54)); c.drawCircle(x - 40, y - 20, 290, paint("#8c8c8c")); c.drawCircle(x - 40, y - 20, 268, paint("#101010")); p = cast.curve([(x - 220, y - 40), (x - 150, y - 170), (x - 10, y - 190), (x + 130, y - 110), (x + 130, y + 40), (x + 20, y + 140), (x - 130, y + 110)], True); metal(c, p, y - 190, y + 300); c.drawCircle(x - 40, y - 30, 76, paint("#9a9a9a")); c.drawCircle(x - 40, y - 30, 76, stroke("#0a0a0a", 5)); c.drawCircle(x - 64, y - 54, 16, paint("#ffffff"))


def f_wedding(c, x, y, t, theme):
    arch = skia.Path(); arch.addArc(rect(x - 380, y - 400, 760, 760), 180, 180); c.drawPath(arch, stroke("#6a6a6a", 16))
    for i in range(15): a = math.pi * (1 + i / 14); c.drawCircle(x + 380 * math.cos(a), y - 20 + 380 * math.sin(a), 26, paint("#d8d8d8" if i % 2 else "#8a8a8a"))
    D.figure(c, "cast:friend:happy", theme, x - 390, y - 220, 440, 540, t, -1, fill=.9); D.figure(c, "cast:commuter:happy", theme, x - 50, y - 220, 440, 540, t, -1, flip=True, fill=.88)


FEED = dict(pool=f_pool, pan=f_pan, wedding=f_wedding)
LOOKS = {"frame": frame, "face": face, "lie": lie, "phone": phone, "feed": feed, "ring": ring, "profile": profile, "two": two, "split": split, "list": list_, "object": object_, "type": type_}


def clip(c, s, t, at, theme, W, H, T): LOOKS[s.get("look", "frame")](c, s, t, at, theme, T)
