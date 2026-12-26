"""Pull private YouTube Analytics (watch time, retention, subs per video) into data/analytics.json. Needs the OAuth secrets."""
import datetime as dt, json
from pathlib import Path
from .publish import creds

D = Path(__file__).parent.parent / "data"


def main():
    from googleapiclient.discovery import build as api
    c = creds(); an = api("youtubeAnalytics", "v2", credentials=c, cache_discovery=False); yt = api("youtube", "v3", credentials=c, cache_discovery=False); today = dt.date.today()
    q = lambda **k: an.reports().query(ids="channel==MINE", **k).execute()
    rows = lambda r: [dict(zip([h["name"] for h in r["columnHeaders"]], x)) for x in r.get("rows", [])]
    M = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained"
    vids = rows(q(startDate="2026-12-01", endDate=str(today), metrics=M, dimensions="video", sort="-views", maxResults=50)); curves = {}
    for v in vids[:12]: curves[v["video"]] = [[r["elapsedVideoTimeRatio"], round(r["audienceWatchRatio"], 3)] for r in rows(q(startDate="2026-12-01", endDate=str(today), metrics="audienceWatchRatio", dimensions="elapsedVideoTimeRatio", filters=f"video=={v['video']}"))]
    names = {i["id"]: i["snippet"]["title"] for i in yt.videos().list(part="snippet", id=",".join(v["video"] for v in vids)).execute().get("items", [])} if vids else {}
    for v in vids: v["title"] = names.get(v["video"], "")
    src = rows(q(startDate=str(today - dt.timedelta(28)), endDate=str(today), metrics="views,estimatedMinutesWatched", dimensions="insightTrafficSourceType", sort="-views"))
    ch = yt.channels().list(part="statistics", mine=True).execute()["items"][0]["statistics"]; hours = sum(r["estimatedMinutesWatched"] for r in rows(q(startDate=str(today - dt.timedelta(365)), endDate=str(today), metrics="estimatedMinutesWatched", dimensions="day"))) / 60
    out = dict(at=str(today), subscribers=int(ch["subscriberCount"]), watch_hours_365d=round(hours, 1), videos=vids, traffic_28d=src, retention=curves); (D / "analytics.json").write_text(json.dumps(out, indent=1)); print(f"{out['subscribers']} subs, {out['watch_hours_365d']} watch hours, {len(vids)} videos")


if __name__ == "__main__": main()
