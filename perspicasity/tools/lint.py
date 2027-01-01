"""Script checks that do not need a render. python -m tools.lint episodes/<slug>

Catches what makes these videos feel mass-produced: recycled cards, vague advice, filler words, unsourced numbers.
"""
import difflib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
FILLER = r"\b(unlock|unleash|game[- ]?changer|elevate|delve|embrace the|journey|mindset shift|next level|level up|harness|transform your life|hustle|grindset|in today's world|it's important to|remember,)\b"


def cards_of(e): return [s for s in e["scenes"] if s["type"] == "card"]
def spoken(e): return [b if isinstance(b, str) else b["s"] for s in e["scenes"] for b in s.get("say", [])]


def lint(ep):
    e = json.loads((Path(ep) / "episode.json").read_text()); out = []; norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower())
    past = {norm(t): "used_rules.json" for t in json.loads((ROOT.parent / "used_rules.json").read_text())}; bodies = {}
    for p in sorted((ROOT / "episodes").glob("*/episode.json")):
        if p.parent.name >= Path(ep).name: continue
        for c in cards_of(json.loads(p.read_text())): past[norm(c["title"])] = p.parent.name; bodies[norm(c["body"])] = p.parent.name
    if e["format"] == "cards":
        cs = cards_of(e); seen = set(); prev = None
        if not 18 <= len(cs) <= 32: out.append(f"{len(cs)} cards; aim for 18 to 32")
        for c in cs:
            t, n = norm(c["title"]), len(c["body"].split())
            if t in past: out.append(f"card title already used in {past[t]}: {c['title']}")
            if t in seen: out.append(f"duplicate title: {c['title']}")
            m = difflib.get_close_matches(norm(c["body"]), bodies, 1, .72)
            if m: out.append(f"card says the same thing as one in {bodies[m[0]]}: {c['title']}")
            if n > 20: out.append(f"{n} words is too long to read in time: {c['title']}")
            if "*" not in c["body"]: out.append(f"no highlighted payoff: {c['title']}")
            if c["wojak"] == prev: out.append(f"same character twice in a row: {c['title']}")
            seen.add(t); prev = c["wojak"]
        claim = re.match(r"(\d+) ", e["meta"]["description"]); more = re.match(r"(\d+) more", e["short"].get("end", {}).get("title", ""), re.I); k = sum(1 for c in cs if c.get("short"))
        if claim and not len(cs) - 3 <= int(claim[1]) <= len(cs): out.append(f"description promises {claim[1]}, video has {len(cs)} cards")
        if claim and more and int(more[1]) + k != int(claim[1]): out.append(f"Short shows {k} and promises {more[1]} more, description says {claim[1]}")
    else:
        sp = spoken(e); words = sum(len(s.split()) for s in sp)
        story = e.get("kind") == "story"   # stories make no factual claims, so they need no sources and may be shorter
        if words < (250 if e.get("length") == "short" else 600 if story else 1200): out.append(f"{words} spoken words; 8 minutes needs about 1,250")   # "length": "short" is a 2 minute video on purpose
        if not story and not e.get("sources"): out.append("no sources")
        for s in e["scenes"]:
            if s["type"] in ("stat", "bars") and not s.get("source"): out.append(f"number with no on-screen source: {s.get('label') or s.get('title')}")
            if s["type"] == "study" and not s.get("cite"): out.append(f"study with no citation: {s['title']}")
        for x in sp:
            if len(x.split()) > 45: out.append(f"one narration beat is {len(x.split())} words; split it: {x[:60]}")
    for txt in spoken(e) + [c["title"] + " " + c["body"] for c in cards_of(e)] + [e["meta"]["description"]] + e["meta"]["titles"]:
        for w in re.findall(FILLER, txt, re.I): out.append(f"filler phrase '{w}': {txt[:60]}")
        if "\u2014" in txt: out.append(f"em dash: {txt[:60]}")
    if not e["short"].get("lines"): out.append("the Short is silent cards: give it spoken lines (short.lines)")
    for l in e["short"].get("lines", []):
        if len(l["s"].split()) > 26: out.append(f"Short line too long for one screen: {l['s'][:60]}")
    if not e["meta"].get("short_description"): out.append("the Short needs its own description (meta.short_description)")
    if not e.get("hypothesis"): out.append("no hypothesis: say what this video is testing")
    if len(", ".join(e["meta"].get("tags", []))) > 480: out.append("tags over 480 characters")
    return out


if __name__ == "__main__":
    bad = 0
    for ep in sys.argv[1:]:
        if not (Path(ep) / "episode.json").exists(): print(f"{ep}: no script yet"); continue
        r = lint(ep); bad += len(r); print(f"{ep}: {'clean' if not r else ''}"); [print("  -", x) for x in r]
    sys.exit(bool(bad))
