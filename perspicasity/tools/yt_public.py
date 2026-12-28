"""Public YouTube data without a key: channel uploads, search results, and our own live counts."""
import json, re, subprocess, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET


def get(url):
    return subprocess.run(["curl", "-sS", "-m", "30", "-H", "Accept-Language: en-US", url], capture_output=True, text=True).stdout


def num(s):
    m = re.match(r"([\d.,]+)\s*([KMB]?)", s or "")
    return float(m.group(1).replace(",", "")) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)] if m else 0.0


def walk(o, key):
    if isinstance(o, dict):
        if key in o: yield o[key]
        for v in o.values(): yield from walk(v, key)
    elif isinstance(o, list):
        for v in o: yield from walk(v, key)


def initial(html):
    m = re.search(r"ytInitialData\s*=\s*(\{.*?\});</script>", html, re.S)
    return json.loads(m.group(1)) if m else {}


def days(ago):
    m = re.search(r"(\d+)\s*(h|hour|d|day|w|week|mo|month|y|year)", ago or "")
    if not m: return None
    return max(int(m.group(1)) * {"h": 1 / 24, "d": 1, "w": 7, "m": 30, "y": 365}[m.group(2)[0]], .5)


def channel(handle):
    """Latest ~30 long videos: [{title, views, age_days, length}]"""
    out = []
    for l in walk(initial(get(f"https://www.youtube.com/{handle}/videos")), "lockupViewModel"):
        md = l.get("metadata", {}).get("lockupMetadataViewModel", {}); t = md.get("title", {}).get("content")
        parts = [p.get("text", {}).get("content", "") for r in md.get("metadata", {}).get("contentMetadataViewModel", {}).get("metadataRows", []) for p in r.get("metadataParts", [])]
        d = re.findall(r'"text": "(\d+:\d\d(?::\d\d)?)"', json.dumps(l))
        if t and len(parts) >= 2: out.append(dict(title=t, views=num(parts[0]), age_days=days(parts[1]), length=d[0] if d else ""))
    return out


def search(q, n=18):
    out = []
    for v in walk(initial(get("https://www.youtube.com/results?search_query=" + urllib.parse.quote(q))), "videoRenderer"):
        g = lambda k: v.get(k, {}).get("simpleText", "")
        out.append(dict(id=v.get("videoId", ""), title="".join(r["text"] for r in v["title"]["runs"]), views=num(g("shortViewCountText")), age_days=days(g("publishedTimeText")), length=g("lengthText"), channel=v.get("ownerText", {}).get("runs", [{}])[0].get("text", "")))
    return out[:n]


def own(channel_id):
    """Exact public counts for our latest 15 uploads, from the official RSS feed."""
    ns = {"a": "http://www.w3.org/2005/Atom", "y": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}
    out = []
    for k in range(3):
        x = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
        if x.lstrip().startswith("<?xml"): break
        time.sleep(5 * (k + 1))
    else: raise SystemExit("YouTube's public feed is not answering (server error). Nothing recorded; try again later.")
    for e in ET.fromstring(x).findall("a:entry", ns):
        c = e.find("m:group/m:community", ns)
        out.append(dict(id=e.find("y:videoId", ns).text, title=e.find("a:title", ns).text, published=e.find("a:published", ns).text,
                        views=int(c.find("m:statistics", ns).get("views")), likes=int(c.find("m:starRating", ns).get("count"))))
    return out
