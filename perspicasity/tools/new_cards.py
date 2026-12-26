"""Turn a plain text script into a card episode. python -m tools.new_cards episodes/<slug>/script.txt

First block is `key: value` settings, then a blank line, then one card per line:
  Title | Body with the *payoff* highlighted | character | music mood | S1
The last column is optional: S1, S2... picks cards for the Short, in that order. The Short always opens on S1.
"""
import json, sys
from pathlib import Path


def convert(path):
    p = Path(path); head, body = p.read_text().strip().split("\n\n", 1); k = dict(l.split(": ", 1) for l in head.split("\n")); sc = [dict(type="opener", title=k["opener"], wojak=k["opener_wojak"], mood=k["opener_mood"])]
    for l in body.strip().split("\n"):
        f = [x.strip() for x in l.split("|")]; d = dict(type="card", title=f[0], body=f[1], wojak=f[2], mood=f[3])
        if len(f) > 4: d["short"] = int(f[4][1:])
        sc.append(d)
    L = lambda n: [x.strip() for x in k[n].split(";")]
    e = dict(slug=p.parent.name, format="cards", theme=k.get("theme", "obsidian"), scenes=sc, thumb=dict(title=k["thumb"], wojak=k["thumb_wojak"]),
             short=dict(title=k["short"], wojak=k["short_wojak"], end=dict(title=k["short_end"], body=k["short_end_body"], wojak=k["short_end_wojak"], mood="hopeful")),
             meta=dict(titles=L("titles"), description=k["description"].replace("\\n", "\n"), hashtags=L("hashtags"), tags=L("tags"), short_title=k["short_title"]), hypothesis=k["hypothesis"])
    (p.parent / "episode.json").write_text(json.dumps(e, indent=1, ensure_ascii=False) + "\n"); print(p.parent.name, len(sc) - 1, "cards")


if __name__ == "__main__": [convert(a) for a in sys.argv[1:]]
