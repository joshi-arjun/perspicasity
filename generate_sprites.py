import argparse
import base64
import os
import time
from io import BytesIO
from pathlib import Path
import requests
from PIL import Image

BASE_IMAGE = Path("base_wojak.png")
OUT_DIR = Path("raw_sprites")

MODELS = {
    "dev": "@cf/black-forest-labs/flux-2-dev",
    "klein-9b": "@cf/black-forest-labs/flux-2-klein-9b",
    "klein-4b": "@cf/black-forest-labs/flux-2-klein-4b",
}

EDIT_PROMPTS = {
    "tired_dark_circles": "Edit the Wojak character in image 0 to look exhausted and sleep deprived, adding heavy dark purple bags under droopy half-closed eyes and light stubble, keeping the exact same crude MS Paint Wojak line art style and pure flat solid white background, facing right",
    "smug_shades": "Edit the Wojak character in image 0 to wear round black sunglasses, messy brown hair, and a collared plaid shirt with a slight confident smirk, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "doomer_hoodie": "Edit the Wojak character in image 0 to wear a black zip-up hoodie with the hood up, shadowed tired eyes, and a short dark scruffy beard with a melancholic stoic expression, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "angry_crying": "Edit the Wojak character in image 0 to look very angry and crying, with a bright red face, clenched gritted teeth, and blue tears streaming down, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "thinking_chin": "Edit the Wojak character in image 0 to squint thoughtfully with one crudely drawn hand resting on his chin and a raised eyebrow, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "glasses_analytical": "Edit the Wojak character in image 0 to wear neat rectangular eyeglasses and a plain collared shirt with a serious focused expression, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "happy_smiling": "Edit the Wojak character in image 0 to have a big warm genuine happy smile and cheerful eyes, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "anxious_sweating": "Edit the Wojak character in image 0 to look nervous and worried with wide tense eyes, a tight awkward smile, and comic stress lines on his forehead, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "stoic_bearded": "Edit the Wojak character in image 0 into an older stoic version with a gray-streaked beard, dark sunglasses, and a classic brown fedora hat, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
    "drained_overwhelmed": "Edit the Wojak character in image 0 to look completely drained and overwhelmed with a tired wrinkled brow and hollow wide staring eyes, keeping the exact same MS Paint Wojak line art style and pure flat solid white background, facing right",
}


def prepare_ref_png(path: Path) -> bytes:
    """Flatten onto a clean 768x768 pure white PNG so transparent edges don't turn black."""
    img = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", (768, 768), (255, 255, 255, 255))
    img.thumbnail((680, 680), Image.Resampling.LANCZOS)
    bg.alpha_composite(img, ((768 - img.width) // 2, 768 - img.height))
    buf = BytesIO()
    bg.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def generate_edit(model_id: str, prompt: str, ref_bytes: bytes, out_path: Path):
    acc_id = os.environ["CF_ACCOUNT_ID"]
    token = os.environ["CF_API_TOKEN"]
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc_id}/ai/run/{model_id}"

    r = requests.post(
        url,
        headers={"Authorization": f"Bearer {token}"},
        data={"prompt": prompt},
        files={"input_image_0": ("base_wojak.png", ref_bytes, "image/png")},
        timeout=120,
    )
    if not r.ok:
        raise RuntimeError(f"Cloudflare error ({r.status_code}): {r.text}")

    ctype = r.headers.get("content-type", "")
    if "application/json" in ctype:
        b64 = r.json()["result"]["image"]
        out_path.write_bytes(base64.b64decode(b64))
    else:
        out_path.write_bytes(r.content)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=list(MODELS.keys()), default="klein-9b",
                        help="klein-9b / klein-4b use fewer free daily Neurons; dev is highest quality")
    parser.add_argument("--only", nargs="+", help="Test specific expressions (e.g. --only doomer_hoodie)")
    args = parser.parse_args()

    assert BASE_IMAGE.exists(), "Save a neutral Wojak image to ~/npc-channel/base_wojak.png first!"
    assert os.getenv("CF_ACCOUNT_ID") and os.getenv("CF_API_TOKEN"), "Export CF_ACCOUNT_ID and CF_API_TOKEN!"

    OUT_DIR.mkdir(exist_ok=True)
    ref_bytes = prepare_ref_png(BASE_IMAGE)
    model_id = MODELS[args.model]

    targets = {k: EDIT_PROMPTS[k] for k in args.only} if args.only else EDIT_PROMPTS
    print(f"Editing {len(targets)} sprite(s) using {model_id}...")

    for idx, (name, prompt) in enumerate(targets.items(), 1):
        print(f"  [{idx}/{len(targets)}] Generating {name}...")
        try:
            generate_edit(model_id, prompt, ref_bytes, OUT_DIR / f"{name}.png")
        except Exception as e:
            print(f"  [!] Failed {name}: {e}")
        if idx < len(targets):
            time.sleep(2)

    print("\nDone! Inspect raw_sprites/, copy base_wojak.png to raw_sprites/neutral.png, then run: python3 ingest_sprites.py")


if __name__ == "__main__":
    main()