import json
import shutil
import subprocess
import time
from pathlib import Path

PROMPTS = json.loads(Path("prompts_50.json").read_text())
DOWNLOADS = Path.home() / "Downloads"
OUT_DIR = Path("raw_sprites")
OUT_DIR.mkdir(exist_ok=True)


def copy_to_clipboard(text: str):
    for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"]):
        try:
            subprocess.run(cmd, input=text.encode(), check=True)
            return True
        except FileNotFoundError:
            continue
    return False


def wait_for_new_download(before: set[Path]) -> Path:
    while True:
        time.sleep(0.6)
        current = {
            p for p in DOWNLOADS.iterdir()
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        }
        new_files = sorted(current - before, key=lambda p: p.stat().st_mtime)
        if new_files:
            newest = new_files[-1]
            # Wait briefly to ensure Chrome finished writing the file
            time.sleep(0.5)
            return newest


def main():
    for i, item in enumerate(PROMPTS, 1):
        label = item["label"]
        dest = OUT_DIR / f"{label}.png"
        if dest.exists():
            print(f"[{i}/{len(PROMPTS)}] Skip {label} (already saved)")
            continue

        copied = copy_to_clipboard(item["prompt"])
        print(f"\n[{i}/{len(PROMPTS)}] {label}")
        print("  -> Prompt COPIED to clipboard!" if copied else f"  Prompt: {item['prompt']}")
        print("  -> Paste in Nano Banana & click Download (start a New Chat every ~4 images)...")

        before = {p for p in DOWNLOADS.iterdir() if p.is_file()}
        downloaded = wait_for_new_download(before)
        shutil.move(str(downloaded), str(dest))
        print(f"  [SAVED] -> {dest}")


if __name__ == "__main__":
    main()