"""Listen to finished videos: transcribe every spoken line from the delivered file and compare it with the script.

Catches mispronounced words, words lost under the music, and files that are older than their script.
python -m tools.listen episodes/<slug> [...] [--voice=bm_george]      Speech recognition is Whisper small.en, run locally.
A listed line is a place to check, not proof of an error: the recogniser mishears too. It cannot judge tone.
"""
import difflib, multiprocessing as mp, re, subprocess, sys, tarfile, urllib.request
from pathlib import Path
import numpy as np
from num2words import num2words
from engine import build as B
from engine.audio import MODELS

NAME = "sherpa-onnx-whisper-small.en"; URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NAME}.tar.bz2"; SR = 16000
_r = None


def recogniser():
    global _r
    if _r is None:
        import sherpa_onnx
        d = MODELS / NAME
        _r = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=str(d / "small.en-encoder.int8.onnx"), decoder=str(d / "small.en-decoder.int8.onnx"), tokens=str(d / "small.en-tokens.txt"), num_threads=1)
    return _r


def hear(a):
    r = recogniser(); s = r.create_stream(); s.accept_waveform(SR, np.pad(a, (SR // 5, SR // 2))); r.decode_stream(s); return s.result.text.strip()


US = {"mum": "mom", "mums": "moms", "pyjamas": "pajamas", "yoghurt": "yogurt", "yoghurts": "yogurts", "favourite": "favorite", "favourites": "favorites", "cancelled": "canceled", "practise": "practice", "apologise": "apologize"}   # spelling, not speech


def norm(t):
    t = t.lower().replace("\u2019", "'").replace("%", " percent").replace("p.m.", "p m").replace("$", "")
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t); t = re.sub(r"\b(1[89]|20)(\d\d)\b", lambda m: num2words(int(m[0]), to="year"), t)
    t = re.sub(r"\b(\d+)(st|nd|rd|th)\b", lambda m: num2words(int(m[1]), to="ordinal"), t); t = re.sub(r"\d+", lambda m: " " + num2words(int(m[0])) + " ", t)
    return [US.get(w, w) for w in re.sub(r"[^a-z' ]", " ", t).replace("'", "").split() if w != "and"]


def audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def check(ep, voice=None):
    e = B.load(ep); jobs = []
    if voice: e["voice"] = voice
    for name, plan in (("short", B.plan_clip), ("video", B.plan_deep)):
        f = e["dir"] / (f"out-{voice}" if voice else "out") / f"{name}.mp4"
        if name == "video" and e["format"] != "deep" or not f.exists(): continue
        _, total, _, subs = plan(e); a = audio(f)
        if abs(len(a) / SR - total) > .3: print(f"{f}: OUT OF DATE, {len(a) / SR:.1f}s but the script makes {total:.1f}s"); continue
        jobs += [(name, t0, txt, a[int(max(0, t0 - .05) * SR):int((t1 + .1) * SR)]) for t0, t1, txt in subs]
    return jobs


def main(eps, voice=None):
    d = MODELS / NAME
    if not d.exists():
        tar = MODELS / "asr.tar.bz2"; urllib.request.urlretrieve(URL, tar)
        with tarfile.open(tar) as t: t.extractall(MODELS, filter="data")
        tar.unlink()
    with mp.get_context("spawn").Pool(mp.cpu_count()) as pool:
        for ep in eps:
            jobs = check(ep, voice); got = pool.map(hear, [j[3] for j in jobs], chunksize=4); bad = 0; print(f"\n{ep}: {len(jobs)} lines")
            for (name, t0, txt, _), h in zip(jobs, got):
                a, b = norm(txt), norm(h)
                if "".join(a) == "".join(b): continue
                diff = [f"{' '.join(a[i:j]) or '(nothing)'} -> {' '.join(b[k:l]) or '(nothing)'}" for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal"]
                bad += 1; print(f"  {name} {int(t0 // 60)}:{int(t0 % 60):02d}  {'; '.join(diff)}   | {txt[:70]}")
            print(f"  {len(jobs) - bad} of {len(jobs)} lines heard exactly as written")


if __name__ == "__main__": main([a for a in sys.argv[1:] if not a.startswith("--voice=")], next((a[8:] for a in sys.argv if a.startswith("--voice=")), None))
