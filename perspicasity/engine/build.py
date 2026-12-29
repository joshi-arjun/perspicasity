"""python -m engine.build episodes/<slug> [--short] [--preview] [--frames 1.5,20,...] [--thumb-b]

episode.json -> video.mp4, thumbnail.png, thumbnail_b.png (if it has "thumb_b"; --thumb-b draws only that), captions.srt, sheet.png, report.json, description.txt
"""
import argparse, json, math, multiprocessing as mp, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
import skia
import soundfile as sf
from . import audio as A
from . import classic as C
from . import draw as D
from .grid import thumbnail_b
from .scenes import SCENES, code_of, events, footer, player, sprite_names
from .shorts import stage

FPS = 30
BPM = {"cards": 100, "deep": 84, "short": 100}


def load(ep, theme=None):
    e = json.loads((Path(ep) / "episode.json").read_text()); e["dir"] = Path(ep)
    if theme: e["theme"] = theme
    return C.adapt(e)   # "classic" objects count in that look only


# ---------- timeline ----------
def at_fn(starts, end):
    s = list(starts) + [end]
    def at(i):
        i = max(0, float(i)); k = min(int(i), len(s) - 2); return s[k] + (s[k + 1] - s[k]) * min(1, i - k)
    return at


def plan_deep(e):
    t, tl, voice, subs = 0.0, [], [], []
    vo, sp = e.get("voice", "am_michael"), e.get("speed", 1.0)
    A.prefetch([b if isinstance(b, str) else b["s"] for s in e["scenes"] for b in s["say"]], vo, sp)
    for s in e["scenes"]:
        lead = .5 if s["type"] == "chapter" else .12
        starts, x = [], lead
        for k, b in enumerate(s["say"]):
            txt, pause = (b, .16) if isinstance(b, str) else (b["s"], b.get("pause", .16))
            a = A.speak(txt, vo, sp); d = len(a) / A.SR
            starts.append(0.0 if k == 0 and s["type"] != "chapter" else x); voice.append((t + x, a)); subs.append((t + x, t + x + d, txt)); x += d + pause
        x += s.get("hold", .22)
        tl.append(dict(s=s, t0=t, dur=x, starts=starts)); t += x
    v = np.zeros(int(t * A.SR) + A.SR, np.float32)
    for t0, a in voice: i = int(t0 * A.SR); v[i:i + len(a)] += a[:len(v) - i]
    return tl, t, v, subs


def plan_clip(e):
    """A narrated Short: e["short"]["lines"], one screen per spoken line."""
    ls = e["short"]["lines"]; sc = [dict(v, type="clip", t=l["s"], say=[dict(s=l["s"].replace("*", ""), pause=l.get("pause", .12))], hold=l.get("hold", .06), wojak=l["w"], who=l.get("who"), **({"mood": l["mood"]} if l.get("mood") else {})) for l, v in zip(ls, stage(ls))]
    sc[-1]["hold"] = .9
    tl, total, voice, subs = plan_deep({**e, "scenes": sc})
    for i, x in enumerate(tl): x["s"].update(_dur=x["dur"], _first=i == 0)
    return tl, total, voice, subs


def plan_cards(e, vert=False):
    bpm = e.get("bpm", BPM["cards"]); bar = 240 / bpm; tl = []; segs = []; t = 0.0; beat = bar / 4
    sc = [s for s in e["scenes"]]
    if vert:
        pickd = [dict(type="card", short=1, **k) for k in e["short"].get("cards", [])] or [s for s in sc if s["type"] == "card" and s.get("short")] or [s for s in sc if s["type"] == "card"][:7]
        pickd = sorted(pickd, key=lambda s: s.get("short") or 9)   # "short": 1 plays first
        sc = [dict(type="opener", title=e["short"]["title"], wojak=e["short"]["wojak"], mood=pickd[0].get("mood", "dark"))] + pickd
        if e["short"].get("end"): sc.append(dict(type="card", **e["short"]["end"]))
    for i, s in enumerate(sc):
        if s["type"] == "opener": bars = 1
        else:
            n = len((s["title"] + " " + s["body"]).split()); need = 1.3 + n * .235   # ~255 wpm plus a beat to look
            bars = max(2, math.ceil(need / bar - .15))
        d = bars * bar; tl.append(dict(s=s, t0=t, dur=d, starts=[0.0])); segs.append(dict(mood=s.get("mood", "lofi"), bars=bars, seed=s.get("seed", i * 13 + len(e["slug"])))); t += d
    return tl, t, segs, bpm


def deep_music(e, tl, total):
    bpm = BPM["deep"]; bar = 240 / bpm; cuts = [0.0]; moods = [e.get("mood", "lofi")]
    for x in tl:
        if x["s"].get("mood"):
            if x["t0"] - cuts[-1] < 3 * bar: moods[-1] = x["s"]["mood"]
            else: cuts.append(x["t0"]); moods.append(x["s"]["mood"])
    segs, used = [], 0
    for i, m in enumerate(moods):
        end = cuts[i + 1] if i + 1 < len(cuts) else total + bar
        b = max(1, round((end - used * bar) / bar)); segs.append(dict(mood=m, bars=b, seed=i * 7 + len(e["slug"]), hit=False, energy=.8)); used += b
    return A.music(segs, bpm, tone_hz=5200)


# ---------- frames ----------
def chapters(tl, e):
    out = []
    for x in tl:
        s = x["s"]
        if s["type"] == "chapter": out.append((x["t0"], s["title"].replace("*", "")))
        elif s["type"] == "card" and e["format"] == "cards": out.append((x["t0"], s["title"].replace("*", "")))
    return out


def counted(s): return not isinstance(s.get("n"), str)   # a chapter numbered with text ("+", "11:59") is a bonus or an ending, outside the count


def number(tl, total):
    """Give scenes their place in the video: track numbers, chapter fraction, total length."""
    cards = [x for x in tl if x["s"]["type"] == "card"]; ch = [x for x in tl if x["s"]["type"] == "chapter" and counted(x["s"])]
    codes = max([q["n"] for x in tl for q in code_of(x["s"])], default=0)
    for x in tl: x["s"] = {**x["s"], "_total": total, "_codes": codes}
    for g, ty in ((cards, "card"), (ch, "chapter")):
        for i, x in enumerate(g, 1): x["s"].update(_i=i, _n=len(g), _frac=i / len(g))


def frame(c, e, tl, total, chs, T, W, H):
    k = 0
    for i, x in enumerate(tl):
        if x["t0"] <= T + 1e-6: k = i
    x = tl[k]; s = x["s"]; theme = s.get("theme") or e["theme"]; t = T - x["t0"]
    if e["theme"] == "classic": C.frame(c, e, tl, k, t, at_fn(x["starts"], x["dur"]), T, W, H); return   # the other look: engine/classic.py
    c.drawImage(D.background(theme, W, H), 0, 0); SCENES[s["type"]](c, s, t, at_fn(x["starts"], x["dur"]), theme, W, H, T)
    if e["format"] == "deep":
        cur = [c_ for c_ in chs if c_[0] <= T + 1e-6]; num = [y["t0"] for y in tl if y["s"]["type"] == "chapter" and counted(y["s"])]
        label = e.get("intro_label", "Intro") if not cur else f"{sum(a <= T + 1e-6 for a in num)} of {len(num)}   {cur[-1][1]}" if cur[-1][0] in num else cur[-1][1]
        footer(c, theme, W, H, T, total, label)


def spectrum(x, total):
    """Per-frame bars for the on-screen waveform, mirrored so it reads as sound and not a chart."""
    m = x.mean(1) if x.ndim > 1 else x; n = int(total * FPS); hop = A.SR // FPS; N = 2048; m = np.pad(m, (0, N + hop)); win = np.hanning(N); ed = np.geomspace(3, 260, 33).astype(int); out = np.zeros((n, 32), np.float32)
    for f in range(n): sp = np.abs(np.fft.rfft(m[f * hop:f * hop + N] * win)); out[f] = [sp[a:max(b, a + 1)].mean() for a, b in zip(ed, ed[1:])]
    out = np.log1p(out * 6); out /= np.percentile(out, 98, axis=0) + 1e-6
    for f in range(1, n): out[f] = np.maximum(out[f], out[f - 1] * .82)
    out = np.clip(out, .04, 1); return np.concatenate([out[:, ::-2], out[:, ::2]], 1)


def _render(args):
    e, tl, total, chs, f0, f1, W, H, path, preset, crf = args
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-threads", "1", "-pix_fmt", "yuv420p", "-g", str(FPS * 2), path], stdin=subprocess.PIPE)
    buf = np.zeros((H, W, 4), np.uint8); surf = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType), buf)
    c = surf.getCanvas()
    for f in range(f0, f1): frame(c, e, tl, total, chs, f / FPS, W, H); p.stdin.write(buf.data)
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg failed")
    return path


def still(e, tl, total, chs, T, W, H):
    s = skia.Surface(W, H); frame(s.getCanvas(), e, tl, total, chs, T, W, H); return s.makeImageSnapshot()


def sheet(e, tl, total, chs, W, H, path, times=None, cols=5, tw=None):
    times = times or [x["t0"] + max(x["dur"] - .15, .1) for x in tl]
    tw = tw or (384 if W > H else 220); thh = int(tw * H / W); rows = math.ceil(len(times) / cols)
    s = skia.Surface(cols * tw, rows * thh); c = s.getCanvas()
    for i, T in enumerate(times):
        c.drawImageRect(still(e, tl, total, chs, T, W, H), skia.Rect.MakeXYWH(i % cols * tw, i // cols * thh, tw - 4, thh - 4), D.SAMPLING)
    s.makeImageSnapshot().save(str(path), skia.kPNG)


# ---------- thumbnail ----------
def thumbnail(e, path):
    """Two things only: a huge lit face and a few huge words. Judge it at 246x138, not at full size."""
    if e["theme"] == "classic": C.thumbnail(e, path); return
    W, H = 1280, 720; t = e["thumb"]; theme = t.get("theme", e["theme"]); th = D.THEMES[theme]; s = skia.Surface(W, H); c = s.getCanvas(); c.drawImage(D.background(theme, W, H), 0, 0)
    D.portrait(c, t["wojak"], theme, 24, 24, 620, 672, 9, 0, r=44, fill=t.get("fill", 1.24), pop=True)
    D.draw_text(c, t["title"], 676, 28, 572, 664, "Poppins-Bold", 190, "#ffffff", th["accent"], lead=t.get("lead", 1.05)); s.makeImageSnapshot().save(str(path), skia.kPNG)


def grid(e, path): (C.thumbnail_b if e["theme"] == "classic" else thumbnail_b)(e, path)


# ---------- text outputs ----------
def ts(x, sep=","): h, m = int(x // 3600), int(x // 60) % 60; return f"{h:02d}:{m:02d}:{int(x % 60):02d}{sep}{int(x % 1 * 1000):03d}"
def clock(x): return f"{int(x // 60)}:{int(x % 60):02d}"


def short_description(e):
    m = e["meta"]; return "\n\n".join([m["short_description"].strip(), "Written and animated for this channel, with original music. Characters adapted from the Wojak meme. Narration uses a synthetic voice.", " ".join(m.get("hashtags", []))]).strip()


def write_text(e, tl, total, subs, d):
    if subs:
        out, n = [], 1
        for a, b, txt in subs:
            w = txt.replace("*", "").split(); ch = [w[i:i + 9] for i in range(0, len(w), 9)]; tot = sum(len(" ".join(q)) for q in ch); x = a
            for q in ch:
                y = x + (b - a) * len(" ".join(q)) / tot; out.append(f"{n}\n{ts(x)} --> {ts(y)}\n{' '.join(q)}\n"); n += 1; x = y
        (d / "captions.srt").write_text("\n".join(out))
    chs = [("0:00", "Intro")] + [(clock(x), n) for x, n in chapters(tl, e) if x >= 10]
    m = e["meta"]; parts = [m["description"].strip()]
    if len(chs) >= 3: parts.append("Chapters\n" + "\n".join(f"{a} {b}" for a, b in chs))
    if e.get("sources"): parts.append("Sources\n" + "\n".join(f"- {s}" for s in e["sources"]))
    parts.append(("Written" if e.get("kind") == "story" else "Written, researched") + " and animated for this channel, with original music. Characters adapted from the Wojak meme." + (" Narration uses a synthetic voice." if e["format"] == "deep" else ""))
    parts.append(" ".join(m.get("hashtags", [])))
    (d / "description.txt").write_text("\n\n".join(p for p in parts if p))


# ---------- QA ----------
def qa(e, tl, total, mixd, W, H, name):
    issues = []; D.OVERFLOW.clear()
    chs = chapters(tl, e)
    for x in tl: still(e, tl, total, chs, x["t0"] + max(0, x["dur"] - .1), W, H)
    issues += [f"text does not fit: {t}" for t in dict.fromkeys(D.OVERFLOW)]
    issues += [f"no glyph for: {w}" for w in dict.fromkeys(D.MISSING)]
    bad = {n for x in tl for n in sprite_names(x["s"])} - set(D.NAMES)
    issues += [f"unknown sprite: {b}" for b in bad]
    pts = sorted({round(x["t0"] + t, 2) for x in tl for t, _ in events(x["s"], at_fn(x["starts"], x["dur"]))} | {total})
    gaps = [(b - a, a) for a, b in zip(pts, pts[1:])]; g = max(gaps) if gaps else (0, 0)
    if e["format"] == "deep" and g[0] > 9: issues += [f"static for {q:.1f}s at {clock(a)}" for q, a in gaps if q > 9]
    lu = A.loudness(mixd)
    if abs(lu + 14) > 1.2: issues.append(f"loudness {lu:.1f} LUFS")
    if np.abs(mixd).max() > .99: issues.append("audio clips")
    if e["format"] == "deep" and name == "video" and total < 480 and e.get("kind") != "story": issues.append(f"{clock(total)} is under 8:00, so no mid-roll ads")
    if name == "short" and total > 60: issues.append(f"short is {total:.0f}s")
    for k in e.get("meta", {}).get("titles", []):
        if len(k) > 70: issues.append(f"title over 70 chars: {k}")
    return dict(length=clock(total), seconds=round(total, 1), scenes=len(tl), visual_changes=len(pts), avg_seconds_between_changes=round(total / max(len(pts), 1), 2),
                longest_static=round(g[0], 1), lufs=round(lu, 1), issues=issues)


# ---------- main ----------
def build(ep, short=False, preview=False, frames=None, theme=None, voice=None):
    """voice: try another narrator; its files go to out-<voice>/ so the originals stay put."""
    e = load(ep, theme)
    if voice: e["voice"] = voice
    d = e["dir"]; out = d / (f"out-{voice}" if voice else "out"); out.mkdir(exist_ok=True); name = "short" if short else "video"
    W, H = (1080, 1920) if short else (1920, 1080); t0 = time.time(); subs = []
    if short and e["short"].get("lines"):
        e = {**e, "format": "clip"}; tl, total, vox, subs = plan_clip(e); mk = lambda: deep_music(e, tl, total)
    elif e["format"] == "deep" and not short:
        tl, total, vox, subs = plan_deep(e); mk = lambda: deep_music(e, tl, total)
    else:
        if short: e = {**e, "format": "cards"}
        tl, total, segs, bpm = plan_cards(e, short); vox = None; mk = lambda: A.music(segs, bpm)
    number(tl, total)
    chs = chapters(tl, e)
    if frames: sheet(e, tl, total, chs, W, H, out / f"{name}_frames{'_' + theme if theme else ''}.png", frames, 2, 960); return
    if e["theme"] == "classic": C.warm({n for x in tl for n in sprite_names(x["s"])})   # drawn once, before forking
    else:
        for x in tl:
            for n in sprite_names(x["s"]): D.sprite(n, x["s"].get("theme") or e["theme"])
    fx = [(x["t0"] + t, n) for x in tl for t, n in events(x["s"], at_fn(x["starts"], x["dur"]))]
    mixd = A.mix(vox, mk(), fx, total); D.WAVE = spectrum(vox if vox is not None else mixd, total); sf.write(out / f"{name}.wav", mixd, A.SR)
    sheet(e, tl, total, chs, W, H, out / f"{name}_sheet.png", cols=5 if not short else 6)
    rep = qa(e, tl, total, mixd, W, H, name); (out / f"{name}_report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))
    if not short: thumbnail(e, out / "thumbnail.png"); write_text(e, tl, total, subs, out)
    if not short and e.get("thumb_b"): grid(e, out / "thumbnail_b.png")
    if preview: return rep
    n = int(total * FPS); N = os.cpu_count(); parts = N * 3; cut = [n * i // parts for i in range(parts + 1)]; tmp = out / f"tmp_{name}"; tmp.mkdir(exist_ok=True)
    jobs = [(e, tl, total, chs, cut[i], cut[i + 1], W, H, str(tmp / f"{i:03d}.mp4"), "veryfast", 19) for i in range(parts)]
    with mp.get_context("fork").Pool(N) as pool: files = pool.map(_render, jobs, chunksize=1)
    (tmp / "l.txt").write_text("\n".join(f"file '{Path(f).resolve()}'" for f in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "l.txt"), "-i", str(out / f"{name}.wav"), "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", str(out / f"{name}.mp4")], check=True)
    shutil.rmtree(tmp); (out / f"{name}.wav").unlink()
    print(f"{out / (name + '.mp4')}  {total:.0f}s of video in {time.time() - t0:.0f}s"); return rep


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("episode"); p.add_argument("--short", action="store_true"); p.add_argument("--preview", action="store_true"); p.add_argument("--frames"); p.add_argument("--theme"); p.add_argument("--voice"); p.add_argument("--thumb-b", action="store_true")
    a = p.parse_args()
    if a.thumb_b: e = load(a.episode, a.theme); (e["dir"] / "out").mkdir(exist_ok=True); grid(e, e["dir"] / "out/thumbnail_b.png"); sys.exit()
    build(a.episode, a.short, a.preview, [float(x) for x in a.frames.split(",")] if a.frames else None, a.theme, a.voice)
