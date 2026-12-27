"""Scene templates. Each draws one frame: fn(c, s, t, at, theme, W, H, T).

s   scene dict from episode.json          t   seconds since scene start      T  seconds since video start
at  at(i) -> second when narration beat i starts (floats interpolate inside a beat)
Every element carries "at" (default 0), so visuals land on the words.
Any "wojak" can be a sprite or a drawn person from cast.py ("cast:rosie", "cast:rosie:happy").

Design rules (obsidian): everything is black glass lit from the top left. What you read sits on raised
panels, what fills or receives sits in wells cut to pure black, silver is for data. The accent means "now":
the scrubber plus at most one word or one ring per frame. Text is left aligned; nothing is under 32 px.
A panel is never empty: until its first line lands it shows the live waveform.

The code plate: when an episode teaches named things, give the scene "code": {"n": 7, "t": "Order First", "at": 1.2} (or a
list of them) in say, list, chat, stop, duo or quote. It is always the same silver plate in the same place, and it is the
only thing that looks like that. Until the name lands it is a black well with the voice in it.
"""
import math, re
import skia
from . import cast, draw as D
from .draw import THEMES, clamp, draw_text, fit, font, mix, out_back, out_cubic, paint, portrait, prog, rgb, ring, silver_paint, surface, track, wave

L = (60, 60, 740, 880)      # portrait on the left
R = (830, 60, 1030, 880)    # panel beside it
RIGHT = (1120, 60, 740, 880), (60, 60, 1030, 880)   # mirrored: portrait, panel


def pick(seq, at, t):
    """'wojak' may be a name or [[name, at], ...]; returns (name, enter_time)."""
    if isinstance(seq, str): return seq, 0.0
    cur = (seq[0][0], at(seq[0][1]))
    for n, a in seq:
        if t >= at(a): cur = (n, at(a))
    return cur


def sprite_names(s):
    out = []
    def walk(o, key=None):
        if isinstance(o, dict):
            for k, v in o.items(): walk(v, k)
        elif isinstance(o, list):
            if key == "wojak" and o and isinstance(o[0], list): out.extend(n for n, _ in o)
            else:
                for v in o: walk(v, key)
        elif key == "wojak" and isinstance(o, str): out.append(o)
    walk(s)
    return out


def art(c, s, at, t, theme, box=L, **k):
    n, e = pick(s["wojak"], at, t); portrait(c, n, theme, *box, t, e, **k)


def tag(c, text, x, y, theme, h=64):
    th = THEMES[theme]; w = D.word(text, th["body"], 34)[1] + 60
    surface(c, "inset", x, y, w, h, h // 2, theme, depth=.55); c.drawTextBlob(D.word(text, th["body"], 34)[0], x + 30, y + h * .68, paint(th["soft"])); return w


def check(c, kind, x, y, r, theme, k=0, a=1.0):
    th = THEMES[theme]
    if kind == "check":
        surface(c, "silver", x - r, y - r, 2 * r, 2 * r, r, theme, a, .4); p = skia.Path(); p.moveTo(x - r * .40, y + r * .02); p.lineTo(x - r * .1, y + r * .32); p.lineTo(x + r * .42, y - r * .32); c.drawPath(p, D.stroke(th["deep"], r * .19, a))
    else:
        surface(c, "raised", x - r, y - r, 2 * r, 2 * r, r, theme, a, .4)
        if kind == "x": q = D.stroke(th["ink"], r * .16, a); d = r * .3; c.drawLine(x - d, y - d, x + d, y + d, q); c.drawLine(x - d, y + d, x + d, y - d, q)
        else: draw_text(c, str(k + 1), x - r, y - r, 2 * r, 2 * r, th["head"], int(r * 1.05), th["ink"], align="center", alpha=a)


def idle(c, x, y, w, h, T, theme, a):
    """The voice itself, shown wherever a panel is still waiting for its first line."""
    if a > .01: bh = 150; wave(c, x + w * .18, y + (h - bh) / 2, w * .64, bh, T, theme, 34, a * .8)


def code_of(s): q = s.get("code") or []; return q if isinstance(q, list) else [q]


PLATE = 190   # its height; the panel underneath starts 24 px lower


def plate(c, s, t, at, theme, x, y, w, T, h=PLATE):
    """The name of a code, engraved. One treatment everywhere, so a screenshot of any of them looks like the set."""
    th = THEMES[theme]; cur = code_of(s)[0]
    for q in code_of(s)[1:]: cur = q if t >= at(q.get("from", q.get("at", 0))) else cur
    p = prog(t, at(cur.get("at", 0)) - .06, .3); mark = f"code {cur['n']} of {s.get('_codes', cur['n'])}"; m = h * .13 if h == PLATE else 10; k = h / PLATE
    surface(c, "inset", x, y, w, h, 40, theme)
    if p < 1: draw_text(c, mark, x, y + m, w, 48 * k, th["body"], 36, th["mute"], align="center", alpha=1 - p); wave(c, x + w / 2 - 200, y + h * .48, 400, h * .32, T, theme, 26, (1 - p) * .6)
    if p > 0:
        surface(c, "plate", x + 8, y + 8, w - 16, h - 16, 33, theme, p * 1.6, .5); draw_text(c, mark, x, y + m, w, 48 * k, th["body"], 36, mix(th["deep"], "#808080", .45), align="center", alpha=p)
        draw_text(c, cur["t"], x + 36, y + 66 * k, w - 72, h - 84 * k + (12 if k < 1 else 0), th["head"], 80 if k == 1 else 74, th["deep"], align="center", alpha=clamp(p * 1.4), reveal=prog(t, at(cur.get("at", 0)) - .06, .35), lead=1.1)


# ---------------- narrated scenes ----------------
def say(c, s, t, at, theme, W, H, T):
    """Lines arrive like synced lyrics: the block glides to stay centred, and the accent follows the voice."""
    th = THEMES[theme]; right = s.get("side") == "right"; box, (x, y, w, h) = RIGHT if right else (L, R)
    art(c, s, at, t, theme, box, flip=right)
    if s.get("code"): plate(c, s, t, at, theme, x, y, w, T); y += PLATE + 24; h -= PLATE + 24
    surface(c, "raised", x, y, w, h, 48, theme)
    lines = s["lines"]; first = at(lines[0].get("at", 0)); idle(c, x, y, w, h, T, theme, 1 - prog(t, first - .15, .25) if first > .2 else 0)
    if s.get("swap"): lines = [l for l in lines if t >= at(l.get("at", 0))][-1:] or lines[:1]
    st = {"big": (th["head"], 108, "silver", 1.14), "body": (th["light"], 62, th["soft"], 1.3), "small": (th["light"], 42, th["soft"], 1.3), "hl": (th["head"], 78, "silver", 1.16)}
    pad, px, gap = 80, 44, 46; boxes, iw = [], w - 160; solo = 1.24 if s.get("swap") else 1   # one line at a time can be bigger
    for l in lines:
        ty = l.get("style", "big"); f, sz, col, lead = st[ty]; sz = int(sz * solo); e = px if ty == "hl" else 0
        sz, lay = fit(l["t"], f, iw - 2 * e, 520, sz, lead=lead); boxes.append((l, ty, f, sz, col, lead, e, len(lay) * sz * lead + e * 1.3, max(m for _, m in lay)))
    tot = sum(b[7] + gap for b in boxes) - gap; k = min(1, (h - 130) / max(tot, 1)); arr = [out_cubic(prog(t, at(b[0].get("at", 0)) - .12, .45)) for b in boxes]; arr[0] = 1
    vis = sum((b[7] + gap) * q for b, q in zip(boxes, arr)) - gap; lit = [n for n, b in enumerate(boxes) if b[1] == "big" and "*" in b[0]["t"]]
    c.save(); c.translate(x + pad, y + (h - vis * k) / 2); c.scale(k, k); yy = 0
    for n, (l, ty, f, sz, col, lead, e, bh, mw) in enumerate(boxes):
        a0 = at(l.get("at", 0)); p = prog(t, a0, .35)
        if p > 0:
            if e: surface(c, "inset", 0, yy, mw + 2 * e, bh, min(48, int(bh / 2)), theme, p * 1.5, .8)
            after = [q for q in lit if q > n]; hl = mix(th["accent"], th["ink"], arr[after[0]] if after else 0) if ty == "big" else th["ink"]
            draw_text(c, l["t"], e, yy + e * .65, iw - 2 * e + 4, bh - e * 1.3 + 4, f, sz, col, hl, reveal=prog(t, a0 - .06, .45), lead=lead, valign="top")
        yy += bh + gap
    c.restore()


def duo(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]
    for who, x in (("left", 60), ("right", W - 560)):
        d = s[who]; n, e = pick(d["wojak"], at, t); portrait(c, n, theme, x, 60, 500, 780, t, e, flip=who == "right")
        surface(c, "inset", x, 864, 500, 76, 38, theme, depth=.7); draw_text(c, d.get("name", ""), x + 30, 864, 440, 76, th["body"], 40, th["ink"], align="center")
    x0, w = 596, 728; hs = []; y0 = 60
    if s.get("code"): y0 += PLATE + 24; plate(c, s, t, at, theme, x0, 60, w, T)
    room = 940 - y0
    for l in s["lines"]:
        sz, lay = fit(l["t"], th["body"], 520, 320, 54, lead=1.22); hs.append((sz, max(m for _, m in lay), len(lay) * sz * 1.22 + 64))
    arr = [out_cubic(prog(t, at(l.get("at", 0)) - .1, .4)) for l in s["lines"]]; arr[0] = 1; vis = sum((q[2] + 30) * a for q, a in zip(hs, arr)) - 30; y = y0 + max(0, (room - vis) / 2) - max(0, vis - room); c.save(); c.clipRect(skia.Rect.MakeLTRB(x0 - 60, y0 - 12 if s.get("code") else -60, x0 + w + 60, H))
    idle(c, x0, y0, w, room, T, theme, 1 - prog(t, at(s["lines"][0].get("at", 0)) - .15, .25) if at(s["lines"][0].get("at", 0)) > .2 else 0)
    for l, (sz, mw, h) in zip(s["lines"], hs):
        a0 = at(l.get("at", 0)); p = prog(t, a0, .35)
        if p > 0:
            me = l["who"] == "right"; bw = mw + 88; x = x0 + w - bw if me else x0; q = out_cubic(p)
            c.save(); c.translate((1 - q) * (40 if me else -40), 0); surface(c, "silver" if me else "raised", x, y, bw, h, 44, theme, p * 2, .8)
            draw_text(c, l["t"], x + 44, y + 32, mw + 6, h - 62, th["body"], sz, th["deep"] if me else th["ink"], th["deep"] if me else th["accent"], alpha=clamp(p * 2)); c.restore()
        y += h + 30
    c.restore()


def chat(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; art(c, s, at, t, theme); x, y, w, h = 965, 60, 760, 880
    if s.get("code"): plate(c, s, t, at, theme, 830, y, 1030, T); y += PLATE + 24; h -= PLATE + 24
    surface(c, "raised", x, y, w, h, 84, theme); surface(c, "inset", x + 18, y + 18, w - 36, h - 36, 68, theme, depth=.8); surface(c, "raised", x + w / 2 - 70, y + 38, 140, 32, 16, theme, depth=.3)
    draw_text(c, s.get("name", ""), x, y + 82, w, 62, th["body"], 44, th["ink"], align="center"); c.drawLine(x + 60, y + 160, x + w - 60, y + 160, paint("#ffffff", .14, StrokeWidth=2))
    shown = [m for m in s["msgs"] if t >= at(m.get("at", 0))]; hs = []
    for m in s["msgs"]:
        sz, lay = fit(m["t"], th["body"], 540, 400, 44, lead=1.2); hs.append((sz, max(q for _, q in lay), len(lay) * sz * 1.2 + 42))
    if not shown: idle(c, x, y + 160, w, h - 200, T, theme, 1)
    tot = sum((q[2] + 20) * out_cubic(prog(t, at(m.get("at", 0)), .3)) for m, q in zip(s["msgs"], hs)); yy = y + 180 - max(0, tot - (h - 220)); c.save(); c.clipRect(skia.Rect.MakeXYWH(x + 20, y + 162, w - 40, h - 190))
    for m, (sz, mw, mh) in zip(s["msgs"], hs):
        p = prog(t, at(m.get("at", 0)), .3); me = m["who"] == "me"
        if p <= 0: continue
        if m["who"] == "sys": draw_text(c, m["t"], x + 60, yy, w - 120, mh, th["body"], 42, th["mute" if m.get("dim") else "accent"], align="center", alpha=p); yy += mh + 20; continue
        bw = mw + 64; bx = x + w - 48 - bw if me else x + 48; dy = (1 - out_cubic(p)) * 24; p *= clamp(1 - (y + 172 - yy) / 40)   # scrolled-off bubbles fade, never get sliced
        if p <= 0: yy += mh + 20; continue
        surface(c, "silver" if me else "raised", bx, yy + dy, bw, mh, 36, theme, p * 2, .5); draw_text(c, m["t"], bx + 32, yy + dy + 20, mw + 6, mh - 38, th["body"], sz, th["deep"] if me else th["ink"], alpha=clamp(p * 2), lead=1.2); yy += mh + 20
    c.restore()


def stat(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; art(c, s, at, t, theme); x, y, w, h = R; surface(c, "raised", x, y, w, h, 48, theme); a0 = at(s.get("at", 0)); p = out_cubic(prog(t, a0, 1.3)); on = prog(t, a0 - .1, .25)
    m = re.match(r"^(\D*)([\d.,]+)(.*)$", s["value"]); raw = m.group(2).replace(",", ""); dec = len(raw.split(".")[1]) if "." in raw else 0
    shown = f"{m.group(1)}{float(raw) * p:,.{dec}f}{m.group(3)}"; cx = x + w / 2
    dy = 110 * (1 - out_cubic(prog(t, a0 - .1, .5)))   # the dial waits in the middle, then makes room for its label
    if "%" in s["value"]: ring(c, cx, y + 330 + dy, 270, float(raw) / 100 * p, theme, 34); box = (cx - 180, y + 230 + dy, 360, 200, 136)
    else: surface(c, "inset", x + 80, y + 80 + dy, w - 160, 480, 60, theme); box = (x + 140, y + 80 + dy, w - 280, 480, 340)
    if on < 1: wave(c, cx - 120, y + 290 + dy, 240, 80, T, theme, 16, (1 - on) * .8)
    draw_text(c, shown, *box[:4], th["head"], box[4], "silver", align="center", alpha=on)
    draw_text(c, s["label"], x + 80, y + 615, w - 160, 130, th["body"], 64, th["soft"], th["ink"], "center", reveal=prog(t, a0 + .1, .5), lead=1.2)
    if s.get("source"): draw_text(c, s["source"], x + 80, y + h - 122, w - 160, 96, th["light"], 34, th["mute"], align="center", alpha=prog(t, a0 + .5, .4), lead=1.3)


def bars(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; surface(c, "raised", 60, 60, W - 120, 880, 48, theme); x, w = 140, W - 280; draw_text(c, s["title"], x, 100, w, 110, th["head"], 76, "silver", reveal=prog(t, 0, .4)); note, src = s.get("note"), s.get("source")
    it = s["items"]; mx = s["max"] if "max" in s else 100 if all(re.fullmatch(r"[\d.]+%", str(i.get("text", ""))) for i in it) else max(i["value"] for i in it) * 1.04; n = len(it); top = 236; room = (694 if note else 850) - top; sl = room / n; bh = min(112, sl - 100); tw = w - 330; pad = 9
    for k, i in enumerate(it):
        a0 = at(i.get("at", 0)); p = prog(t, a0, .9); y = top + k * sl + (sl - bh - 82) / 2; on = clamp(p * 3); hl = i.get("hl")
        draw_text(c, i["label"], x, y, tw, 74, th["body"], 52, th["ink"] if hl else th["soft"], alpha=.45 + .55 * on); y += 82; surface(c, "inset", x, y, tw, bh, int(bh / 2), theme, depth=.8)
        if p > 0:
            z = bh - 2 * pad; Lw = max(z, (tw - 2 * pad) * i["value"] / mx * out_cubic(p)); q = silver_paint(theme, y + pad, y + pad + z)
            if not hl: q.setAlphaf(.40)
            else: c.drawRoundRect(skia.Rect.MakeXYWH(x + pad - 6, y + pad - 6, Lw + 12, z + 12), z / 2 + 6, z / 2 + 6, paint("#ffffff", .08))
            c.drawRoundRect(skia.Rect.MakeXYWH(x + pad, y + pad, Lw, z), z / 2, z / 2, q); draw_text(c, i.get("text", str(i["value"])), x + tw + 20, y - 30, 310, bh + 60, th["head"], 116, th["accent"] if hl else "silver", align="right", alpha=clamp(p * 2 - .5))
    if note: r = prog(t, at(note["at"]), .45); surface(c, "inset", x, 712, w, 124, 62, theme, .5 + .5 * r, .8); draw_text(c, note["t"], x + 60, 712, w - 120, 124, th["body"], 54, th["soft"], th["ink"], "center", reveal=r)
    if src: draw_text(c, src, x, 858, w, 56, th["light"], 34, th["mute"])


def study(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; s = {**s, "wojak": s.get("wojak", "smart_glasses_notes")}; art(c, s, at, t, theme); x, y, w, h = R; surface(c, "raised", x, y, w, h, 48, theme)
    tag(c, s.get("tag", "the study"), x + 72, y + 64, theme); sz, lay = fit(s["title"], th["head"], w - 150, 190, D.snug(s["title"], th["head"], w - 150, 82), lead=1.14); ht = len(lay) * sz * 1.14; draw_text(c, s["title"], x + 76, y + 152, w - 150, 192, th["head"], sz, "silver", th["accent"], valign="top", lead=1.14)
    top = y + 152 + ht + 40; bot = y + h - 128; n = max(len(s["points"]), 1); ph = min((bot - top) / n, 172); ps = min([fit(p["t"], th["body"], w - 210, ph - 10, 54, lead=1.14)[0] for p in s["points"]] or [54])
    for k, p in enumerate(s["points"]):
        r = prog(t, at(p.get("at", 0)), .45); yy = top + k * ph
        surface(c, "inset", x + 76, yy + ph / 2 - 17, 26, 26, 13, theme, 1, .3)   # an empty socket until the voice gets there
        if r > 0: surface(c, "silver", x + 80, yy + ph / 2 - 13, 18, 18, 9, theme, r * 2, .25); draw_text(c, p["t"], x + 136, yy, w - 210, ph - 10, th["body"], ps, th["soft"], th["ink"], reveal=r, lead=1.14)
    a0 = at(s["points"][0].get("at", 0)) if s["points"] else 0; w0 = 1 - prog(t, a0 - .2, .25)
    if a0 > .3 and w0 > 0: wave(c, x + 136, top + 10, w - 260, bot - top - 20 if bot - top < 200 else 180, T, theme, 40, w0 * .7)
    c.drawLine(x + 76, y + h - 108, x + w - 76, y + h - 108, paint("#ffffff", .13, StrokeWidth=2)); draw_text(c, s["cite"], x + 76, y + h - 100, w - 152, 76, th["light"], 34, th["mute"])


def list_(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; has = "wojak" in s; box, pan = RIGHT; x, y, w, h = pan if has else (60, 60, W - 120, 880)
    if has: art(c, s, at, t, theme, box, flip=True)
    code = s.get("code")
    if code: plate(c, s, t, at, theme, x, y, w, T); y += PLATE + 24; h -= PLATE + 24
    surface(c, "raised", x, y, w, h, 48, theme); ht = -46   # a plate is the title
    if not code: sz, lay = fit(s["title"], th["head"], w - 150, 170, D.snug(s["title"], th["head"], w - 150, 76), lead=1.14); ht = max(1, len(lay)) * sz * 1.14; draw_text(c, s["title"], x + 76, y + 62, w - 150, 176, th["head"], sz, "silver", th["accent"], reveal=prog(t, 0, .4), valign="top", lead=1.14)
    it = s["items"]; top = y + 62 + ht + 40; hh = (y + h - 60 - top + 24) / len(it); rh = min(hh - 24, 168); nx = 56 + max(rh / 2, 66) + min(38, rh * .3) + 30; ps = min(fit(i["t"], th["body"], w - 90 - nx, rh - 26, 56, lead=1.1)[0] for i in it)
    for k, i in enumerate(it):
        p = prog(t, at(i.get("at", 0)), .35); yy = top + k * hh; m = i.get("mark", "num"); r = min(38, rh * .3)
        surface(c, "inset", x + 56, yy, w - 112, rh, min(48, int(rh / 2)), theme, 1, .7); cx = x + 56 + max(rh / 2, 66)
        if m == "num": check(c, m, cx, yy + rh / 2, r, theme, k, .35 + .65 * p)
        else: surface(c, "raised", cx - r, yy + rh / 2 - r, 2 * r, 2 * r, int(r), theme, 1, .4); (p > 0 and check(c, m, cx, yy + rh / 2, r, theme, k, p * 2))
        if p > 0: draw_text(c, i["t"], cx + r + 30, yy, w - 90 - nx, rh, th["body"], ps, th["ink"], th["ink"], reveal=p, lead=1.1)


def vs(c, s, t, at, theme, W, H, T):
    """Two switches. The side that has not been named yet is there, but unlit."""
    th = THEMES[theme]
    for k, side in enumerate(("left", "right")):
        d = s[side]; a0 = at(d.get("at", 0)); p = prog(t, a0, .4) if a0 > 0 else 1; x = 60 + k * 915; w = 885; surface(c, "raised", x, 60, w, 880, 48, theme)
        n, e = pick(d["wojak"], at, t); portrait(c, n, theme, x + 44, 104, 380, 400, t, max(e, a0), flip=k == 1, r=40, fill=.92); surface(c, "inset", x + 460, 214, 381, 180, 90, theme)
        if k: surface(c, "silver", x + 470, 224, 361, 160, 80, theme, p * 1.5, .8)
        draw_text(c, d["title"], x + 480, 214, 341, 180, th["head"], 80, th["deep"] if k else th["ink"], align="center", alpha=p); m = max(len(d["items"]), 1); ih = min(396 / m, 198); yy = 540 + (396 - ih * m) / 2 - 12
        for i in d["items"]:
            r = prog(t, at(i.get("at", 0)), .4); surface(c, "inset", x + 44, yy, w - 88, ih - 24, min(48, int(ih / 2 - 12)), theme, 1, .7); draw_text(c, i["t"], x + 90, yy, w - 180, ih - 24, th["body"], 58, th["ink"], align="center", reveal=r); yy += ih


def loop(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; ns = s["nodes"]; N = len(ns); cx, cy, rx, ry = W / 2, 500, 640, 340; O = skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry); c.drawOval(O, D.stroke("#ffffff", 3, .10))
    for k in range(N):
        a0 = at(ns[k + 1].get("at", 0)) if k < N - 1 else at(s.get("close", ns[-1].get("at", 0) + .6)); p = prog(t, a0 - .15, .6)
        if p <= 0: continue
        pa = skia.Path(); pa.addArc(O, -90 + 360 * k / N, 360 / N * out_cubic(p)); q = D.stroke(th["mute"], 9); q.setShader(skia.GradientShader.MakeLinear([(cx - rx, cy - ry), (cx + rx, cy + ry)], [rgb(v) for v in th["silver"]])); c.drawPath(pa, q)
    if "wojak" in s: n, e = pick(s["wojak"], at, t); portrait(c, n, theme, cx - 210, cy - 210, 420, 420, t, e, r=210)
    for k, n in enumerate(ns):
        p = prog(t, at(n.get("at", 0)), .4)
        if p <= 0: continue
        x, y = cx + rx * math.cos(-math.pi / 2 + 2 * math.pi * k / N), cy + ry * math.sin(-math.pi / 2 + 2 * math.pi * k / N); sz, lay = fit(n["t"], th["body"], 420, 140, 50); w = max(m for _, m in lay) + 90; h = len(lay) * sz * 1.22 + 60
        surface(c, "raised", x - w / 2, y - h / 2, w, h, min(48, int(h / 2)), theme, p * 2); draw_text(c, n["t"], x - w / 2 + 42, y - h / 2 + 28, w - 82, h - 56, th["body"], sz, th["ink"], th["ink"], align="center", alpha=p)


def chapter(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; box, (x, y, w, h) = RIGHT; surface(c, "raised", x, y, w, h, 48, theme); portrait(c, s["wojak"], theme, *box, t, 0, flip=True)
    ring(c, x + 226, y + 226, 150, s.get("_frac", 1) * out_cubic(prog(t, .1, .9)), theme, 20, accent=True); draw_text(c, str(s.get("n", "")), x + 126, y + 146, 200, 160, th["head"], 120, "silver", align="center")
    draw_text(c, s["title"], x + 76, y + 420, w - 150, 390, th["head"], 140, "silver", reveal=prog(t, .1, .45), valign="bottom", lead=1.08)


def crowd(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; a1 = at(s.get("at", .5)); names = s.get("extras") or ["neutral_npc", "listening_attentive", "mirror_doubt", "minimalist_frugal_happy"]; q = out_cubic(prog(t, a1, .5))
    for r in range(3):
        for k in range(7):
            x, y = 150 + k * 270, 170 + r * 220
            if (k, r) == (3, 1): continue
            c.saveLayerAlpha(skia.Rect.MakeXYWH(x - 130, y - 130, 260, 260), int(255 * (1 - (1 if k == 3 else .7) * q))); portrait(c, names[(k * 3 + r) % 4], theme, x - 90, y - 90, 180, 180, t + k, 0, r=90); c.restore()
    R_ = 90 + 85 * q; n, e = pick(s["wojak"], at, t); portrait(c, n, theme, W / 2 - R_, 390 - R_, 2 * R_, 2 * R_, t, e, r=int(R_))
    surface(c, "raised", 200, 730, W - 400, 210, 60, theme); draw_text(c, s["text"], 260, 730, W - 520, 210, th["head"], 78, "silver", th["accent"], "center", reveal=prog(t, at(s.get("text_at", 0)), .6), lead=1.14)


def quote(c, s, t, at, theme, W, H, T):
    """One thought, full width, over the voice that is saying it."""
    th = THEMES[theme]; parts = s["lines"]; hs = []; dy = 0
    if s.get("code"): dy = (PLATE + 24) / 2; plate(c, s, t, at, theme, 60, 60, W - 120, T)
    surface(c, "raised", 60, 60 + 2 * dy, W - 120, 880 - 2 * dy, 48, theme)
    for l in parts: sz, lay = fit(l["t"], th["head"], W - 360, 420, int(l.get("size", 118) * 1.12), lead=1.12); hs.append((sz, len(lay) * sz * 1.12))
    arr = [out_cubic(prog(t, at(l.get("at", 0)) - .12, .45)) for l in parts]; arr[0] = max(arr[0], .001); vis = sum((h + 44) * a for (_, h), a in zip(hs, arr)); q = arr[0]; wave(c, W / 2 - 560, 410 + dy + (375 - dy) * q, 1120, 180 - 90 * q, T, theme, 72, .85 - .35 * q)
    y = 455 + dy - (vis - 44) / 2; lit = [n for n, l in enumerate(parts) if "*" in l["t"]]
    for n, (l, (sz, h)) in enumerate(zip(parts, hs)): after = [v for v in lit if v > n]; draw_text(c, l["t"], 180, y, W - 360, h + 2, th["head"], sz, "silver", mix(th["accent"], th["ink"], arr[after[0]] if after else 0), "center", reveal=prog(t, at(l.get("at", 0)), l.get("dur", .6)), lead=1.12); y += h + 44


def curve(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; surface(c, "raised", 60, 60, W - 120, 880, 48, theme); draw_text(c, s["title"], 140, 88, W - 280, 110, th["head"], 72, "silver", reveal=prog(t, 0, .4)); surface(c, "inset", 180, 214, W - 320, 624, 44, theme)
    x0, y0, w, h = 236, 790, W - 440, 500; draw_text(c, s["x"], x0, 850, w, 66, th["body"], 40, th["mute"], align="center"); c.save(); c.translate(124, 526); c.rotate(-90); draw_text(c, s["y"], -250, -30, 500, 60, th["body"], 40, th["mute"], align="center"); c.restore()
    P = s["points"]; p = out_cubic(prog(t, at(s.get("at", 0)), s.get("dur", 2.0))); pa = skia.Path(); pts = [(x0 + q[0] * w, y0 - q[1] * h) for q in P]; pa.moveTo(*pts[0])
    for g in range(0, 5): c.drawLine(x0, y0 - h * g / 4, x0 + w, y0 - h * g / 4, paint("#ffffff", .10, StrokeWidth=2))
    for i in range(1, len(pts)): (ax, ay), (bx, by) = pts[i - 1], pts[i]; m = (ax + bx) / 2; pa.cubicTo(m, ay, m, by, bx, by)
    q = D.stroke(th["ink"], 14); q.setShader(skia.GradientShader.MakeLinear([(x0, y0), (x0 + w, y0 - h)], [rgb(v) for v in reversed(th["silver"])])); c.save(); c.clipRect(skia.Rect.MakeXYWH(x0 - 20, 0, (w + 40) * p, H)); c.drawPath(pa, D.stroke("#ffffff", 34, .06)); c.drawPath(pa, q); c.restore()
    for l in s.get("labels", []):
        r = prog(t, at(l.get("at", 0)), .4)
        if r <= 0: continue
        x, y = x0 + l["x"] * w, y0 - l["y"] * h; surface(c, "silver", x - 17, y - 17, 34, 34, 17, theme, r, .5); sz, lay = fit(l["t"], th["body"], 420, 150, 46); H2 = len(lay) * sz * 1.22 + 40; W2 = max(m for _, m in lay) + 64
        bx = max(x0 - 10, min(W - W2 - 170, (x - W2 + 60 if l.get("up", True) else x - 60) + l.get("dx", 0))); by = y - H2 - 36 if l.get("up", True) else y + 38; by = min(max(by, 226), y0 - H2 + 26); surface(c, "raised", bx, by, W2, H2, 30, theme, r * 1.5, .7); draw_text(c, l["t"], bx + 32, by + 19, W2 - 60, H2 - 36, th["body"], sz, th["ink"], align="center", alpha=r)


def meter(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; art(c, s, at, t, theme); x, y, w, h = R; surface(c, "raised", x, y, w, h, 48, theme); v = s["steps"][0]["v"]; cap = s["steps"][0].get("t", "")
    for st in s["steps"][1:]: a = at(st["at"]); v += (st["v"] - v) * out_cubic(prog(t, a, .8)); cap = st.get("t", cap) if t >= a else cap
    cx = x + w / 2; draw_text(c, s["label"], x + 80, y + 44, w - 160, 70, th["body"], 46, th["mute"], align="center"); ring(c, cx, y + 390, 260, v, theme, 34, accent=True); draw_text(c, f"{round(v * 100)}%", cx - 170, y + 290, 340, 200, th["head"], 136, "silver", align="center")
    draw_text(c, cap, x + 70, y + 680, w - 140, 150, th["body"], 64, th["ink"], th["ink"], "center", lead=1.18)


def cta(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; art(c, s, at, t, theme); x, y, w, h = R; surface(c, "raised", x, y, w, h, 48, theme); draw_text(c, s["t"], x + 76, y + 90, w - 150, 450, th["head"], 124, "silver", th["accent"], reveal=prog(t, 0, .6), lead=1.1)
    p = prog(t, at(s.get("at", .5)), .4); surface(c, "inset", x + 72, y + 630, w - 144, 176, 88, theme)
    if p > 0: surface(c, "silver", x + 84, y + 642, w - 168, 152, 76, theme, p * 1.5, .7); draw_text(c, s.get("btn", "Subscribe"), x + 84, y + 642, w - 168, 152, th["head"], 72, th["deep"], align="center", alpha=p)


# ---------------- places and objects: for scripts that keep returning to one situation ----------------
def stop(c, s, t, at, theme, W, H, T):
    """Two people on one bench. The bench is the odds: silver is the left one's share, the coin stands on fifty,
    and the accent is only the gap between the two. steps: [{at, v, t}]. With "lines" they talk instead."""
    th = THEMES[theme]; surface(c, "raised", 60, 60, W - 120, 880, 48, theme); talk = s.get("lines"); bx, bw, by, bh = 130, W - 260, 700, 68
    for x in (176, W - 196): surface(c, "raised", x, 190, 20, 530, 10, theme, 1, .4)
    surface(c, "inset", 222, 236, W - 444, 500, 40, theme); code = s.get("code"); code and plate(c, s, t, at, theme, 110, 74, W - 220, T, 156)
    if not code: surface(c, "raised", 110, 92, W - 220, 116, 40, theme, 1, .8); draw_text(c, s["title"], 170, 92, W - 340, 116, th["head"], 70, "silver", th["accent"], "center", reveal=prog(t, at(s.get("title_at", 0)), .4))
    c.save(); c.clipRect(skia.Rect.MakeLTRB(224, 238 if code else 150, W - 224, by + 4))
    for k, side in enumerate(("left", "right")):
        d = s[side]; n, e = pick(d["wojak"], at, t); a0 = at(d.get("at", 0)); m = d.get("move", 99); dx = 120 * out_cubic(prog(t, at(m), 1.1)) * (1 if k else -1) if m < 99 else 0
        D.figure(c, n, theme, (1170 if k else 250) + dx, 230, 500, by - 226, t, max(e, a0), flip=k == 1, fill=.93)
    c.restore(); st = [q for q in s.get("steps", []) if t >= at(q.get("at", 0))]
    surface(c, "raised" if talk else "inset", bx, by, bw, bh, 34, theme)
    if not talk:
        cx, r = W / 2, 138; cy = by - r + 6; odds = [q for q in st if "v" in q]; v = None
        for q in odds: v = q["v"] if v is None else v + (q["v"] - v) * out_cubic(prog(t, at(q["at"]), .9))
        z = bh - 18; x0 = bx + 9; full = bw - 18
        if v is not None:
            on = out_cubic(prog(t, at(odds[0]["at"]), .7)); c.save(); c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, by + 9, full, z), z / 2, z / 2), skia.ClipOp.kIntersect, True)
            c.drawRect(skia.Rect.MakeXYWH(x0, by + 9, full * min(v, 50) / 100 * on, z), silver_paint(theme, by + 9, by + 9 + z)); lo, hi = sorted((v, 50))
            if hi - lo > .05: c.drawRect(skia.Rect.MakeXYWH(x0 + full * lo / 100, by + 9, full * (hi - lo) / 100, z), paint(th["accent"]))
            c.restore()
        a0 = at(s.get("coin", 0)); p = prog(t, a0, .9)
        if p > 0:
            flip = max(.04, abs(math.cos(math.pi * 2 * (1 - out_cubic(p))))); c.save(); c.translate(cx, cy - 70 * math.sin(math.pi * out_cubic(p))); c.scale(flip, 1)
            surface(c, "silver", -r, -r, 2 * r, 2 * r, r, theme, p * 4, .8); c.drawCircle(0, 0, r - 15, D.stroke(th["deep"], 3, .28))
            if v is None: draw_text(c, "?", -r, -r, 2 * r, 2 * r, th["head"], 150, th["deep"], align="center")
            else: draw_text(c, f"{round(v)}", -r, -r + 24, 2 * r, 150, th["head"], 124, th["deep"], align="center"); draw_text(c, "in 100", -r, 28, 2 * r, 60, th["body"], 42, th["deep"], align="center")
            c.restore()
    else:
        cur = [l for l in talk if t >= at(l.get("at", 0))][-1:]
        for l in cur:
            p = prog(t, at(l["at"]), .35); left = l["who"] == "left"; sz, lay = fit(l["t"], th["body"], 420, 330, 56, lead=1.2); w = max(m for _, m in lay) + 84; h = len(lay) * sz * 1.2 + 60; x = 700 if left else 1220 - w; y = 440 - h / 2 + 24 * (1 - out_cubic(p))
            surface(c, "silver" if left else "raised", x, y, w, h, 44, theme, p * 2, .8); draw_text(c, l["t"], x + 42, y + 30, w - 78, h - 58, th["body"], sz, th["deep"] if left else th["ink"], th["deep"] if left else th["accent"], alpha=clamp(p * 2), lead=1.2)
        if not cur: idle(c, 700, 300, 520, 330, T, theme, 1)
    ny = 784 if s.get("source") else 802
    for k, side in enumerate(("left", "right")): d = s[side]; draw_text(c, d.get("name", ""), 1330 if k else 140, ny, 450, 72, th["body"], 44, th["soft"] if k else th["ink"], align="right" if k else "left", alpha=prog(t, at(d.get("at", 0)), .4))
    cap = [q for q in st if q.get("t")][-1:]
    for q in cap: draw_text(c, q["t"], 570, ny, 780, 72, th["head"], 50, th["ink"], th["ink"], "center", reveal=prog(t, at(q.get("at", 0)), .4))
    if s.get("source"): draw_text(c, s["source"], 140, 866, W - 280, 56, th["light"], 34, th["mute"], align="center")


def mug(c, x, y, theme, a=1.0, k=1.0, flip=False):
    th = THEMES[theme]; c.save(); c.translate(x, y); c.scale(-k if flip else k, k); c.drawRoundRect(skia.Rect.MakeXYWH(74, -94, 48, 58), 24, 24, D.stroke(th["mute"], 13, a)); surface(c, "silver", 0, -118, 92, 118, 20, theme, a, .5); c.restore()


# "Kevin", in his own handwriting
NAME = [[(-110, -118), (-114, -88), (-118, -56)], [(-74, -116), (-92, -96), (-114, -86), (-114, -86), (-92, -76), (-68, -56)], [(-60, -74), (-44, -78), (-42, -92), (-56, -90), (-62, -72), (-50, -57), (-32, -62), (-22, -76)],
        [(-20, -92), (-14, -72), (-8, -57), (-8, -57), (0, -74), (8, -92)], [(27, -90), (25, -72), (32, -57)], [(30, -112), (31, -110)], [(51, -90), (50, -58), (50, -58), (58, -78), (72, -88), (78, -74), (82, -58), (100, -62), (122, -78)]]


def prop(c, name, cx, y, k, t, a, theme):
    """Small still lifes in the same black glass and silver, standing on y. a(i) -> 0..1 entrance of piece i."""
    th = THEMES[theme]; c.save(); c.translate(cx, y); c.scale(k, k)
    if name in ("neat", "messy"):
        surface(c, "raised", -330, -150, 660, 34, 14, theme); c.drawLine(-318, -149, 318, -149, D.stroke(th["mute"], 3, .8))
        for x in (-290, 262): surface(c, "raised", x, -116, 28, 116, 10, theme, 1, .5)
        surface(c, "raised", -96, -290, 206, 136, 16, theme, 1, .6); surface(c, "inset", -84, -278, 182, 110, 8, theme, 1, .4); surface(c, "raised", -120, -162, 254, 14, 7, theme, 1, .4)
        if name == "neat": mug(c, 196, -150, theme, .9, .72)
        else:
            for i, (px, py, r) in enumerate(((-236, -168, -5), (-226, -188, 4), (-240, -207, -9))): c.save(); c.translate(px, py); c.rotate(r); surface(c, "raised", -74, -10, 148, 20, 5, theme, 1, .4); c.restore()
            for i, (mx, my, f, q) in enumerate(((168, -150, 0, .8), (-236, -219, 1, .66), (262, -150, 0, .62), (-20, -290, 0, .66))):
                p = a(i)
                if p > 0: mug(c, mx, my - 40 * (1 - out_cubic(p)), theme, clamp(p * 2), q, f)
            p = a(4)
            if p > 0:   # the mug with its own weather
                c.save(); c.translate(204 + 5 * math.sin(t * 1.3), -330); pa = skia.Path()
                for x, yy, r in ((-52, 0, 28), (-16, -20, 38), (30, -8, 33), (58, 6, 22)): pa.addCircle(x, yy, r)
                pa.addRoundRect(skia.Rect.MakeXYWH(-78, -4, 158, 32), 16, 16); pa = skia.Simplify(pa) or pa; q = silver_paint(theme, -58, 30); q.setAlphaf(clamp(p * 1.5)); c.drawPath(pa, q)
                for i in range(4): d = (t * .9 + i * .29) % 1; c.drawLine(-46 + i * 30, 40 + d * 22, -50 + i * 30, 54 + d * 22, D.stroke(th["soft"], 5, clamp(p) * math.sin(math.pi * d)))
                c.restore()
    elif name == "numbers":
        surface(c, "raised", -120, -310, 240, 310, 34, theme); surface(c, "inset", -94, -284, 188, 70, 16, theme, 1, .5); draw_text(c, "7 + 5", -84, -284, 166, 70, th["head"], 42, th["ink"], align="right")
        for i in range(9): surface(c, "silver" if i == 8 else "inset", -94 + i % 3 * 68, -194 + i // 3 * 60, 52, 44, 14, theme, 1, .35)
    elif name == "words":
        surface(c, "raised", -200, -310, 270, 150, 44, theme); [c.drawLine(-160, -258 + i * 44, 20 - i * 60, -258 + i * 44, D.stroke(th["mute"], 12)) for i in range(2)]
        surface(c, "silver", -70, -140, 270, 140, 44, theme); [c.drawLine(-30, -92 + i * 44, 150 - i * 50, -92 + i * 44, D.stroke(th["deep"], 12, .8)) for i in range(2)]
    elif name == "bulb":
        c.drawCircle(0, -200, 104, D.stroke(th["ink"], 10)); surface(c, "raised", -44, -92, 88, 26, 12, theme, 1, .4); surface(c, "raised", -36, -58, 72, 24, 12, theme, 1, .4); pa = skia.Path(); pa.moveTo(-34, -190); pa.lineTo(-14, -222); pa.lineTo(14, -180); pa.lineTo(34, -212); c.drawPath(pa, D.stroke(th["soft"], 8)); c.drawLine(0, -178, 0, -106, D.stroke(th["soft"], 8))
    elif name == "smile":
        c.drawCircle(0, -166, 118, D.stroke(th["ink"], 10))
        for x in (-44, 44): c.drawCircle(x, -196, 12, paint(th["ink"]))
        pa = skia.Path(); pa.addArc(skia.Rect.MakeXYWH(-64, -204, 128, 108), 20, 140); c.drawPath(pa, D.stroke(th["ink"], 10))
    elif name == "dish":   # Dan's dish, on the chair, where it lives now
        wood = lambda x, y, w, h: c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), 9, 9, silver_paint(theme, y - 500, y + h + 60))   # noqa: E731
        c.saveLayerAlpha(skia.Rect.MakeXYWH(-220, -400, 440, 410), 105)
        for x in (-132, 110): wood(x, -372, 22, 262); wood(x, -104, 22, 104)
        for yy in (-364, -312): wood(-132, yy, 264, 26)
        wood(-176, -128, 352, 30); c.restore()
        for x in (-160, 116): surface(c, "silver", x, -196, 44, 20, 10, theme, 1, .4)
        surface(c, "silver", -130, -210, 260, 80, 20, theme, 1, .6); c.drawLine(-104, -168, 104, -168, D.stroke(th["deep"], 4, .35))
    elif name == "contract":   # piece 0: the name at the bottom, blacked out until somebody looks
        p = a(0); c.scale(.9, .9); surface(c, "silver", -168, -420, 336, 420, 12, theme, 1, .7); draw_text(c, "contract", -136, -406, 272, 60, th["head"], 40, th["deep"])
        for i, w in enumerate((262, 236, 254, 180)): c.drawLine(-134, -322 + i * 38, -134 + w, -322 + i * 38, D.stroke(th["deep"], 9, .26))
        c.drawLine(-134, -44, 134, -44, D.stroke(th["deep"], 4, .6))
        if p < 1: c.drawRoundRect(skia.Rect.MakeXYWH(-126 + 250 * p, -106, 250 * (1 - p), 50), 6, 6, paint(th["deep"]))
        if p > 0:
            c.save(); c.clipRect(skia.Rect.MakeXYWH(-140, -150, 14 + 250 * p, 140)); q = D.stroke(th["deep"], 7)
            for l in NAME: c.drawPath(cast.curve(l), q)
            c.restore()
    elif name == "toaster":   # the only fire in the video
        surface(c, "raised", 168, -150, 34, 62, 10, theme, 1, .4)
        for i, (x, k2) in enumerate(((-70, .82), (4, 1.12), (74, .74))):
            h = 150 * k2 * (1 + .07 * math.sin(t * 7 + i * 2)); s_ = 7 * math.sin(t * 4 + i); f = skia.Path(); f.moveTo(x - 42 * k2, -214); f.cubicTo(x - 62 * k2, -214 - h * .5, x - 6 + s_, -214 - h * .55, x + s_, -214 - h); f.cubicTo(x + 16 + s_, -214 - h * .6, x + 66 * k2, -214 - h * .45, x + 42 * k2, -214); f.close(); q = paint(th["accent"]); q.setShader(skia.GradientShader.MakeLinear([(0, -214 - h), (0, -200)], [rgb(th["accent"]), rgb(mix(th["accent"], "#000000", .38))])); c.drawPath(f, q)
        surface(c, "silver", -172, -226, 344, 206, 54, theme); c.drawRoundRect(skia.Rect.MakeXYWH(-122, -222, 244, 14), 7, 7, paint(th["deep"], .85)); c.drawLine(-120, -64, 120, -64, D.stroke(th["deep"], 4, .25))
        for x in (-130, 82): surface(c, "raised", x, -22, 48, 22, 8, theme, 1, .4)
    elif name == "hats":   # somebody else's parcel
        for i, (x, yy, r) in enumerate(((-150, -196, -16), (-92, -214, -9), (-32, -224, -3), (32, -224, 4), (92, -214, 10), (150, -196, 17), (-172, -150, -24), (-112, -164, -13), (-40, -172, -5), (38, -172, 5), (110, -164, 14), (170, -150, 24))):
            p = clamp(a(0) * 12 - i) if a(0) < 1 else 1
            if p > 0: c.save(); c.translate(x, yy + 60 + 50 * (1 - out_cubic(p))); c.rotate(r + 9); c.scale(.56, .56); D.wear(c, "hat", (0, 0)); c.restore()
        surface(c, "raised", -236, -158, 472, 158, 16, theme, 1, .7); surface(c, "silver", -150, -122, 300, 84, 12, theme, 1, .4); draw_text(c, "Kevin, no. 6", -144, -122, 288, 84, th["head"], 42, th["deep"], align="center")
    c.restore()


def chair(c, x, y, k, theme, a=1.0):
    """An empty one."""
    c.save(); c.translate(x, y); c.scale(k, k); c.saveLayerAlpha(skia.Rect.MakeXYWH(-160, -400, 320, 410), int(255 * a)); q = silver_paint(theme, -520, 60)
    for px, py, w, h in ((-120, -372, 24, 372), (96, -372, 24, 372), (-120, -364, 240, 34), (-120, -300, 240, 34), (-138, -176, 276, 38), (-88, -140, 18, 104), (70, -140, 18, 104)): c.drawRoundRect(skia.Rect.MakeXYWH(px, py, w, h), 9, 9, q)
    c.restore(); c.restore()


def bowl(c, x, y, k, theme, a=1.0):
    """Crisps, untouched."""
    if a <= 0: return
    c.save(); c.translate(x, y - 24 * (1 - out_cubic(a))); c.scale(k, k)
    for i, (px, py, r) in enumerate(((-58, -84, -20), (-22, -98, 14), (20, -100, -10), (58, -86, 22), (0, -84, 4))): c.save(); c.translate(px, py); c.rotate(r); c.drawOval(skia.Rect.MakeXYWH(-34, -17, 68, 34), paint(("#d8d8d8", "#a8a8a8")[i % 2], a)); c.restore()
    p = skia.Path(); p.moveTo(-98, -80); p.lineTo(98, -80); p.cubicTo(90, -20, 56, 0, 34, 0); p.lineTo(-34, 0); p.cubicTo(-56, 0, -90, -20, -98, -80); p.close(); q = silver_paint(theme, -90, 40); q.setAlphaf(a); c.drawPath(p, q); c.restore()


def props(c, s, t, at, theme, W, H, T):
    """Objects instead of a face. One item fills the frame; two are compared. steps swap the line underneath.
    An item with "wojak" instead of "prop" is a person (or a dog), and its label becomes a name tag."""
    th = THEMES[theme]; surface(c, "raised", 60, 60, W - 120, 880, 48, theme); it = s["items"]; n = len(it); cite = s.get("cite"); draw_text(c, s["title"], 140, 86, W - 280, 110, th["head"], 78, "silver", th["accent"], "center", reveal=prog(t, 0, .4))
    top, bot = 216, 700 if cite else 760; w = (W - 280 - 40 * (n - 1)) / n
    for k, i in enumerate(it):
        x = 140 + k * (w + 40); a0 = at(i.get("at", 0)); p = prog(t, a0, .4) if a0 > 0 else 1; lab = i.get("t"); surface(c, "inset", x, top, w, bot - top, 48, theme)
        ats = i.get("pieces"); a = lambda j: prog(t, at(ats[j]), .3) if ats else p   # noqa: B023
        layer = p < 1
        if i.get("set") == "room":   # twelve chairs, four bowls and whoever is left; pieces: when the chairs and the bowls are mentioned
            cx = x + w / 2; u, v = (a(0), a(1)) if ats else (1, 1)
            for j in range(12): r = j % 3; sd = 1 if j // 3 % 2 else -1; back = j < 6; q = clamp(u * 12 - j) if u < 1 else 1; chair(c, cx + sd * (330 + r * 178 + (0 if back else 40)), top + (330 if back else 500), .52 if back else .62, theme, q * (.42 if back else .85))
        if "wojak" in i:
            m, e = pick(i["wojak"], at, t); c.save(); c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 2, top + 2, w - 4, bot - top - 4), 46, 46), skia.ClipOp.kIntersect, True); D.figure(c, m, theme, x + 60, top, w - 120, bot - top, t, max(e, a0), flip=bool(i.get("flip")), fill=.95); c.restore()
            if i.get("set") == "room": surface(c, "raised", cx - 240, bot - 76, 480, 46, 18, theme); [bowl(c, cx - 171 + 114 * j, bot - 74, .52, theme, clamp(v * 4 - j) if v < 1 else 1) for j in range(4)]
            if lab and p > 0: tag(c, lab, x + 28, top + 26, theme)
            continue
        if layer: c.saveLayerAlpha(skia.Rect.MakeXYWH(x, top, w, bot - top), int(255 * (.25 + .75 * p)))
        prop(c, i["prop"], x + w / 2, bot - (118 if lab else 44), ((.84 if i["prop"] in ("neat", "messy") else 1.0) if lab else 1.24), t, a, theme)
        if layer: c.restore()
        if lab: draw_text(c, lab, x + 40, bot - 100, w - 80, 84, th["head"], 58, th["ink"], th["ink"], "center", reveal=prog(t, at(i.get("t_at", i.get("at", 0))), .4))
    cur = [q for q in s["steps"] if t >= at(q.get("at", 0))][-1:]; yy = bot + 24; hh = 110 if cite else 130; surface(c, "inset", 140, yy, W - 280, hh, 55, theme, 1, .8)
    if not cur: wave(c, W / 2 - 300, yy + 24, 600, hh - 48, T, theme, 48, .7)
    for q in cur: draw_text(c, q["t"], 200, yy, W - 400, hh, th["body"], 58, th["soft"], th["ink"], "center", reveal=prog(t, at(q.get("at", 0)), .4))
    if cite: draw_text(c, cite, 140, 858, W - 280, 60, th["light"], 34, th["mute"], align="center")


def ride(c, s, t, at, theme, W, H, T):
    """A bus, seen from the inside. stops: [{at, leave, t, side}] halt the street; riders: [{wojak, x, on, off}] board from the left and leave by
    the right; bell: when a nose reaches the button; outside: who is on the pavement at the end; lines: speech; steps: the line underneath."""
    th = THEMES[theme]; surface(c, "raised", 60, 60, W - 120, 880, 48, theme); X0, Y0, X1, Y1 = 150, 236, W - 150, 700; by, R_ = 700, 1.3; bell = at(s["bell"]) if "bell" in s else 1e9
    stops = [(at(q["at"]) if q["at"] > 0 else -9, at(q["leave"]) if q.get("leave", 99) < 99 else 1e9, q["t"]) for q in s["stops"]]
    def gone(u):   # seconds of travel so far, braking and pulling away
        lost = 0
        for a, b, _ in stops:
            if u > a - R_: lost += (u - a + R_) ** 2 / (2 * R_) if u < a else R_ / 2 + min(u, b) - a
            if u > b: z = min(u - b, R_); lost += z - z * z / (2 * R_)
        return u - lost
    pos = gone(t) * 520; move = clamp((gone(t + .02) - gone(t - .02)) / .04); shake = math.sin(t * 17) * 1.6 * move
    surface(c, "inset", X0, Y0, X1 - X0, Y1 - Y0 + 30, 40, theme); c.save(); c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(X0 + 3, Y0 + 3, X1 - 3, by + 6), 38, 38), skia.ClipOp.kIntersect, True)
    # the street: far roofs, near lamp posts, and the two places that matter
    for i in range(int(pos * .35 // 210) - 1, int(pos * .35 // 210) + 11):
        x = i * 210 - pos * .35 + X0; h = 130 + 70 * abs(math.sin(i * 2.3)); q = skia.Path(); q.moveTo(x, by); q.lineTo(x, by - h); q.lineTo(x + 95, by - h - 52); q.lineTo(x + 190, by - h); q.lineTo(x + 190, by); q.close(); c.drawPath(q, paint("#141414"))
        for j in range(2): c.drawRoundRect(skia.Rect.MakeXYWH(x + 38 + j * 74, by - h + 26, 38, 48), 5, 5, paint("#5a5a5a" if (i * 3 + j) % 4 == 0 else "#202020"))
    for i in range(int(pos // 640) - 1, int(pos // 640) + 4): x = i * 640 - pos + X0 + 560; c.drawLine(x, by, x, 330, D.stroke("#303030", 10)); c.drawLine(x, 330, x + 54, 320, D.stroke("#303030", 9)); c.drawLine(x + 40, 330, x + 84, 326, D.stroke("#c8c8c8", 9))
    for a, b, name in stops:
        x = 1010 + gone(a if a > 0 else 0) * 520 - pos
        if -700 < x < W + 100:
            glass = "garden" in name; c.drawRoundRect(skia.Rect.MakeXYWH(x, 400, 500, 320), 8, 8, paint("#1c1c1c")); roof = skia.Path(); roof.moveTo(x - 24, 402); roof.lineTo(x + 250, 268); roof.lineTo(x + 524, 402); roof.close(); c.drawPath(roof, paint("#242424"))
            if glass:
                for j in range(1, 6): c.drawLine(x + j * 83, 402, x + j * 83, by, D.stroke("#4a4a4a", 4)); c.drawLine(x + j * 83, 402, x + 250, 268, D.stroke("#4a4a4a", 3))
                for j in range(6): c.drawPath(cast.union(*(cast.lock((x + 42 + j * 83, by), (x + 42 + j * 83 + d, by - 130 - 24 * (j % 3)), 13, d / 6) for d in (-30, 0, 30))), paint("#3c3c3c"))
            else: [c.drawRoundRect(skia.Rect.MakeXYWH(x + 36 + j * 112, 520, 76, 100), 6, 6, paint("#565656" if j % 3 else "#2c2c2c")) for j in range(4)]
            surface(c, "raised", x + 50, 416, 400, 78, 16, theme, 1, .5); draw_text(c, name, x + 62, 416, 376, 78, th["body"], 46, th["ink"], align="center")
    if s.get("outside"):
        o = s["outside"]; n, e = pick(o["wojak"], at, t); a0 = at(o["at"])
        if t > a0: D.figure(c, n, theme, o.get("x", 1090), 330, 380, 380, t, a0, fill=.95)
    c.drawRect(skia.Rect.MakeLTRB(X0, Y0, X1, by), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(X0, Y0), (X0 + 900, by)], [skia.ColorSetARGB(16, 255, 255, 255), skia.ColorSetARGB(0, 255, 255, 255)])))
    # doors at both ends: open whenever the bus is standing
    op = max([out_cubic(prog(t, a + .1, .5)) * (1 - prog(t, b - .6, .5)) for a, b, _ in stops] + [0])
    for x in (X0 + 8, X1 - 268):
        c.save(); c.clipRect(skia.Rect.MakeXYWH(x, Y0, 260, by - Y0)); c.drawRect(skia.Rect.MakeXYWH(x, Y0, 260, by - Y0), paint("#ffffff", .07 * op))
        for sd in (-1, 1): lx = x + 130 + (sd - 1) * 65 + sd * 104 * op; c.drawRoundRect(skia.Rect.MakeXYWH(lx + 5, Y0 + 20, 120, by - Y0 - 10), 14, 14, D.stroke("#5c5c5c", 9))
        c.restore()
    for x in (X0 + 268, X1 - 290): surface(c, "raised", x, Y0 - 6, 22, by - Y0 + 12, 8, theme, 1, .4)
    # the bell, on its pole
    nx, ny = cast.GOAT_NOSE; fw = 495; seat = s.get("seat", 560); px, py = seat + 2 + fw * nx, by + 5 - 441 * (1 - ny); hit = prog(t, bell, .12)
    if "bell" in s:
        surface(c, "silver", px + 26, Y0 - 4, 18, by - Y0 + 8, 9, theme, 1, .4); surface(c, "raised", px - 4, py - 56, 78, 112, 20, theme, 1, .5); c.drawCircle(px + 35, py, 24, paint(mix("#7a7a7a", "#ffffff", hit)))
        w = prog(t, bell, .7)
        if 0 < w < 1: [c.drawCircle(px + 35, py, 30 + 60 * clamp(w - j * .2), D.stroke("#ffffff", 4, .6 * (1 - w))) for j in range(2)]
    for r in s["riders"]:
        n, e = pick(r["wojak"], at, t); dx = dy = 0
        if "on" in r: q = prog(t, at(r["on"]), 1.7); k = q * q * (3 - 2 * q); dx -= (r["x"] + 420) * (1 - k); dy -= 13 * abs(math.sin(q * math.pi * 5)) * (0 < q < 1)
        if "off" in r: q = prog(t, at(r["off"]), r.get("dur", 1.8)); k = q * q * (3 - 2 * q); dx += (W - r["x"] - 60) * k; dy -= 13 * abs(math.sin(q * math.pi * 5)) * (0 < q < 1)
        if "off" in r and q >= 1 or "on" in r and t < at(r["on"]): continue
        D.figure(c, n, theme, r["x"] + dx, 226 + dy + shake, 500, by - 226, t, -1, fill=.93, flip=bool(r.get("flip")))
    c.restore(); surface(c, "raised", 130, by, W - 260, 68, 34, theme)
    # the sign over it all is the only thing that lights up
    surface(c, "raised", 110, 92, W - 220, 116, 40, theme, 1, .8); lit = t >= bell and t < at(s.get("unlit", 99)) if s.get("unlit", 99) < 99 else t >= bell
    draw_text(c, "*stopping*" if lit else s["title"], 170, 92, W - 340, 116, th["head"], 70, "silver", th["accent"], "center")
    for l in [q for q in s.get("lines", []) if t >= at(q["at"])][-1:]:
        p = prog(t, at(l["at"]), .35); sz, lay = fit(l["t"], th["body"], 560, 200, 64, lead=1.2); w = max(m for _, m in lay) + 96; h = len(lay) * sz * 1.2 + 64; x = l.get("x", 520); y = l.get("y", 330) + 24 * (1 - out_cubic(p)); surface(c, "raised", x, y, w, h, 44, theme, p * 2, .8); draw_text(c, l["t"], x + 48, y + 32, w - 90, h - 62, th["body"], sz, th["ink"], th["ink"], alpha=clamp(p * 2), lead=1.2)
    for q in [q for q in s.get("steps", []) if t >= at(q.get("at", 0))][-1:]: draw_text(c, q["t"], 200, 790, W - 400, 116, th["body"], 58, th["ink"], th["ink"], "center", reveal=prog(t, at(q.get("at", 0)), .4))


# ---------------- card format: the video as a media player ----------------
def player(c, x, y, w, h, T, total, theme, vert=False):
    """Pause button, live waveform, elapsed time and a scrubber that is the real progress bar."""
    th = THEMES[theme]; surface(c, "raised", x, y, w, h, 48, theme); r = h * .31; cx, cy = x + h * .54, y + h / 2; surface(c, "silver", cx - r, cy - r, 2 * r, 2 * r, int(r), theme, depth=.6)
    for k in (-1, 1): c.drawRoundRect(skia.Rect.MakeXYWH(cx + k * r * .27 - r * .115, cy - r * .36, r * .23, r * .72), 5, 5, paint(th["deep"]))
    x1 = x + h * 1.06; x2 = x + w - 156; wave(c, x1, y + h * .15, x2 - x1, h * .42, T, theme, 40 if vert else 48); track(c, x1, y + h * .75, x2 - x1, T / total, theme)
    draw_text(c, f"{int(T // 60)}:{int(T % 60):02d}", x2 + 26, y, 126, h, th["body"], 44, th["soft"])


def words(c, title, body, x, y, w, h, tsize, bsize, t, theme, valign):
    """Track title with its line under it, set as one left-aligned block."""
    th = THEMES[theme]; ts, tl = fit(title, th["head"], w, h * .45, D.snug(title, th["head"], w, tsize), lead=1.08); ht = len(tl) * ts * 1.08; gap = tsize * .30; bs, bl = fit(body, th["body"], w, h - ht - gap, bsize, lead=1.28); hb = len(bl) * bs * 1.28
    y += (h - ht - gap - hb) * {"top": 0, "middle": .5, "bottom": 1}[valign]; draw_text(c, title, x, y, w + 4, ht + 2, th["head"], ts, "silver", th["accent"], valign="top", reveal=prog(t, -.05, .3), lead=1.08)
    draw_text(c, body, x, y + ht + gap, w + 4, hb + 2, th["body"], bs, th["soft"], th["ink"], valign="top", reveal=prog(t, .15, .8), lead=1.28)


def card(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; total = s["_total"]; i, n = s.get("_i", 1), s.get("_n", 1)
    if H > W:
        portrait(c, s["wojak"], theme, 60, 130, W - 120, 740, t, 0, r=64); surface(c, "raised", 60, 900, W - 120, 510, 64, theme)
        words(c, s["title"], s["body"], 124, 950, W - 270, 410, 100, 66, t, theme, "middle"); player(c, 60, 1440, W - 120, 160, T, total, theme, True); return
    portrait(c, s["wojak"], theme, 60, 60, 760, 960, t, 0); x, y, w = 850, 60, 1010; surface(c, "raised", x, y, w, 770, 48, theme)
    ring(c, x + 128, y + 124, 58, (i - 1 + clamp(t / .5)) / n, theme, 9); draw_text(c, str(i), x + 78, y + 74, 100, 100, th["head"], 44, th["ink"], align="center"); draw_text(c, f"of {n}", x + 208, y + 74, 300, 100, th["body"], 40, th["mute"])
    words(c, s["title"], s["body"], x + 76, y + 214, w - 140, 490, 112, 74, t, theme, "bottom"); player(c, x, 860, w, 160, T, total, theme)


def opener(c, s, t, at, theme, W, H, T):
    th = THEMES[theme]; total = s["_total"]
    if H > W:
        portrait(c, s["wojak"], theme, 60, 130, W - 120, 740, t, -.2, r=64); surface(c, "raised", 60, 900, W - 120, 510, 64, theme); draw_text(c, s["title"], 124, 950, W - 250, 410, th["head"], 126, "silver", th["accent"], lead=1.08); player(c, 60, 1440, W - 120, 160, T, total, theme, True); return
    portrait(c, s["wojak"], theme, 60, 60, 760, 960, t, -.2); surface(c, "raised", 850, 60, 1010, 770, 48, theme); draw_text(c, s["title"], 930, 100, 860, 690, th["head"], 176, "silver", th["accent"], lead=1.08); player(c, 850, 860, 1010, 160, T, total, theme)


def clip(c, s, t, at, theme, W, H, T):
    """One spoken line of a vertical Short: whoever is talking, and the words arriving with the voice."""
    th = THEMES[theme]; total = s["_total"]; first = s.get("_first")
    portrait(c, s["wojak"], theme, 60, 130, W - 120, 740, t, -1, r=64)
    if s.get("who"): tag(c, s["who"], 100, 170, theme)
    surface(c, "raised", 60, 900, W - 120, 510, 64, theme)
    draw_text(c, s["t"], 124, 950, W - 250, 410, th["head"], 104, "silver", th["accent"], lead=1.12, reveal=1 if first else prog(t, 0, max(.4, s["_dur"] * .72)))
    player(c, 60, 1440, W - 120, 160, T, total, theme, True)


SCENES = dict(clip=clip, say=say, duo=duo, chat=chat, stat=stat, bars=bars, study=study, list=list_, vs=vs, loop=loop, chapter=chapter, crowd=crowd, quote=quote, curve=curve, meter=meter, cta=cta, card=card, opener=opener, stop=stop, props=props, ride=ride)


def footer(c, theme, W, H, T, total, label):
    """Narrated videos: chapter label, scrubber, voice waveform."""
    th = THEMES[theme]; y = 1008; pos, name = label.split("   ") if "   " in label else ("", label); lx = 64
    if pos: draw_text(c, pos, 64, y - 40, 300, 80, th["body"], 36, th["mute"]); lx += D.layout(pos, th["body"], 36, 900)[0][1] + 28
    draw_text(c, name, lx, y - 40, 800 - lx, 80, th["body"], 36, th["ink"]); track(c, 830, y, W - 830 - 400, T / total, theme); wave(c, W - 350, y - 28, 290, 56, T, theme, 28)


def events(s, at):
    """Visual change points (sec, sfx). Drives sound effects and the 'is it static?' QA check."""
    ev = []; ty = s["type"]; ev.append((0.0, {"chapter": "whoosh", "stat": "riser", "study": "paper", "opener": "thud"}.get(ty, "swish")))
    def add(o, key=None):
        if isinstance(o, dict):
            if "at" in o and isinstance(o["at"], (int, float)) and o["at"] > 0: ev.append((at(o["at"]), {"check": "ding", "x": "buzz"}.get(o.get("mark"), "msg" if ty == "chat" else "pop")))
            for k, v in o.items(): add(v, k)
        elif isinstance(o, list):
            if key == "wojak" and o and isinstance(o[0], list): ev.extend((at(a), "swap") for _, a in o if a > 0)
            else:
                for v in o: add(v, key)
    add({k: v for k, v in s.items() if k != "at"})
    if ty in ("stat", "curve", "cta", "crowd") and s.get("at"): ev.append((at(s["at"]), "ding" if ty != "crowd" else "pop"))
    return sorted(set(ev))
