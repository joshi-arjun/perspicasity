"""Find topics that beat their own channel's norm. python -m tools.research -> data/outliers.md

Raw view counts mostly measure how big a channel is. Views divided by that channel's median measures the idea.
"""
import datetime as dt, json, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import yt_public as Y

D = Path(__file__).parent.parent / "data"


def main():
    cfg = json.loads((D / "channels.json").read_text()); names = cfg["short_format"] + cfg["long_format"]; rows, lines = [], []
    with ThreadPoolExecutor(6) as ex: chans = dict(zip(names, ex.map(Y.channel, names))); found = dict(zip(cfg["searches"], ex.map(Y.search, cfg["searches"])))
    for h, vs in chans.items():
        if not vs: lines.append(f"- {h}: nothing returned (renamed, or the page layout changed)"); continue
        med = st.median(v["views"] for v in vs) or 1
        lines.append(f"- {h}: {len(vs)} videos, median {med:,.0f}")
        rows += [dict(v, channel=h, x=v["views"] / med, per_day=v["views"] / (v["age_days"] or 1)) for v in vs]
    out = [f"# Outliers, {dt.date.today()}", "", *lines, "", "## Beating their channel's median by 2x or more", "", "| x median | views | age (days) | length | title | channel |", "|---|---|---|---|---|---|"]
    out += [f"| {r['x']:.1f} | {r['views']:,.0f} | {r['age_days']:.0f} | {r['length']} | {r['title']} | {r['channel']} |" for r in sorted(rows, key=lambda r: -r["x"]) if r["x"] >= 2]
    out += ["", "## Losing topics (under 0.4x)", ""] + [f"- {r['x']:.2f}x {r['title']} ({r['channel']})" for r in sorted(rows, key=lambda r: r["x"]) if r["x"] < .4][:20]
    out += ["", "## Recent search winners (under 90 days old)", ""]
    for q, vs in found.items(): out += [f"- **{q}**: " + "; ".join(f"{v['title']} ({v['views']:,.0f}, {v['channel']}, {v['length']})" for v in sorted([v for v in vs if (v['age_days'] or 999) < 90], key=lambda v: -v["views"])[:4])]
    (D / "outliers.md").write_text("\n".join(out) + "\n"); print("\n".join(out[:40]))


if __name__ == "__main__": main()
