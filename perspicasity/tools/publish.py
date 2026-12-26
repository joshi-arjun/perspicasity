"""Render and upload everything in data/queue.json that is due soon. Runs in GitHub Actions.

Uploads are PRIVATE with a scheduled time, so there is always a window to watch or cancel in YouTube Studio.
  python -m tools.publish            upload what is due in the next 48 h
  python -m tools.publish --dry-run  show what would happen, touch nothing
"""
import argparse, datetime as dt, json, os
from pathlib import Path

ROOT = Path(__file__).parent.parent; Q = ROOT / "data/queue.json"; UTC = dt.timezone.utc
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl", "https://www.googleapis.com/auth/yt-analytics.readonly"]


def creds():
    from google.oauth2.credentials import Credentials
    need = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]; miss = [k for k in need if not os.environ.get(k)]
    if miss: raise SystemExit(f"Missing secrets: {', '.join(miss)}. See SETUP.md")
    return Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")


def due(q, now, hours=48):
    return [x for x in q if x["status"] == "ready" and not x["youtube_id"] and dt.datetime.fromisoformat(x["publish_at"]) <= now + dt.timedelta(hours=hours)]


def body(e, x, now):
    when = max(dt.datetime.fromisoformat(x["publish_at"]), now + dt.timedelta(minutes=20)); m = e["meta"]; out = ROOT / "episodes" / x["episode"] / "out"
    title = m["short_title"] if x["kind"] == "short" else m["titles"][x.get("title", 0)]; desc = (out / "description.txt").read_text() if x["kind"] == "video" else m["description"].split("\n")[0] + "\n\nFull video on the channel."
    return dict(snippet=dict(title=title[:100], description=desc[:4900], tags=m.get("tags", []), categoryId="27", defaultLanguage="en", defaultAudioLanguage="en"),
                status=dict(privacyStatus="private", publishAt=when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), selfDeclaredMadeForKids=False))


def main():
    p = argparse.ArgumentParser(); p.add_argument("--dry-run", action="store_true"); a = p.parse_args()
    q = json.loads(Q.read_text()); now = dt.datetime.now(UTC); todo = due(q, now); print(f"{len(todo)} item(s) due")
    if not todo: return
    if a.dry_run: [print(f"  would upload {x['episode']} ({x['kind']}) for {x['publish_at']}") for x in todo]; return
    from googleapiclient.discovery import build as api
    from googleapiclient.http import MediaFileUpload
    from engine.build import build
    from .lint import lint
    yt = api("youtube", "v3", credentials=creds(), cache_discovery=False)
    for x in todo:
        ep = ROOT / "episodes" / x["episode"]; e = json.loads((ep / "episode.json").read_text()); short = x["kind"] == "short"
        rep = build(ep, short=short); bad = rep["issues"] + ([] if short else lint(ep))
        if bad: x["status"] = "blocked"; x["why"] = bad; print("BLOCKED", x["episode"], bad); Q.write_text(json.dumps(q, indent=2) + "\n"); continue
        f = ep / "out" / ("short.mp4" if short else "video.mp4"); req = yt.videos().insert(part="snippet,status", body=body(e, x, now), media_body=MediaFileUpload(str(f), chunksize=8 << 20, resumable=True)); r = None
        while r is None: _, r = req.next_chunk(num_retries=5)
        x.update(youtube_id=r["id"], status="scheduled"); Q.write_text(json.dumps(q, indent=2) + "\n"); print(f"uploaded {x['episode']} ({x['kind']}): https://youtu.be/{r['id']} public at {x['publish_at']}")
        if short: continue
        for what, call in (("thumbnail", lambda: yt.thumbnails().set(videoId=r["id"], media_body=MediaFileUpload(str(ep / "out/thumbnail.png")))),
                           ("captions", lambda: yt.captions().insert(part="snippet", body=dict(snippet=dict(videoId=r["id"], language="en", name="English")), media_body=MediaFileUpload(str(ep / "out/captions.srt"), mimetype="application/octet-stream")) if (ep / "out/captions.srt").exists() else None)):
            try: c = call(); c and c.execute(num_retries=3)
            except Exception as err: print(f"  {what} not set: {str(err)[:200]}")   # the video itself is up; custom thumbnails need a phone-verified channel


if __name__ == "__main__": main()
