"""Append today's public numbers for our own videos to data/stats.csv and print what changed."""
import csv, datetime as dt, json
from pathlib import Path
from . import yt_public as Y

D = Path(__file__).parent.parent / "data"


def main():
    f = D / "stats.csv"; old = list(csv.DictReader(f.open())) if f.exists() else []; now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%MZ")
    new = [dict(at=now, id=v["id"], title=v["title"], published=v["published"][:10], views=v["views"], likes=v["likes"]) for v in Y.own(json.loads((D / "channels.json").read_text())["own"])]
    if not new: raise SystemExit("no videos returned")
    last = {r["id"]: r for r in old}
    with f.open("a", newline="") as h:
        w = csv.DictWriter(h, new[0].keys()); w.writeheader() if not old else None; w.writerows(new)
    for v in new: p = int(last.get(v["id"], {}).get("views", 0)); print(f"{v['views']:>8,} views  {v['likes']:>5} likes  {v['likes'] / max(v['views'], 1):.1%}  (+{v['views'] - p:,})  {v['title']}")


if __name__ == "__main__": main()
