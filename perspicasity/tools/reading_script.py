"""The script as something to read aloud into a phone: python -m tools.reading_script episodes/<slug> > recording/<nnn>-read-this.md
The words are exactly what tools/narrate.py listens for, so do not edit them there."""
import sys
from engine import build as B

HEAD = """# {t}

Your reading script. About {m} minutes of talking, plus retakes.

- One line, short pause, next line. Stop for a drink whenever you like.
- Mess up? Pause, say that line again, keep going. The best take gets kept.
- Bored is good. Tell it like it happened to a friend of yours.
- Several recordings are fine. Send them all.
"""


def clean(t): return t.replace("*", "").replace("p m", "PM").replace("a m.", "AM.")


def main(ep):
    e = B.load(ep); out, n = [], 0
    for s in e["scenes"]:
        if s["type"] == "chapter": out.append(f"\n## {clean(s['title'])}\n")
        for b in s["say"]: t = clean(b if isinstance(b, str) else b["s"]); n += len(t.split()); out.append(t + "\n")
    short = [clean(l["s"]) + "\n" for l in e.get("short", {}).get("lines", [])]
    print(HEAD.format(t=e["meta"]["titles"][0], m=round(n / 150)) + "\n" + "\n".join(out) + ("\n## Last bit: the Short\n\n" + "\n".join(short) if short else ""))


if __name__ == "__main__": main(sys.argv[1])
