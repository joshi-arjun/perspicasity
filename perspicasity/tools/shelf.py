"""Put a thumbnail on a real shelf: ours among the videos it will compete with, at the size a viewer sees.

python -m tools.shelf [--b] out.png "search words" episodes/<slug> ["more words" episodes/<slug> ...]
Two rows per search, ours at a random place. --b shows out/thumbnail_b.png instead. Other people's thumbnails are for looking at here only: never commit or reuse them.
"""
import io, random, sys, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from tools import yt_public as Y

W, H, G = 336, 189, 16; F = Path(__file__).parent.parent


def shelf(q, ep, ours="thumbnail"):
    import json
    m = json.loads((Path(ep) / "episode.json").read_text())["meta"]; res = [r for r in Y.search(q, 14) if r["id"]][:9]; row = []
    for r in res:
        try: row.append((Image.open(io.BytesIO(urllib.request.urlopen(f"https://i.ytimg.com/vi/{r['id']}/mqdefault.jpg", timeout=20).read())), r["title"], f"{r['channel']} · {r['views']:,.0f} · {r['age_days'] or '?'} days"))
        except OSError as e: print("skipped", r["id"], e)
    row.insert(random.Random(q).randrange(1, 4), (Image.open(Path(ep) / f"out/{ours}.png"), m["titles"][0], "Perspicasity")); return row


def main(*a):
    ours = "thumbnail_b" if "--b" in a else "thumbnail"; out, *a = [x for x in a if x != "--b"]
    font = ImageFont.truetype("DejaVuSans.ttf", 14); rows = [r for i in range(0, len(a), 2) for r in [shelf(a[i], a[i + 1], ours)]]; h = H + 52
    im = Image.new("RGB", (5 * (W + G) + G, len(rows) * (2 * (h + G) + 20) + G), "#0f0f0f"); d = ImageDraw.Draw(im); y = G
    for row in rows:
        for i, (t, title, by) in enumerate(row[:10]):
            x = G + (i % 5) * (W + G); yy = y + (i // 5) * (h + G); im.paste(t.convert("RGB").resize((W, H)), (x, yy)); d.text((x, yy + H + 5), title[:42], "#f1f1f1", font); d.text((x, yy + H + 25), by[:42], "#aaaaaa", font)
        y += 2 * (h + G) + 20
    im.save(out); print(out)


if __name__ == "__main__": main(*sys.argv[1:])
