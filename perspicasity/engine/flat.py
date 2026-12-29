"""Black glass to felt tip: the staged rooms, props and objects of the other look, redrawn flat for "classic".

stage.py, scenes.py, shorts.py and grid.py are loaded a second time here, privately, with their brushes swapped: every
surface becomes a white (or flat coloured) shape with a black outline, every grey line a black one, every light and
gradient nothing at all. The originals are never touched, so the black look cannot change by accident.
"""
import importlib.util
import types
from pathlib import Path

import skia as SK

from . import cast as CAST
from . import draw as D
from .doodles import FONT, INK

CLEAR = 0


class Grad:
    """Stands in for a gradient: we only want to know roughly what colour it was, and whether it was light."""
    def __init__(self, cols): self.c = [q if isinstance(q, int) else SK.Color(q) for q in cols]; self.light = any(SK.ColorGetA(q) < 255 for q in self.c)


def lum(q): return (SK.ColorGetR(q) + SK.ColorGetG(q) + SK.ColorGetB(q)) / 765


class Paint(SK.Paint):
    def __init__(self, *a, **k): g = k.pop("Shader", None); k.pop("Dither", None); super().__init__(*a, **k); self.g = g if isinstance(g, Grad) else None
    def setShader(self, g): self.g = g if isinstance(g, Grad) else None


def coloured(q): return SK.ColorGetR(q) != SK.ColorGetB(q)
def flat(q): h = f"#{SK.ColorGetR(q):02x}{SK.ColorGetG(q):02x}{SK.ColorGetB(q):02x}"; return "#e8000d" if h in {t["accent"].lower() for t in D.THEMES.values()} else h   # the accent becomes the red mouse


class Shim:
    """A module with some of its names replaced."""
    def __init__(self, base, **k): self.__dict__.update(k); self.__dict__["_base"] = base
    def __getattr__(self, n): return getattr(self._base, n)


def paint(color, a=1.0, **kw): q = D.rgb(color) if isinstance(color, str) else color; return Paint(Color=SK.ColorSetA(q, int(255 * max(0, min(1, a)))), AntiAlias=True, **kw)


def stroke(color, w, a=1.0, boil=None):
    p = paint(color, a, Style=SK.Paint.kStroke_Style, StrokeWidth=w); p.setStrokeCap(SK.Paint.kRound_Cap); p.setStrokeJoin(SK.Paint.kRound_Join); return p


def ink(w=6, color=INK, a=1.0, wob=1.0, seed=3):
    p = SK.Paint(AntiAlias=True, Color=SK.ColorSetA(D.rgb(color), int(255 * a)), Style=SK.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=SK.Paint.kRound_Cap, StrokeJoin=SK.Paint.kRound_Join)
    if wob: p.setPathEffect(SK.DiscretePathEffect.Make(11, wob * .7, seed))
    return p


class Canvas:
    """Draws what it is asked to, the way somebody with one black pen and six flat colours would."""
    def __init__(self, c): self.raw = c; self.tint = None

    def __getattr__(self, n): return getattr(self.raw, n)

    def _path(self, path, p):
        g = getattr(p, "g", None)
        if p.getMaskFilter() is not None or p.getAlpha() < 40 and not g: return
        b = path.getBounds(); a = p.getAlpha() / 255; q = p.getColor(); small = min(b.width(), b.height()) < 34
        if p.getStyle() == SK.Paint.kStroke_Style:
            w = p.getStrokeWidth()
            if a < .28: self.raw.drawPath(path, ink(3, "#9a9a9a")); return
            if coloured(q): self.raw.drawPath(path, ink(w, flat(q))); return
            if w > 20 and lum(q) < .06 and not g: self.raw.drawPath(path, ink(w)); return   # the edge of a thick line: the next stroke fills it
            thick = w > 14 and (w > 20 or lum(q) > .6)   # a tail, a rope, a sleeve: a thing, not an outline
            self.raw.drawPath(path, ink(w + 9 if thick else max(3.5, min(w, 9)))); thick and self.raw.drawPath(path, ink(w - 2, self.tint or ("#ffffff" if lum(q) > .5 else "#4a4a4a"))); return
        if g:
            if g.light: return
            v = sum(map(lum, g.c)) / len(g.c); self.raw.drawPath(path, fill(self.tint if self.tint and not small else "#ffffff" if v > .1 or not small else INK)); return
        if a < .3: return
        v = lum(q)
        if coloured(q): self.raw.drawPath(path, fill(flat(q))); return
        if small: self.raw.drawPath(path, fill(INK if v < .8 or min(b.width(), b.height()) < 26 else "#ffffff")); (v >= .8 and min(b.width(), b.height()) >= 26) and self.raw.drawPath(path, ink(4)); return
        self.raw.drawPath(path, fill("#ffffff" if v < .22 or v > .8 else "#dcdcdc"))
        if v > .5: self.raw.drawPath(path, ink(5))

    def drawPath(self, path, p): self._path(path, p)
    def drawRect(self, r, p): q = SK.Path(); q.addRect(r); self._path(q, p)
    def drawRoundRect(self, r, a, b, p): q = SK.Path(); q.addRoundRect(r, a, b); self._path(q, p)
    def drawRRect(self, r, p): q = SK.Path(); q.addRRect(r); self._path(q, p)
    def drawCircle(self, *a): q = SK.Path(); q.addCircle(*(a[:-1] if len(a) == 4 else (a[0].x(), a[0].y(), a[1]))); self._path(q, a[-1])
    def drawOval(self, r, p): q = SK.Path(); q.addOval(r); self._path(q, p)
    def drawArc(self, r, s, e, centre, p): q = SK.Path(); q.addArc(r, s, e); self._path(q, p)
    def drawLine(self, x0, y0, x1, y1, p): q = SK.Path(); q.moveTo(x0, y0); q.lineTo(x1, y1); p.setStyle(SK.Paint.kStroke_Style); self._path(q, p)
    def drawPaint(self, p): return   # rooms, vignettes and grain
    def drawTextBlob(self, *a): p = SK.Paint(AntiAlias=True, Color=D.rgb(INK), Alphaf=a[-1].getAlphaf()); self.raw.drawTextBlob(*a[:-1], p)


def fill(color): return SK.Paint(AntiAlias=True, Color=D.rgb(color))


class Surface:
    def __init__(self, w, h): self.s = SK.Surface(int(w), int(h)); self.s.getCanvas().clear(CLEAR); self.c = Canvas(self.s.getCanvas())
    def getCanvas(self): return self.c
    def makeImageSnapshot(self): return self.s.makeImageSnapshot()


def surface(c, kind, x, y, w, h, r, theme, a=1.0, depth=1.0):
    if a < .3: return
    p = SK.Path(); r = min(r, 18) if min(w, h) > 60 else min(r, min(w, h) / 2); p.addRoundRect(SK.Rect.MakeXYWH(x, y, w, h), r, r); raw = getattr(c, "raw", c)
    if min(w, h) < 13: raw.drawPath(p, fill(INK)); return
    raw.drawPath(p, fill("#ffffff" if kind in ("plate", "inset") else getattr(c, "tint", None) or ("#ffffff" if kind == "silver" else "#e4e4e4"))); raw.drawPath(p, ink(6 if min(w, h) > 40 else 4))


def metal(c, p, y0, y1, k=0.0, a=1.0): c.raw.drawPath(p, fill(c.tint or ("#ffffff" if k < .5 else "#d0d0d0"))); c.raw.drawPath(p, ink(6))
def silver_paint(theme, y0, y1): return Paint(AntiAlias=True, Shader=Grad([SK.Color(255, 255, 255)]))
def nothing(*a, **k): return None


def load(figure, colour_pen, wear):
    """-> the private copies, as a namespace: scenes, shorts, stage, grid."""
    def text(c, s, x, y, w, h, fname, size, color, hl=None, align="left", valign="middle", reveal=None, alpha=1.0, lead=1.22):
        if reveal is not None and reveal <= 0 or alpha < .3: return 0
        return D.draw_text(getattr(c, "raw", c), s, x, y, w, h, FONT, size, INK, None, align, valign, None, 1, lead)
    grads = types.SimpleNamespace(MakeLinear=lambda pts, cols, *a: Grad(cols), MakeRadial=lambda c, r, cols, *a: Grad(cols), MakeSweep=lambda x, y, cols, *a: Grad(cols))
    sk = Shim(SK, Paint=Paint, Surface=Surface, GradientShader=grads); th = {**D.THEMES["obsidian"], "head": FONT, "body": FONT, "light": FONT}; themes = {k: th for k in (*D.THEMES, "classic")}
    brushes = dict(paint=paint, stroke=stroke, surface=surface, silver_paint=silver_paint, draw_text=text, wave=nothing, track=nothing, ring=nothing, grain=nothing, lamp=nothing)
    d = Shim(D, figure=figure, wear=wear, THEMES=themes, background=nothing, portrait=lambda c, n, theme, x, y, w, h, t, enter=0, flip=False, r=48, fill=.9, pop=False: figure(c, n, theme, x, y, w, h, t, enter, flip, fill), **brushes)
    ca = Shim(CAST, Pen=lambda c: colour_pen(c, "onion")); out = {}
    for n in ("scenes", "shorts", "stage", "grid"):
        spec = importlib.util.spec_from_file_location(f"{__package__}._flat_{n}", Path(__file__).with_name(f"{n}.py")); m = importlib.util.module_from_spec(spec); m.__package__ = __package__; spec.loader.exec_module(m); out[n] = m
        for k, v in dict(skia=sk, D=d, cast=ca, THEMES=themes, portrait=d.portrait, figure=figure, **brushes).items():
            if hasattr(m, k): setattr(m, k, v)
    s = types.SimpleNamespace(**out)
    for m in (s.shorts, s.stage, s.grid):
        for k, v in dict(S=s.scenes, V=s.shorts, metal=metal).items():
            if hasattr(m, k): setattr(m, k, v)
        for k in ("poly", "light"):
            if m is not s.shorts and hasattr(m, k): setattr(m, k, getattr(s.shorts, k))
    s.shorts.room = nothing; s.shorts.sink = nothing; s.shorts.light = nothing; s.grid.light = nothing
    s.shorts._room = lambda *a: SK.Surface(4, 4).makeImageSnapshot(); s.stage.dusk = lambda: SK.Surface(4, 4).makeImageSnapshot()
    return s
