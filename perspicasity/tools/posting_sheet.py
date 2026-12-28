"""Everything needed to post by hand, in order. python -m tools.posting_sheet [--voice=bm_george] > POSTING.md   (chapter times differ between voices)"""
import datetime as dt, json, sys
from pathlib import Path
from engine.build import short_description

OUT = next(("out-" + a.split("=")[1] for a in sys.argv[1:] if a.startswith("--voice=")), "out")
R = Path(__file__).parent.parent; print("# Posting sheet\n\nIn YouTube Studio: Create > Upload, paste, set the thumbnail, then Visibility > Schedule. Audience: not made for kids. On long videos, add an end screen: Subscribe, plus one video. Times are UTC.\n")
for x in json.loads((R / "data/queue.json").read_text()):
    if x["youtube_id"] or x["status"] == "rework": continue
    ep = R / "episodes" / x["episode"]; m = json.loads((ep / "episode.json").read_text())["meta"]; short = x["kind"] == "short"; when = dt.datetime.fromisoformat(x["publish_at"]).strftime("%a %d %b, %H:%M")
    print(f"## {when}: {x['episode']} ({x['kind']})\n\n**Title:** {m['short_title'] if short else m['titles'][x['title']]}\n")
    if short: print("**Description:**\n\n```\n" + short_description(dict(meta=m)) + "\n```\n\n**Related video:** link the full video of this episode.\n"); continue
    first = m.get("thumbnail", "thumbnail.png"); other = [n for n in ("thumbnail.png", "thumbnail_b.png") if n != first and (ep / "out" / n).exists()]
    print(f"**Thumbnail:** `episodes/{x['episode']}/out/{first}`" + (f" (to compare later: `{other[0]}`)" if other else "") + "\n")
    print("**Other titles to test:** " + " / ".join(t for i, t in enumerate(m["titles"]) if i != x["title"]) + "\n\n**Tags:** " + ", ".join(m["tags"]) + "\n")
    f = ep / OUT / "description.txt"; print("**Description:**\n\n```\n" + (f.read_text().strip() if f.exists() else m["description"]) + "\n```\n")
    if m.get("after"): print("**Once it is live:**\n\n" + "\n".join(f"- {t}" for t in m["after"]) + "\n")
