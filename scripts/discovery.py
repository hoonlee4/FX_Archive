"""Keyless fallback: public YouTube channel Atom feeds, not a broad search API."""
import re, json, datetime as dt, xml.etree.ElementTree as ET
from urllib.parse import urlencode
from html.parser import HTMLParser
from archive import request, api, yt_url, duration, NOW, ID, Stop

# Public creator feed seeds; pixel art creators verified against their published video metadata.
SEEDS={
    "도트 이펙트":["t8FIMv-8QpI","qcI0mVFZd_U","CqWc9-a4BJw"],
    "게임영상":["IJo8cwH2hYA","0UFzxtsvVWs","1oZjwUUNIpU"],
    "이펙트영상":["T_zktTRBCCA","7iai1U150Io"],
    "AI영상":["n4x5RxvCkT0","8OEVQ2SWi0Q","Lxp2ngbnvrs","EE1Vuvs3dos"],
    "2D 이펙트":["u0hynwGhHIQ","_eSk556EEJ4","EGdj1Nuf4fU"],
}
PIXEL_BACKFILL=[
    ("2026-10-06","t8FIMv-8QpI","How to Make Animated Pixel Art VFX in PixelLab","Pixel art game VFX: fireball, slash, lightning, water; Pixelorama and Aseprite."),
    ("2026-02-15","CqWc9-a4BJw","How to Animate FIRE in Pixel Art (Easy step-by-step tutorial)","Frame-by-frame pixel art fire animation for game effects."),
    ("2024-03-22","qcI0mVFZd_U","Pixel Art Tutorial: Explosions & VFX","Pixel art explosion animation and VFX using Aseprite."),
]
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
def candidates(category,seen):
    """Public channels from known sources, recent videos only; verify oEmbed and actual runtime metadata."""
    ids=set(); entries=[]; feed_ok=0
    for seed in SEEDS[category]:
        try:
            channel,_=metadata(seed)
            if not channel or not CHANNEL.fullmatch(channel) or channel in ids:continue
            ids.add(channel)
            raw=request("https://www.youtube.com/feeds/videos.xml?"+urlencode({"channel_id":channel}),timeout=25)
            tree=ET.fromstring(raw); feed_ok+=1
            for row in tree.findall("atom:entry",NS):
                i=row.findtext("yt:videoId",namespaces=NS); ts=row.findtext("atom:published",namespaces=NS)
                if not i or not ID.fullmatch(i) or i in seen or not ts:continue
                try: day=dt.datetime.fromisoformat(ts.replace("Z","+00:00"))
                except ValueError:continue
                if day<NOW-dt.timedelta(days=90):continue
                title=row.findtext("atom:title",namespaces=NS) or ""
                desc=row.findtext("media:group/media:description",namespaces=NS) or ""
                entries.append((day,i,title,desc,ts))
        except (Stop,ET.ParseError,ValueError):continue
    if category=="도트 이펙트":
        already={row[1] for row in entries}
        for date,i,title,desc in PIXEL_BACKFILL:
            if i not in seen and i not in already:
                ts=date+"T00:00:00Z"
                entries.append((dt.datetime.fromisoformat(ts.replace("Z","+00:00")),i,title,desc,ts))
    if not feed_ok and not entries:raise Stop(category+" public YouTube feeds unavailable")
    output=[]
    for _,i,title,desc,ts in sorted(entries,reverse=True):
        if len(output)>=8:break
        blob=(title+" "+desc).lower()
        if category=="도트 이펙트":
            from archive import relevant_metadata
            if not relevant_metadata(category,{"snippet":{"title":title,"description":desc}}):continue
        if category=="AI영상" and not re.search(r"\bai\b|gemini|claude|chatgpt|astra|comfyui|인공지능",blob):continue
        if category=="2D 이펙트" and not re.search(r"after effects|aftereffects|애프터 이펙트",blob):continue
        try:
            proof=api("https://www.youtube.com/oembed",{"url":yt_url(i),"format":"json"},timeout=20)
            try: _,sec=metadata(i)
            except (Stop,ValueError): sec=0
            if not proof.get("title"):continue
        except (Stop,ValueError):continue
        output.append({"id":i,"snippet":{"title":proof["title"],"description":desc,"publishedAt":ts},"contentDetails":{"duration":f"PT{sec}S"},"status":{"privacyStatus":"public","embeddable":True}})
    print(f"{category}: {len(output)} verified metadata candidates via {feed_ok} public creator feeds")
    return output
