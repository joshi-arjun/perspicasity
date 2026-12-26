import argparse
import json
import random
import subprocess
import time
from pathlib import Path
import numpy as np
import pyautogui
from PIL import Image
from scipy.ndimage import label

# Slam mouse to top-left corner at ANY time to emergency-stop
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.25

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "raw_sprites"
FINAL_DIR = BASE_DIR / "assets" / "wojaks"
BASE_WOJAK = BASE_DIR / "base_wojak.png"
PROMPTS_FILE = BASE_DIR / "prompts_50.json"
COORDS_FILE = BASE_DIR / "coords.json"
MANIFEST_FILE = FINAL_DIR / "manifest.json"


def copy_text(text: str):
    subprocess.run(
        ["xclip", "-selection", "clipboard"],
        input=text.encode(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=5,
        check=True,
    )


def copy_image(img_path: Path):
    subprocess.run(
        ["xclip", "-selection", "clipboard", "-t", "image/png", "-i", str(img_path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=5,
        check=True,
    )


def remove_outer_white_bg(img: Image.Image) -> Image.Image:
    img = img.convert("RGBA")
    arr = np.array(img)
    if np.mean(arr[:, :, 3] < 250) > 0.05:
        bbox = img.getbbox()
        return img.crop(bbox) if bbox else img

    is_light = (arr[:, :, 0] > 225) & (arr[:, :, 1] > 225) & (arr[:, :, 2] > 225)
    labeled, _ = label(is_light)
    border_labels = (
        set(np.unique(labeled[0, :]))
        | set(np.unique(labeled[-1, :]))
        | set(np.unique(labeled[:, 0]))
        | set(np.unique(labeled[:, -1]))
    )
    border_labels.discard(0)
    arr[np.isin(labeled, list(border_labels)), 3] = 0
    cleaned = Image.fromarray(arr, "RGBA")
    bbox = cleaned.getbbox()
    return cleaned.crop(bbox) if bbox else cleaned


def calibrate():
    print("=== CALIBRATION MODE ===")
    print("Keep your Gemini sidebar open so 'New chat' is visible.")
    print("Generate 1 test image in a fresh chat first so the prompt bubble is visible.\n")

    targets = [
        ("new_chat", "1) Hover mouse over [New chat] on the left sidebar and press ENTER"),
        ("msg_box_new", "2) On a New Chat ('Where should we start?'), hover over [Ask Gemini] in the CENTER and press ENTER"),
        ("msg_box_chat", "3) In an ACTIVE CHAT (with an image), hover over [Describe your image] at the BOTTOM and press ENTER"),
        ("prompt_bubble", "4) Hover mouse over your [Prompt bubble] at the top-right of the chat and press ENTER"),
    ]
    coords = {}
    for key, instructions in targets:
        input(f"{instructions}...")
        pos = pyautogui.position()
        coords[key] = [pos.x, pos.y]
        print(f"   Recorded {key} -> {coords[key]}")

    COORDS_FILE.write_text(json.dumps(coords, indent=2))
    print(f"\nSaved all 4 coordinates to {COORDS_FILE}!")


def wait_for_download(before: set[Path], timeout: float = 20.0) -> Path | None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(0.5)
        current = {
            p for p in RAW_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        }
        new_files = sorted(current - before, key=lambda p: p.stat().st_mtime)
        if new_files:
            time.sleep(0.7)
            return new_files[-1]
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--calibrate", action="store_true", help="Record screen coordinates for Gemini UI")
    parser.add_argument("--wait", type=float, default=24.0, help="Seconds to wait for Nano Banana to render")
    parser.add_argument("--tabs", type=int, default=5, help="Number of Tab presses from prompt bubble to 3-dots")
    parser.add_argument("--with-dialog", action="store_true", help="Press Enter if Chrome asks where to save")
    parser.add_argument("--keep-bg", action="store_true", help="Skip automatic white/cream background removal")
    parser.add_argument("--reset-chat-every", type=int, default=1, help="Keep 1 so prompt_bubble is always at the top")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_DIR.mkdir(parents=True, exist_ok=True)

    if args.calibrate:
        calibrate()
        return

    assert COORDS_FILE.exists(), "Run 'python3 auto_gui_sprites.py --calibrate' first!"
    assert PROMPTS_FILE.exists(), "Run 'python3 make_50_prompts.py' first!"

    coords = json.loads(COORDS_FILE.read_text())
    prompts = json.loads(PROMPTS_FILE.read_text())
    manifest = json.loads(MANIFEST_FILE.read_text()) if MANIFEST_FILE.exists() else {}

    print("Switch to your open Gemini Chrome window and CLICK inside it now!")
    for s in range(8, 0, -1):
        print(f"  Starting in {s}...", end="\r", flush=True)
        time.sleep(1)
    print("\nRunning! (Slam mouse to TOP-LEFT corner anytime to abort)")

    generated_in_chat = 0
    for idx, item in enumerate(prompts, 1):
        label_name = item["label"]
        final_path = FINAL_DIR / f"{label_name}.png"
        if final_path.exists():
            print(f"[{idx}/{len(prompts)}] Skipping {label_name} (already in assets/wojaks)")
            continue

        is_fresh_chat = args.reset_chat_every > 0 and (generated_in_chat == 0 or generated_in_chat >= args.reset_chat_every)

        if is_fresh_chat:
            print(f"\n[*] Clicking New chat & attaching {BASE_WOJAK.name}...")
            pyautogui.click(*coords["new_chat"])
            time.sleep(1.5)
            pyautogui.click(*coords["msg_box_new"])
            time.sleep(0.3)
            if BASE_WOJAK.exists():
                copy_image(BASE_WOJAK)
                pyautogui.hotkey("ctrl", "v")
                time.sleep(2.2)
            generated_in_chat = 0
        else:
            pyautogui.click(*coords["msg_box_chat"])
            time.sleep(0.3)

        print(f"[{idx}/{len(prompts)}] Prompting: {label_name}...")
        copy_text(item["prompt"])
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.4)
        pyautogui.press("enter")

        print(f"  -> Waiting {args.wait}s for image generation...")
        time.sleep(args.wait)

        before = {p for p in RAW_DIR.iterdir() if p.is_file()}

        # Click prompt bubble -> Tab 5x to 3-dots -> Enter (menu) -> Enter (Download)
        pyautogui.click(*coords["prompt_bubble"])
        time.sleep(0.3)
        pyautogui.press("tab", presses=args.tabs, interval=0.18)
        time.sleep(0.35)
        pyautogui.press("enter")
        time.sleep(0.6)
        pyautogui.press("enter")

        if args.with_dialog:
            time.sleep(1.5)
            pyautogui.press("enter")

        raw_file = wait_for_download(before, timeout=20.0)
        if not raw_file:
            print(f"  [!] No new file appeared in {RAW_DIR} for {label_name}. Stopping safely.")
            break

        img = Image.open(raw_file)
        if not args.keep_bg:
            img = remove_outer_white_bg(img)
        img.save(final_path)

        manifest[label_name] = item["best_for"]
        MANIFEST_FILE.write_text(json.dumps(manifest, indent=2))
        generated_in_chat += 1
        print(f"  [SAVED] -> {final_path}")

        time.sleep(random.uniform(10.0, 16.0))

    print("\nFinished! Ready to run: python3 agent_pipeline.py")


if __name__ == "__main__":
    main()