"""Keyless fallback: public YouTube channel Atom feeds, not a broad search API."""
import re, json, datetime as dt, xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from html.parser import HTMLParser
from archive import request, api, yt_url, duration, NOW, ID, Stop

# Public creator feed seeds; pixel art creators verified against their published video metadata.
SEEDS={
    "도트 이펙트":["t8FIMv-8QpI","qcI0mVFZd_U","CqWc9-a4BJw","x5dy_fE0vAQ","eMevKYW4q_g"],
    "게임영상":["IJo8cwH2hYA","0UFzxtsvVWs","1oZjwUUNIpU","M5vxJpSsM_M","hcfQbzCHVvk","JN7VeNtXRM8","B1GSlvemBxM","ZdmoGYg8tB0"],
    "이펙트영상":["T_zktTRBCCA","7iai1U150Io","TJGYXUoTmSU","t5w9AUqj1h0","QpLvBIFyhuE","RPyF19VCUnA","OnxiEY3Khow"],
    "AI영상":["n4x5RxvCkT0","8OEVQ2SWi0Q","Lxp2ngbnvrs","EE1Vuvs3dos","xPYDqZu4Lm4","_n0ir5V5tX4","Sigava_oPOg","yd8jzuzWUoI"],
    "2D 이펙트":["u0hynwGhHIQ","_eSk556EEJ4","EGdj1Nuf4fU","WCWH8AnEvbI","M99IbhckJOA"],
}
PIXEL_BACKFILL=[
    ("2026-10-06","t8FIMv-8QpI","How to Make Animated Pixel Art VFX in PixelLab","Pixel art game VFX: fireball, slash, lightning, water; Pixelorama and Aseprite."),
    ("2026-02-15","CqWc9-a4BJw","How to Animate FIRE in Pixel Art (Easy step-by-step tutorial)","Frame-by-frame pixel art fire animation for game effects."),
    ("2024-03-22","qcI0mVFZd_U","Pixel Art Tutorial: Explosions & VFX","Pixel art explosion animation and VFX using Aseprite."),
]
# Independently sourced, high-relevance older references used only after recent candidates.
BACKFILL={
    "도트 이펙트":PIXEL_BACKFILL,
    "게임영상":[("2026-08-31","B1GSlvemBxM","Onimusha: Way of the Sword - Swordplay Action Trailer","Official Capcom swordplay action and combat trailer.")],
    "이펙트영상":[("2024-02-27","OnxiEY3Khow","Unreal Engine 5 - Stylized Fire VFX - Niagara Tutorial","Game VFX Niagara particle fire and smoke tutorial.")],
    "AI영상":[],
    "2D 이펙트":[("2025-05-30","M99IbhckJOA","【After Effects】Speed Line Particle Effect Tutorial【background】【Game VFX】【particleworld】【No Plugins】","After Effects game VFX particle speed lines tutorial.")],
}
CHANNEL=re.compile(r"^UC[A-Za-z0-9_-]{22}$")
NS={"atom":"http://www.w3.org/2005/Atom","yt":"http://www.youtube.com/xml/schemas/2015","media":"http://search.yahoo.com/mrss/"}
class Meta(HTMLParser):
    def __init__(self): super().__init__();self.data={}
    def handle_starttag(self,tag,attrs):
        if tag=="meta":
            a=dict(attrs);k=a.get("itemprop") or a.get("property") or a.get("name")
            if k and a.get("content"):self.data[k]=a["content"]
def metadata(i):
    raw=request(yt_url(i),timeout=20).decode("utf-8","replace")
    p=Meta();p.feed(raw)
    channel=p.data.get("channelId")
    if not channel:
        m=re.search(r'"channelId":"(UC[A-Za-z0-9_-]{22})"',raw);channel=m.group(1) if m else None
    sec=duration(p.data.get("duration",""))
    if not sec:
        for pat in (r'"lengthSeconds"\s*:\s*"?(\d+)',r'"approxDurationMs"\s*:\s*"?(\d+)'):
            m=re.search(pat,raw)
            if m:
                sec=int(m.group(1))//(1000 if "Ms" in pat else 1)
                if sec:break
    return channel,sec
def candidates(category,seen,report=None):
    """Search known public creator feeds, first 90 days then up to 365, then curated backfill.
    Filter by category before the verification cap so unrelated uploads cannot fill all slots.
    """
    from archive import relevant_metadata
    report=report if report is not None else Counter()
    def resolve(seed):
        try:
            channel,_=metadata(seed)
            return channel if channel and CHANNEL.fullmatch(channel) else None
        except (Stop,ValueError):return None
    with ThreadPoolExecutor(max_workers=5) as pool:
        channels=list(dict.fromkeys(ch for ch in pool.map(resolve,SEEDS[category]) if ch))
    report["unresolved_or_duplicate_seed"]=len(SEEDS[category])-len(channels)
    def fetch_feed(channel):
        try:
            raw=request("https://www.youtube.com/feeds/videos.xml?"+urlencode({"channel_id":channel}),timeout=25)
            return ET.fromstring(raw)
        except (Stop,ET.ParseError,ValueError):return None
    with ThreadPoolExecutor(max_workers=5) as pool:
        trees=list(pool.map(fetch_feed,channels))
    feed_ok=sum(tree is not None for tree in trees)
    report["feed_unavailable"]=len(channels)-feed_ok
    entries={}
    for tree in trees:
        if tree is None:continue
        for row in tree.findall("atom:entry",NS):
            i=row.findtext("yt:videoId",namespaces=NS); ts=row.findtext("atom:published",namespaces=NS)
            if not i or not ID.fullmatch(i) or not ts:report["invalid_metadata"]+=1;continue
            if i in seen or i in entries:report["duplicate"]+=1;continue
            try:day=dt.datetime.fromisoformat(ts.replace("Z","+00:00"))
            except ValueError:report["invalid_metadata"]+=1;continue
            if day<NOW-dt.timedelta(days=365):report["older_than_365_days"]+=1;continue
            title=row.findtext("atom:title",namespaces=NS) or ""
            desc=row.findtext("media:group/media:description",namespaces=NS) or ""
            if not relevant_metadata(category,{"snippet":{"title":title,"description":desc}}):
                report["irrelevant_metadata"]+=1;continue
            entries[i]=(day,i,title,desc,ts)
    recent=sorted(entries.values(),reverse=True)
    older=[]
    for date,i,title,desc in BACKFILL.get(category,[]):
        if i not in seen and i not in entries:
            ts=date+"T00:00:00Z"
            older.append((dt.datetime.fromisoformat(ts.replace("Z","+00:00")),i,title,desc,ts))
    if not feed_ok and not older:raise Stop(category+" public YouTube feeds unavailable")
    def verify(row):
        _,i,title,desc,ts=row
        try:
            proof=api("https://www.youtube.com/oembed",{"url":yt_url(i),"format":"json"},timeout=20)
            if not proof.get("title"):return None
            if not relevant_metadata(category,{"snippet":{"title":proof["title"],"description":desc}}):return None
            try:_,sec=metadata(i)
            except (Stop,ValueError):sec=0
            return {"id":i,"snippet":{"title":proof["title"],"description":desc,"publishedAt":ts},"contentDetails":{"duration":f"PT{sec}S"},"status":{"privacyStatus":"public","embeddable":True}}
        except (Stop,ValueError):return None
    output=[]
    # Try verified recent results first; if none qualify, retry the broader window and curated material.
    for group in ([r for r in recent if r[0]>=NOW-dt.timedelta(days=90)],
                  [r for r in recent if r[0]<NOW-dt.timedelta(days=90)],older):
        if output:break
        with ThreadPoolExecutor(max_workers=5) as pool:
            verified=list(pool.map(verify,group[:16]))
        report["verification_failed"]+=sum(v is None for v in verified)
        output.extend(v for v in verified if v is not None)
    print(f"{category}: {len(output)} verified metadata candidates via {feed_ok} public creator feeds")
    return output
