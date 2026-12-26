import difflib
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

# ---------------- CONFIG ----------------
WIDTH, HEIGHT = 1920, 1080
TOP_BAR_H = 270           # Top 25% black header
CARD_DURATION = 5.0       # Exact 5s cadence per card
NUM_CARDS = 30            # 30 * 5s + 1s intro = 2:31 video

GEMINI_MODEL = "gemini-flash-latest"
OLLAMA_MODEL = "qwen2.5:7b"

ASSETS_WOJAKS = Path("assets/wojaks")
ASSETS_MUSIC = Path("assets/music")
OUT_DIR = Path("output")
HISTORY_FILE = Path("used_rules.json")


def get_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def extract_json(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    return json.loads(match.group(0) if match else cleaned)


# ---------------- LLM ROUTER (Gemini -> Groq -> Ollama) ----------------
def list_gemini_models(api_key: str) -> list[str]:
    r = requests.get(
        "https://generativelanguage.googleapis.com/v1beta/models",
        headers={"X-goog-api-key": api_key},
        timeout=30,
    )
    if not r.ok:
        return []
    skip = ("image", "tts", "audio", "robotics", "computer-use", "embedding")
    models = [
        m["name"].replace("models/", "")
        for m in r.json().get("models", [])
        if "generateContent" in m.get("supportedGenerationMethods", [])
        and "gemini" in m["name"]
        and not any(s in m["name"].lower() for s in skip)
    ]
    models.sort(key=lambda m: (0 if "lite" in m else (1 if "flash" in m else 2), m))
    return models


def list_groq_models(api_key: str) -> list[str]:
    r = requests.get(
        "https://api.groq.com/openai/v1/models",
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=30,
    )
    if not r.ok:
        raise RuntimeError(f"Groq model check failed ({r.status_code}): {r.text}")
    skip = ("whisper", "tts", "guard", "playai", "orpheus", "embed", "compound", "allam")
    models = [
        m["id"]
        for m in r.json().get("data", [])
        if m.get("active", True) and not any(s in m["id"].lower() for s in skip)
    ]

    def rank(m: str):
        ml = m.lower()
        if any(k in ml for k in ("70b", "120b", "qwen", "llama-4", "gpt-oss")):
            return (0, ml)
        if "8b" in ml or "instant" in ml:
            return (2, ml)
        return (1, ml)

    models.sort(key=rank)
    return models


def call_llm(prompt: str) -> dict:
    gemini_key = os.getenv("GEMINI_API_KEY")
    groq_key = os.getenv("GROQ_API_KEY")

    if gemini_key:
        candidates = [GEMINI_MODEL] + [m for m in list_gemini_models(gemini_key) if m != GEMINI_MODEL]
        last_err = None
        for model in candidates[:8]:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            headers = {"Content-Type": "application/json", "X-goog-api-key": gemini_key}
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            }
            for attempt in range(3):
                r = requests.post(url, headers=headers, json=payload, timeout=120)
                if r.status_code in (429, 503):
                    print(f"  [!] Gemini {model} busy ({r.status_code}), retrying...")
                    time.sleep(3 * (attempt + 1))
                    last_err = r.text
                    continue
                if r.status_code == 404:
                    last_err = r.text
                    break
                if not r.ok:
                    raise RuntimeError(f"Gemini error ({r.status_code}): {r.text}")
                try:
                    return extract_json(r.json()["candidates"][0]["content"]["parts"][0]["text"])
                except json.JSONDecodeError as e:
                    last_err = str(e)
                    break
        raise RuntimeError(f"All Gemini attempts failed. Last error: {last_err}")

    elif groq_key:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {groq_key}"}
        models = list_groq_models(groq_key)
        last_err = None
        for model in models[:6]:
            for attempt in range(2):
                payload = {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"},
                }
                r = requests.post(url, headers=headers, json=payload, timeout=120)
                if r.status_code == 400 and ("response_format" in r.text or "json_validate_failed" in r.text):
                    payload.pop("response_format", None)
                    r = requests.post(url, headers=headers, json=payload, timeout=120)

                if r.status_code in (429, 503):
                    print(f"  [!] Groq {model} rate-limited ({r.status_code}), waiting 5s...")
                    time.sleep(5)
                    last_err = r.text
                    continue
                if r.status_code in (400, 404):
                    print(f"  [!] Groq {model} skipped ({r.status_code}), trying next...")
                    last_err = r.text
                    break
                if not r.ok:
                    raise RuntimeError(f"Groq error ({r.status_code}): {r.text}")

                text = r.json()["choices"][0]["message"]["content"]
                try:
                    return extract_json(text)
                except json.JSONDecodeError as e:
                    print(f"  [!] Groq {model} returned invalid JSON, trying next...")
                    last_err = str(e)
                    break
        raise RuntimeError(f"All Groq models failed. Last error: {last_err}")

    else:
        try:
            r = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "format": "json"},
                timeout=180,
            )
            r.raise_for_status()
            return extract_json(r.json()["response"])
        except requests.exceptions.ConnectionError:
            raise RuntimeError(
                "No GEMINI_API_KEY or GROQ_API_KEY found, and local Ollama is not running on localhost:11434."
            )


# ---------------- AGENT 1: WRITER ----------------
def writer_agent(topic: str, sprite_guide: dict[str, str], used_titles: list[str]) -> list[dict]:
    guide_text = "\n".join([f'- "{k}": {v}' for k, v in sprite_guide.items()])
    prompt = f"""
You are a viral YouTube scriptwriter creating a rapid-fire silent text video on "{topic}".
The hook taps into people wanting actionable psychology/life "cheat codes" and rules.

Return ONLY valid JSON: {{"cards": [...]}} with EXACTLY {NUM_CARDS} unique cards.
Each card object must contain:
- "title": 2-5 words (e.g. "The 2-Minute Rule", "The Boredom Cheat Code").
- "body": 10-18 words, max 120 characters. Sharp, relatable, zero fluff.
- "wojak": Exact key from the SPRITE GUIDE below whose mood best fits the card.
  Spread selections across many different sprites.

SPRITE GUIDE:
{guide_text}

Do NOT reuse any of these previous titles: {used_titles[-100:]}
"""
    return call_llm(prompt).get("cards", [])


# ---------------- AGENT 2: CRITIC / QA ----------------
def match_wojak(raw_tag: str, wojak_tags: list[str]) -> str:
    tag = raw_tag.strip().lower().replace(" ", "_")
    if tag in wojak_tags:
        return tag
    # Fuzzy string match or shared word overlap
    close = difflib.get_close_matches(tag, wojak_tags, n=1, cutoff=0.45)
    if close:
        return close[0]
    words = set(tag.split("_"))
    best = max(wojak_tags, key=lambda t: len(words & set(t.split("_"))))
    if words & set(best.split("_")):
        return best
    return random.choice(wojak_tags)


def critic_agent(cards: list[dict], wojak_tags: list[str]) -> list[dict]:
    valid, bad = [], []
    for c in cards:
        title = str(c.get("title", "")).strip()
        body = str(c.get("body", "")).strip()
        raw_wojak = str(c.get("wojak", "")).strip()

        if 1 <= len(title.split()) <= 7 and 5 <= len(body.split()) <= 26 and len(body) <= 155:
            valid.append({
                "title": title,
                "body": body,
                "wojak": match_wojak(raw_wojak, wojak_tags),
            })
        else:
            bad.append(c)

    # Only spend an extra API call if too few valid cards came back
    if bad and len(valid) < NUM_CARDS:
        needed = NUM_CARDS - len(valid)
        print(f"  [*] Repairing {min(len(bad), needed)} card(s)...")
        time.sleep(3)
        fix_prompt = f"""
Fix these cards so each has:
- "title": 2-5 words
- "body": 10-18 words (under 120 chars)
- "wojak": strictly one of {wojak_tags}
Return ONLY valid JSON {{"cards": [...]}}:
{json.dumps(bad[:needed])}
"""
        try:
            for c in call_llm(fix_prompt).get("cards", []):
                title = str(c.get("title", "")).strip()
                body = str(c.get("body", "")).strip()
                if title and body:
                    valid.append({
                        "title": title,
                        "body": body[:155],
                        "wojak": match_wojak(str(c.get("wojak", "")), wojak_tags),
                    })
        except Exception as e:
            print(f"  [!] Repair skipped ({e}); continuing with {len(valid)} valid cards.")

    while len(valid) < NUM_CARDS and valid:
        valid.append(random.choice(valid).copy())

    # Cooldown window so sprites don't repeat close together
    recent = []
    cooldown = min(10, max(1, len(wojak_tags) - 1))
    for c in valid[:NUM_CARDS]:
        if c["wojak"] in recent and len(wojak_tags) > len(recent):
            choices = [w for w in wojak_tags if w not in recent]
            if choices:
                c["wojak"] = random.choice(choices)
        recent.append(c["wojak"])
        if len(recent) > cooldown:
            recent.pop(0)

    return valid[:NUM_CARDS]


# ---------------- RENDERERS (PILLOW) ----------------
def make_smpte_intro(out_path: Path):
    img = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    top_colors = [(192, 192, 192), (192, 192, 0), (0, 192, 192), (0, 192, 0), (192, 0, 192), (192, 0, 0), (0, 0, 192)]
    bar_w = WIDTH // len(top_colors)
    for i, col in enumerate(top_colors):
        draw.rectangle([i * bar_w, 0, (i + 1) * bar_w, int(HEIGHT * 0.67)], fill=col)
    bot_colors = [(0, 33, 76), (255, 255, 255), (50, 0, 106), (19, 19, 19), (9, 9, 9), (29, 29, 29)]
    bw2 = WIDTH // len(bot_colors)
    for i, col in enumerate(bot_colors):
        draw.rectangle([i * bw2, int(HEIGHT * 0.75), (i + 1) * bw2, HEIGHT], fill=col)
    img.save(out_path)


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words, lines, cur = text.split(), [], []
    for w in words:
        test = " ".join(cur + [w])
        bbox = font.getbbox(test)
        if (bbox[2] - bbox[0]) <= max_width:
            cur.append(w)
        else:
            if cur:
                lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def render_card(card: dict, wojak_map: dict[str, Path], out_path: Path):
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (255, 255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    # Top 25% Black Header
    draw.rectangle([0, 0, WIDTH, TOP_BAR_H], fill=(0, 0, 0, 255))
    title_size = 94
    title_font = get_font(title_size)
    while (title_font.getbbox(card["title"])[2] - title_font.getbbox(card["title"])[0]) > WIDTH - 140 and title_size > 50:
        title_size -= 4
        title_font = get_font(title_size)

    tb = title_font.getbbox(card["title"])
    tx = (WIDTH - (tb[2] - tb[0])) // 2 - tb[0]
    ty = (TOP_BAR_H - (tb[3] - tb[1])) // 2 - tb[1]
    draw.text((tx, ty), card["title"], font=title_font, fill=(255, 255, 255, 255))

    # Bottom-Left Wojak
    w_img = Image.open(wojak_map[card["wojak"]]).convert("RGBA")
    max_w, max_h = 660, HEIGHT - TOP_BAR_H - 40
    scale = min(max_w / w_img.width, max_h / w_img.height)
    new_size = (int(w_img.width * scale), int(w_img.height * scale))
    w_img = w_img.resize(new_size, Image.Resampling.LANCZOS)
    canvas.alpha_composite(w_img, (0, HEIGHT - new_size[1]))

    # Right-Side Body Text
    body_font = get_font(48)
    text_x = 700
    area_w = WIDTH - text_x - 110
    lines = wrap_text(card["body"], body_font, area_w)
    line_h = 66
    start_y = TOP_BAR_H + ((HEIGHT - TOP_BAR_H) - len(lines) * line_h) // 2

    for idx, line in enumerate(lines):
        lb = body_font.getbbox(line)
        lx = text_x + (area_w - (lb[2] - lb[0])) // 2 - lb[0]
        draw.text((lx, start_y + idx * line_h), line, font=body_font, fill=(17, 17, 17, 255))

    canvas.convert("RGB").save(out_path)


# ---------------- FFMPEG ASSEMBLY ----------------
def get_duration(audio_path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)
    ]).decode().strip()
    return float(out)


def build_video(cards: list[dict], wojak_map: dict[str, Path], music_files: list[Path], out_video: Path):
    temp = OUT_DIR / "tmp"
    temp.mkdir(parents=True, exist_ok=True)
    segments = []

    # 1s SMPTE Intro Segment
    intro_img = temp / "intro.png"
    intro_seg = temp / "seg_000.mp4"
    make_smpte_intro(intro_img)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-i", str(intro_img),
        "-f", "lavfi", "-t", "1.0", "-i", "anoisesrc=color=pink:amplitude=0.12",
        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", str(intro_seg)
    ], check=True)
    segments.append(intro_seg)

    prev_track = None
    for i, card in enumerate(cards, start=1):
        card_img = temp / f"card_{i:03d}.png"
        card_seg = temp / f"seg_{i:03d}.mp4"
        render_card(card, wojak_map, card_img)

        if i == 1:
            Image.open(card_img).save(OUT_DIR / "thumbnail.png")

        choices = [m for m in music_files if m != prev_track] or music_files
        track = random.choice(choices)
        prev_track = track
        dur = get_duration(track)

        audio_input = (
            ["-stream_loop", "-1", "-i", str(track)]
            if dur < CARD_DURATION + 0.5
            else ["-ss", str(round(random.uniform(0, dur - CARD_DURATION - 0.5), 2)), "-i", str(track)]
        )

        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-i", str(card_img),
            *audio_input, "-t", str(CARD_DURATION),
            "-af", f"afade=t=in:st=0:d=0.03,afade=t=out:st={CARD_DURATION - 0.03}:d=0.03,volume=0.8,aresample=44100",
            "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest", str(card_seg)
        ], check=True)
        segments.append(card_seg)

    concat_txt = temp / "concat.txt"
    lines = []
    for s in segments:
        p = s.resolve().as_posix().replace("'", "'\\''")
        lines.append(f"file '{p}'")
    concat_txt.write_text("\n".join(lines))

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(out_video)
    ], check=True)


# ---------------- MAIN ----------------
def run_pipeline(topic: str):
    OUT_DIR.mkdir(exist_ok=True)
    wojak_map = {p.stem: p for p in ASSETS_WOJAKS.glob("*.png")}
    music_files = [p for p in ASSETS_MUSIC.iterdir() if p.suffix.lower() in {".mp3", ".wav", ".m4a"}]
    assert wojak_map, "No PNGs found in assets/wojaks/"
    assert music_files, "No audio files found in assets/music/"

    manifest_path = ASSETS_WOJAKS / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    sprite_guide = {k: manifest.get(k, k.replace("_", " ")) for k in wojak_map.keys()}

    used = json.loads(HISTORY_FILE.read_text()) if HISTORY_FILE.exists() else []

    print(f"[1/4] Generating {NUM_CARDS} rules for '{topic}'...")
    raw_cards = writer_agent(topic, sprite_guide, used)

    print("[2/4] Critic Agent reviewing & matching sprites...")
    cards = critic_agent(raw_cards, list(wojak_map.keys()))

    print("[3/4] Rendering frames & assembling video...")
    slug = re.sub(r"[^a-z0-9_]+", "_", topic.lower()).strip("_")
    out_mp4 = OUT_DIR / f"{slug}.mp4"
    build_video(cards, wojak_map, music_files, out_mp4)

    chapters = ["00:00 Intro"] + [
        f"{int((1 + i * 5) // 60):02d}:{int((1 + i * 5) % 60):02d} {c['title']}"
        for i, c in enumerate(cards)
    ]
    (OUT_DIR / "chapters.txt").write_text("\n".join(chapters))
    HISTORY_FILE.write_text(json.dumps(used + [c["title"] for c in cards], indent=2))

    print(
        f"[4/4] Finished!\n"
        f"- Video:      {out_mp4}\n"
        f"- Thumbnail:  {OUT_DIR / 'thumbnail.png'}\n"
        f"- Timestamps: {OUT_DIR / 'chapters.txt'}"
    )


if __name__ == "__main__":
    topic_arg = " ".join(sys.argv[1:]).strip() or "Life Cheat Codes Nobody Tells You"
    run_pipeline(topic_arg)