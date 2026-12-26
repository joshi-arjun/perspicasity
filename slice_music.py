import argparse
import re
import subprocess
from pathlib import Path

AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}


def get_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ]).decode().strip()
    return float(out)


def main():
    parser = argparse.ArgumentParser(description="Slice & volume-normalize full songs into background clips.")
    parser.add_argument("src_dir", nargs="?", type=Path, default=Path("raw_songs"), help="Folder with full songs")
    parser.add_argument("--out-dir", type=Path, default=Path("assets/music"), help="Output folder for slices")
    parser.add_argument("--slice-len", type=float, default=20.0, help="Length of each clip in seconds")
    parser.add_argument("--trim-edges", type=float, default=12.0, help="Seconds to skip at start/end of long songs")
    args = parser.parse_args()

    if not args.src_dir.exists():
        raise FileNotFoundError(f"Source folder not found: {args.src_dir}")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in args.src_dir.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS)
    if not files:
        raise RuntimeError(f"No audio files found in {args.src_dir}/")

    total_clips = 0
    for f in files:
        try:
            dur = get_duration(f)
        except Exception as e:
            print(f"[!] Skipping {f.name} (could not read duration): {e}")
            continue

        if dur < 5.5:
            print(f"[!] Skipping {f.name} (too short: {dur:.1f}s)")
            continue

        safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", f.stem).strip("_") or "track"

        # Skip quiet intro/outro on full-length songs
        if dur > args.slice_len + (args.trim_edges * 2):
            pos = args.trim_edges
            end_limit = dur - args.trim_edges
        else:
            pos = 0.0
            end_limit = dur

        print(f"Slicing {f.name} ({dur:.0f}s)...")
        part = 1
        while pos + 5.5 <= end_limit:
            clip_dur = min(args.slice_len, end_limit - pos)
            if clip_dur < args.slice_len and part > 1:
                break  # Avoid tiny trailing leftover fragment

            out = args.out_dir / f"{safe_name}_part{part:02d}.mp3"
            try:
                subprocess.run([
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-ss", f"{pos:.2f}", "-t", f"{clip_dur:.2f}", "-i", str(f),
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100", "-ac", "2", str(out)
                ], check=True)
                total_clips += 1
            except subprocess.CalledProcessError as e:
                print(f"  [!] Failed {out.name}: {e}")

            pos += args.slice_len
            part += 1

    print(f"\nDone! Created {total_clips} normalized clips from {len(files)} song(s) in {args.out_dir}/")


if __name__ == "__main__":
    main()