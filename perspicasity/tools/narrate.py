"""Turn a phone recording into the narrator: python -m tools.narrate episodes/<slug> take1.m4a [take2.m4a ...] [--short]

Finds every script line in the recording, keeps the best take (the later one when two are equally good), trims, evens the
volume and saves it, so `python -m engine.build episodes/<slug> --voice me` uses it. Without a recording it lists what is missing.
Takes stay in recording/takes/, which is never committed: the repository is public.
"""
import difflib, multiprocessing as mp, os, subprocess, sys
import numpy as np
import soundfile as sf
from engine import audio as A, build as B
from tools.listen import SR, hear, norm

GOOD = .80   # share of a line that must match before a take is used
CLEAN = "highpass=f=75,afftdn=nr=10:nf=-45:tn=1"


def lines(e, short=False):
    out = [l["s"] for l in e.get("short", {}).get("lines", [])]
    if not short: out += [b if isinstance(b, str) else b["s"] for s in e.get("scenes", []) for b in s.get("say", [])]
    return list(dict.fromkeys(t.replace("*", "") for t in out))


def decode(path, rate, af="anull"):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", af, "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def pieces(a, gap=.28, least=.12):
    """Stretches of speech, in seconds, split at every pause longer than `gap`."""
    hop = SR // 100; n = len(a) // hop; db = 20 * np.log10(np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-6)
    db = np.convolve(db, np.ones(3) / 3, "same"); floor, top = np.percentile(db, 8), np.percentile(db, 95)
    on = np.where(db > max(floor + .3 * (top - floor), top - 38))[0]
    if not len(on): return []
    cut = np.where(np.diff(on) > gap * 100)[0]; s, t = on[np.r_[0, cut + 1]], on[np.r_[cut, len(on) - 1]] + 1
    return [(x / 100, y / 100) for x, y in zip(s, t) if (y - x) / 100 >= least]


def score(want, got): return difflib.SequenceMatcher(None, "".join(want), "".join(got), autojunk=False).ratio()


def match(want, heard, most=9):
    """Best run of neighbouring pieces for one line: (score, first, last)."""
    best = (0, 0, 0); size = len("".join(want))
    for i in range(len(heard)):
        got = []
        for j in range(i, min(i + most, len(heard))):
            got = got + heard[j]; r = score(want, got)
            if r > best[0] + (-.02 if i > best[1] and best[0] >= GOOD else 0): best = (r, i, j)
            if len("".join(got)) > 1.6 * size + 8: break
    return best


def save(text, a, at, end):
    x = a[int(max(0, at - .06) * A.SR):int((end + .10) * A.SR)].copy(); f = min(len(x) // 4, int(.012 * A.SR))
    x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    speech = np.sqrt(np.mean(np.sort(x ** 2)[len(x) // 2:])); x *= min(.12 / max(speech, 1e-5), .95 / max(np.abs(x).max(), 1e-5))
    A.TAKES.mkdir(parents=True, exist_ok=True); sf.write(A._tts_path(text, "me", 1), x, A.SR)


def main(ep, files, short=False):
    e = B.load(ep); todo = lines(e, short); found = {}
    for f in files:
        a = decode(f, SR); spans = pieces(a); peak = np.abs(a).max() if len(a) else 0
        print(f"{f}: {len(a) / SR:.0f}s, {len(spans)} stretches of speech" + (", CLIPPED: hold the phone further away" if (np.abs(a) > .985).sum() > 40 else "") + (", very quiet" if peak < .05 else ""))
        with mp.get_context("spawn").Pool(min(4, os.cpu_count())) as pool: heard = [norm(t) for t in pool.map(hear, [a[int(max(0, s - .08) * SR):int((t + .12) * SR)] for s, t in spans], chunksize=4)]
        full = decode(f, A.SR, CLEAN)
        for t in todo:
            r, i, j = match(norm(t), heard)
            if r >= GOOD and r >= found.get(t, 0) - .02: found[t] = r; save(t, full, spans[i][0], spans[j][1])
    miss = [t for t in todo if not A._tts_path(t, "me", 1).exists()]
    for t, r in found.items():
        if r < .93: print(f"  check ({r:.0%} match): {t}")
    print(f"{len(todo) - len(miss)} of {len(todo)} lines ready." + (" Please record these again:" if miss else " All there: build with --voice me"))
    for t in miss: print("  -", t)


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--short"]; main(args[0], args[1:], "--short" in sys.argv)
