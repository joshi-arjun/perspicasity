"""Channel banner and avatar, drawn with the same engine as the videos. python -m tools.channel_art  ->  channel/

Phones show only the middle 1544x423 of a 2560x1440 banner, desktops the full-width middle strip, TVs everything.
"""
from pathlib import Path
import skia
from engine import draw as D

OUT = Path(__file__).parent.parent / "channel"; TH = "obsidian"


def save(s, n): s.makeImageSnapshot().save(str(OUT / n), skia.kPNG)


def banner():
    W, H = 2560, 1440; top, h = 508, 423; sx, sw = 508, 1544; s = skia.Surface(W, H); c = s.getCanvas(); th = D.THEMES[TH]
    c.drawImage(D.background(TH, W, H), 0, 0); c.save(); c.clipRect(skia.Rect.MakeXYWH(0, 0, W, top + h))
    for name, x, w in (("cast:dan", 175, 290), ("cast:rosie:happy", 0, 230), ("cast:mum:happy", 2070, 260), ("cast:dog", 2300, 260)):
        c.save(); c.clipRect(skia.Rect.MakeXYWH(2338 if name == "cast:dog" else 0, 0, W, H)); D.figure(c, name, TH, x, top + 30, w, h - 30, 9); c.restore()   # the dog leaves its post at home
    D.portrait(c, "happy_smiling", TH, sx + sw - 440, top + 24, 416, h - 48, 9, 0, r=44, fill=1.05); c.restore()
    c.drawRect(skia.Rect.MakeXYWH(0, top + h, W, 3), D.paint("#1c1c1c"))
    D.draw_text(c, "Kevin is doing his *best*", sx + 40, top + 40, 1030, 210, th["head"], 118, "silver", th["accent"], lead=1.05)
    D.draw_text(c, "Small stories about ordinary life. Real studies, when there are any.", sx + 42, top + 262, 980, 130, th["body"], 46, th["soft"], lead=1.25)
    save(s, "banner.png")
    p = skia.Surface(sw, h); p.getCanvas().drawImage(s.makeImageSnapshot(), -sx, -top); save(p, "banner_phone_preview.png")


def avatar():
    n = 800; s = skia.Surface(n, n); c = s.getCanvas(); c.drawImage(D.background(TH, n, n), 0, 0)
    D.portrait(c, "winner_crown_smirk", TH, -30, -30, n + 60, n + 60, 9, 0, r=2, fill=.84, pop=True); save(s, "avatar.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); banner(); avatar()
