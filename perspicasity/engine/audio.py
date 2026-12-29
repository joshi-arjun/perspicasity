"""Narration (Kokoro, Apache-2.0), original music (own MIDI + MIT-licensed FluidR3), SFX and mix.

Nothing here is sampled from a commercial song, so nothing can be claimed by Content ID on that basis.
"""
import hashlib, multiprocessing, os, re, subprocess, tempfile, urllib.request
from pathlib import Path
import mido
import numpy as np
import pyloudnorm
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt
from .draw import CACHE

SR = 48000
MODELS = Path(os.environ.get("KOKORO_DIR", CACHE / "models"))
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SF2 = os.environ.get("SOUNDFONT", "/usr/share/sounds/sf2/FluidR3_GM.sf2")
_k = None


# ---------- voice ----------
def kokoro():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        MODELS.mkdir(parents=True, exist_ok=True)
        for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            if not (MODELS / f).exists():
                urllib.request.urlretrieve(BASE + f, MODELS / (f + ".part")); (MODELS / (f + ".part")).rename(MODELS / f)
        import onnxruntime as rt
        o = rt.SessionOptions(); o.intra_op_num_threads = int(os.environ.get("TTS_THREADS", 0))
        _k = Kokoro.from_session(rt.InferenceSession(str(MODELS / "kokoro-v1.0.onnx"), o, providers=["CPUExecutionProvider"]), str(MODELS / "voices-v1.0.bin"))
    return _k


TAKES = Path(__file__).resolve().parent.parent / "recording" / "takes"   # the owner's own voice, cut into lines by tools/narrate.py; never committed


def _tts_path(text, voice, speed):
    if voice == "me": return TAKES / (hashlib.sha1(text.replace("*", "").encode()).hexdigest()[:20] + ".wav")
    d = CACHE / "tts"; d.mkdir(parents=True, exist_ok=True)
    return d / (hashlib.sha1(f"{voice}|{speed}|{text.replace('*', '')}".encode()).hexdigest()[:20] + ".wav")


def _speak_job(a): speak(*a)


def prefetch(lines, voice, speed):
    """Synthesise missing lines across processes (one thread each beats one process with all threads)."""
    todo = [(t, voice, speed) for t in dict.fromkeys(lines) if not _tts_path(t, voice, speed).exists()]
    if len(todo) < 4 or voice == "me": return
    os.environ["TTS_THREADS"] = "1"
    with multiprocessing.get_context("spawn").Pool(min(os.cpu_count(), 4)) as p: p.map(_speak_job, todo, chunksize=2)


def speak(text, voice, speed):
    """Returns mono float audio at SR, trimmed, cached by content."""
    text = text.replace("*", ""); p = _tts_path(text, voice, speed)
    if voice == "me" and not p.exists(): raise SystemExit(f"Not recorded yet: {text}\nRun python -m tools.narrate to see every missing line.")
    if not p.exists():
        a, sr = kokoro().create(text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us")
        nz = np.where(np.abs(a) > .008)[0]
        a = a[max(0, nz[0] - 400): nz[-1] + 1600]
        sf.write(p, resample_poly(a, SR, sr), SR)
    return sf.read(p, dtype="float32")[0]


# ---------- sound effects ----------
def _env(n, a, d): t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / d)


def sfx(name, seed=0):
    r = np.random.default_rng(abs(hash((name, seed))) % 2 ** 32 if False else len(name) * 7 + seed)
    def tone(f0, f1, dur, d, a=.002):
        n = int(dur * SR); f = np.geomspace(f0, f1, n); return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, a, d)
    def noise(dur, lo, hi, shape):
        n = int(dur * SR); x = sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), r.normal(0, 1, n)); return x / np.abs(x).max() * shape(np.linspace(0, 1, n))
    j = 1 + (seed % 5 - 2) * .05
    if name == "pop": return .34 * tone(360 * j, 760 * j, .12, .03)
    if name == "swap": return .22 * tone(520 * j, 300 * j, .12, .035)
    if name == "msg": return .26 * np.concatenate([tone(880, 880, .07, .04), tone(1320, 1320, .16, .05)])
    if name == "ding": x = tone(1318, 1318, .7, .18); return .2 * (x + .5 * tone(1976, 1976, .7, .14))
    if name == "buzz": return .16 * np.sign(tone(150, 120, .22, .12)) * .6
    if name == "swish": return .16 * noise(.26, 900, 6000, lambda t: np.sin(np.pi * t) ** 2)
    if name == "paper": return .26 * noise(.3, 1500, 9000, lambda t: np.sin(np.pi * t ** .6) ** 2)
    if name == "whoosh": return .34 * noise(.55, 200, 3500, lambda t: np.sin(np.pi * t ** 1.6) ** 2)
    if name == "riser": return .16 * noise(1.1, 500, 7000, lambda t: t ** 2.2)
    if name == "thud": return .8 * tone(150, 42, .5, .13)
    return np.zeros(10)


# ---------- music ----------
# Progressions as (root semitone from key, chord quality). One chord per bar.
Q = {"m": (0, 3, 7), "M": (0, 4, 7), "m7": (0, 3, 7, 10), "M7": (0, 4, 7, 11), "7": (0, 4, 7, 10), "s2": (0, 2, 7), "d": (0, 3, 6), "m9": (0, 3, 7, 10, 14), "M9": (0, 4, 7, 11, 14)}
MOODS = {
    "lofi":    dict(pr=[[(2, "m9"), (7, "7"), (0, "M9"), (9, "m7")], [(5, "M9"), (4, "m7"), (2, "m9"), (0, "M7")]], ch=4, ld=11, bs=33, dr="lofi", swing=.10, st="chop"),
    "chill":   dict(pr=[[(5, "M7"), (0, "M7"), (7, "s2"), (9, "m7")]], ch=88, ld=108, bs=38, dr="half", st="arp"),
    "dark":    dict(pr=[[(0, "m"), (8, "M"), (5, "m"), (7, "m")], [(0, "m"), (0, "m"), (1, "M"), (0, "m")]], ch=48, ld=45, bs=38, dr="trap", st="arp"),
    "tense":   dict(pr=[[(0, "m"), (1, "M"), (0, "m"), (11, "d")], [(0, "m"), (6, "d"), (5, "m"), (1, "M")]], ch=45, ld=47, bs=43, dr="tick", st="pulse"),
    "sad":     dict(pr=[[(9, "m"), (5, "M7"), (0, "M"), (7, "M")], [(0, "m9"), (8, "M7"), (3, "M"), (10, "M")]], ch=0, ld=48, bs=32, dr="none", st="arp"),
    "hopeful": dict(pr=[[(0, "M"), (7, "M"), (9, "m"), (5, "M")], [(5, "M"), (7, "M"), (0, "M"), (9, "m")]], ch=0, ld=9, bs=33, dr="four", st="arp"),
    "epic":    dict(pr=[[(0, "m"), (8, "M"), (3, "M"), (10, "M")]], ch=48, ld=61, bs=43, dr="big", st="pulse"),
    "funny":   dict(pr=[[(0, "M"), (9, "7"), (2, "m"), (7, "7")], [(0, "M"), (0, "M"), (5, "M"), (7, "7")]], ch=45, ld=13, bs=32, dr="shuffle", st="oom"),
    "phonk":   dict(pr=[[(0, "m"), (0, "m"), (8, "M"), (7, "m")]], ch=81, ld=113, bs=38, dr="phonk", st="stab"),
    "dream":   dict(pr=[[(5, "M9"), (7, "s2"), (4, "m7"), (9, "m9")]], ch=89, ld=10, bs=39, dr="half", st="arp"),
}
#        step pattern per 16ths: K kick, S snare, H closed hat, O open hat, C clap, R rim, W cowbell
DR = {
    "lofi":    {"K": "x..x..x...x.....", "S": "....x.......x...", "H": "x.x.x.x.x.x.x.xx"},
    "half":    {"K": "x.........x.....", "S": "........x.......", "H": "x...x...x...x..."},
    "trap":    {"K": "x.....x...x.....", "C": "........x.......", "H": "x.x.x.xxx.x.xxxx"},
    "tick":    {"R": "x...x...x...x...", "H": "..x...x...x...x.", "K": "x..............."},
    "none":    {},
    "four":    {"K": "x...x...x...x...", "C": "....x.......x...", "O": "..x...x...x...x.", "H": "x.xxx.xxx.xxx.xx"},
    "big":     {"K": "x.....x.x.....x.", "S": "....x.......x...", "O": "x.......x......."},
    "shuffle": {"K": "x.......x.......", "S": "....x.......x...", "H": "x..xx..xx..xx..x"},
    "phonk":   {"K": "x..x..x...x..x..", "C": "....x.......x...", "H": "xxxxxxxxxxxxxxxx", "W": "x..x..x.x..x.x.."},
}
NOTE = {"K": 36, "S": 38, "H": 42, "O": 46, "C": 39, "R": 37, "W": 56}


def _midi(segs, bpm, path):
    TPB = 480; S16 = TPB // 4; ev = []  # (tick, order, msg)
    bar0 = 0
    def note(ch, n, v, t0, d):
        n = int(np.clip(n, 20, 108)); v = int(np.clip(v, 1, 126))
        ev.append((t0, 1, mido.Message("note_on", channel=ch, note=n, velocity=v))); ev.append((t0 + d, 0, mido.Message("note_off", channel=ch, note=n)))
    for sg in segs:
        m = MOODS[sg["mood"]]; r = np.random.default_rng(sg.get("seed", 0)); key = 48 + sg.get("key", int(r.integers(0, 10)) - 3)
        pr = m["pr"][int(r.integers(len(m["pr"])))]; full = sg.get("energy", 1.0)
        T0 = bar0 * 4 * TPB
        for ch, pg, vol, rev in ((0, m["ch"], 88, 50), (1, m["ld"], 84, 70), (2, m["bs"], 100, 10), (9, 0, 100, 25)):
            ev.append((T0, -1, mido.Message("program_change", channel=ch, program=pg)))
            ev.append((T0, -1, mido.Message("control_change", channel=ch, control=7, value=vol)))
            ev.append((T0, -1, mido.Message("control_change", channel=ch, control=91, value=rev)))
        motif = [(int(p), int(i)) for p, i in zip(sorted(r.choice(16, 5, replace=False)), r.integers(0, 5, 5))]
        long = sg["bars"] >= 8
        for b in range(sg["bars"]):
            t0 = T0 + b * 4 * TPB; root, ql = pr[b % len(pr)]; ch = [key + root + x for x in Q[ql]]
            ch = [n - 12 if n > 67 else n for n in ch]; st = m["st"]
            hum = lambda: int(r.integers(0, 9))
            if st == "chop":
                for s16, d in ((0, 5), (6, 3), (10, 5)): [note(0, n + 12, 58 + r.integers(-6, 8), t0 + s16 * S16 + hum() + k * 5, d * S16) for k, n in enumerate(ch)]
            elif st == "arp":
                [note(0, n, 50, t0, 4 * TPB - 20) for n in ch[:3]]
                up = ch + [ch[0] + 12, ch[1] + 12]
                for i in range(8): note(0, up[(i * 2) % len(up)] + 12, 56 + (i % 4 == 0) * 12 + r.integers(-5, 5), t0 + i * 2 * S16 + hum(), 2 * S16)
            elif st == "pulse":
                for i in range(8): [note(0, n, 62 + (i % 4 == 0) * 18, t0 + i * 2 * S16, S16) for n in ch[:3]]
            elif st == "oom":
                for i in (1, 3): [note(0, n + 12, 74, t0 + i * TPB, S16 * 2) for n in ch[:3]]
            elif st == "stab":
                for i in (0, 6, 12): [note(0, n + 12, 66, t0 + i * S16, S16 * 2) for n in ch[:3]]
            # bass
            pat = {"oom": (0, 8), "pulse": (0, 2, 4, 6, 8, 10, 12, 14), "stab": (0, 3, 6, 10)}.get(st, (0, 7, 10))
            for i in pat: note(2, key + root - 12 - (12 if key + root > 55 else 0) + (7 if (st == "oom" and i == 8) else 0), 88, t0 + i * S16, S16 * (2 if len(pat) > 3 else 5))
            # melody: a repeated motif so it feels composed, resting now and then
            if not long or b % 8 in (2, 3, 6, 7):
                sc = sorted({(n % 12) for n in ch} | {(key + root + 7) % 12}); base = 72
                for p, i in motif:
                    pc = sc[i % len(sc)]; note(1, base + pc - (12 if pc > 8 else 0), 66 + r.integers(-8, 10), t0 + p * S16 + hum(), S16 * 3)
            # drums, dropping out for the first bars of long sections
            if not (long and (b < 2 or b % 16 in (14, 15))):
                for k, p in DR[m["dr"]].items():
                    for i, x in enumerate(p):
                        if x == "x":
                            sw = int(m.get("swing", 0) * S16 * 2) if i % 2 else 0
                            v = {"K": 104, "S": 88, "C": 92, "H": 46 + (i % 4 == 0) * 16, "O": 50, "R": 66, "W": 78}[k] + int(r.integers(-6, 6))
                            note(9, NOTE[k], v * full, t0 + i * S16 + sw + hum() // 2, S16)
        if sg.get("hit", True): note(9, 49, 70, T0, TPB)
        bar0 += sg["bars"]
    ev.sort(key=lambda e: (e[0], e[1])); mf = mido.MidiFile(ticks_per_beat=TPB); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))); last = 0
    for t, _, m in ev: tr.append(m.copy(time=int(t - last))); last = t
    mf.save(path)
    return bar0 * 240 / bpm


def music(segs, bpm, tone_hz=None):
    """segs: [{mood, bars, seed}] on one tempo grid -> stereo float array."""
    with tempfile.TemporaryDirectory() as d:
        dur = _midi(segs, bpm, f"{d}/m.mid")
        subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-r", str(SR), "-F", f"{d}/m.wav", SF2, f"{d}/m.mid"], check=True, capture_output=True)
        x = sf.read(f"{d}/m.wav", dtype="float32")[0]
    n = int(dur * SR); x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
    if tone_hz: x = sosfilt(butter(2, tone_hz, "low", fs=SR, output="sos"), x, axis=0)
    x = np.tanh(x * 1.4) / 1.2
    f = int(.4 * SR); x[-f:] *= np.linspace(1, 0, f)[:, None]
    return x.astype(np.float32)


# ---------- mix ----------
def loudness(x): return pyloudnorm.Meter(SR).integrated_loudness(x)
def to_lufs(x, target): return x * 10 ** ((target - loudness(x)) / 20)


def limit(x, ceil=.84):  # -1.5 dBFS look-ahead peak limiter
    pk = np.abs(x).max(1); w = int(.004 * SR)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    g = np.minimum(1, ceil / np.maximum(maximum_filter1d(pk, 2 * w + 1), 1e-6))
    return x * uniform_filter1d(g, w)[:, None]


def voice_chain(v):
    v = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), v)
    e = np.sqrt(sosfilt(butter(1, 12, "low", fs=SR, output="sos"), v ** 2).clip(1e-9))
    g = np.where(e > .1, (.1 / e) ** .4, 1.0)          # gentle compression
    air = sosfilt(butter(1, 5000, "high", fs=SR, output="sos"), v)
    return v * g + .18 * air


def mix(voice, mus, fx, total, voice_lufs=-15.5, music_lufs=-30.0, target=-14.0):
    n = int(total * SR); out = np.zeros((n, 2), np.float32)
    if voice is not None:
        v = to_lufs(np.stack([voice_chain(voice)] * 2, 1), voice_lufs)[:n]; out[:len(v)] += v
        env = np.sqrt(sosfilt(butter(1, 3, "low", fs=SR, output="sos"), v[:, 0] ** 2).clip(0)); duck = 1 - .45 * np.clip(env / .06, 0, 1)
        m = to_lufs(mus, music_lufs)[:n]; m[:len(duck)] *= duck[:len(m), None]; out[:len(m)] += m
    elif mus is not None:
        m = to_lufs(mus, -15)[:n]; out[:len(m)] += m
    for i, (t, name) in enumerate(fx):
        s = sfx(name, i % 5) * (.5 if voice is not None else .55); a = int(t * SR); b = min(n, a + len(s))
        if a < n: out[a:b] += s[:b - a, None]
    return limit(to_lufs(limit(out, .95), target))
