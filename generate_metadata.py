import re
import sys
import time
from pathlib import Path
from agent_pipeline import OUT_DIR, call_llm


def format_tags(raw_tags, max_chars: int = 480) -> str:
    if isinstance(raw_tags, str):
        items = [t.strip() for t in raw_tags.split(",") if t.strip()]
    elif isinstance(raw_tags, list):
        items = [str(t).strip() for t in raw_tags if str(t).strip()]
    else:
        items = []

    seen = set()
    final, length = [], 0
    for tag in items:
        low = tag.lower()
        if low in seen:
            continue
        seen.add(low)
        add_len = len(tag) + (2 if final else 0)
        if length + add_len > max_chars:
            break
        final.append(tag)
        length += add_len
    return ", ".join(final)


def generate_metadata(topic: str, chapters_path: Path = OUT_DIR / "chapters.txt", used_tracks: list[str] | None = None):
    OUT_DIR.mkdir(exist_ok=True)
    chapters_text = chapters_path.read_text().strip() if chapters_path.exists() else ""

    prompt = f"""
You are a YouTube packaging & SEO strategist for a viral faceless Wojak/observational channel (similar to "npc observer").
Video Topic: "{topic}"

Video Chapters inside this video:
{chapters_text}

Return ONLY valid JSON with:
1. "titles": list of 5 high-CTR YouTube titles (under 68 characters each). Mix styles:
   - "... be like..." (curiosity/meme style)
   - "30 ... Nobody Tells You" (FOMO/cheat-code style)
   - Punchy observational hook
2. "hook_paragraph": 2-3 punchy sentences for the top of the YouTube description (include main keywords naturally, no clickbait spam).
3. "hashtags": list of 3 short hashtags (e.g. ["#lifelessons", "#psychology", "#selfimprovement"]).
4. "tags": list of 18-25 relevant YouTube tags (mix broad tags like "wojak", "life cheat codes", "psychology tricks" with specific phrases from the chapters).
"""
    time.sleep(2)
    data = call_llm(prompt)

    titles = [str(t).strip() for t in data.get("titles", [])][:5]
    hook = str(data.get("hook_paragraph", "")).strip()
    hashtags = " ".join(str(h).strip() for h in data.get("hashtags", [])[:3])
    tags_str = format_tags(data.get("tags", []), max_chars=480)

    sections = [
        "=== TITLE OPTIONS (Pick 1) ===",
        *[f"{i}. {t}" for i, t in enumerate(titles, 1)],
        "",
        "=== DESCRIPTION (Copy & Paste) ===",
        hook,
        "",
    ]

    if chapters_text:
        sections += ["Timestamps:", chapters_text, ""]

    if used_tracks:
        unique_songs = sorted({re.sub(r"_part\d+$", "", Path(t).stem) for t in used_tracks})
        sections += ["Music Used (check NCS attribution if required):", *[f"- {s}" for s in unique_songs], ""]

    if hashtags:
        sections += [hashtags, ""]

    sections += [
        f"=== TAGS ({len(tags_str)}/500 chars) ===",
        tags_str,
    ]

    out_file = OUT_DIR / "youtube_metadata.txt"
    out_file.write_text("\n".join(sections))
    print(f"Saved YouTube titles, description & tags to {out_file}")
    return out_file


if __name__ == "__main__":
    topic_arg = " ".join(sys.argv[1:]).strip() or "Life Cheat Codes Nobody Tells You"
    generate_metadata(topic_arg)