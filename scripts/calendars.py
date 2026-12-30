"""Public release calendar feeds; retain all existing records on uncertainty."""
import calendar, datetime as dt, html, json, re
from urllib.parse import urlsplit
from archive import NOW, DAY, clean, request, Stop

WAME="https://api.wame.is/api/v2/calendars/releases.ics?lang=ko"
NEWGAME="https://newgame-calendar.vercel.app/calendar"
PLAT={"PC":"PC","MOBILE":"모바일","PS":"플레이스테이션","PS5":"PS5","PS4":"PS4","XBOX":"Xbox","SWITCH":"스위치","SWITCH2":"스위치 2"}
REG={"KR":"한국","GLOBAL":"글로벌","JP":"일본","NA":"북미","EU":"유럽","CN":"중국","SEA":"동남아","TW":"대만","HK":"홍콩"}
def valid_date(s):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s): return None
        return dt.date.fromisoformat(s)
    except (ValueError,TypeError): return None
def window():
    start=NOW.date().replace(day=1); m=(start.month+1)%12+1; y=start.year+(start.month+1)//12
    return start,dt.date(y,m,calendar.monthrange(y,m)[1])
def in_window(d,end=None):
    start,last=window()
    return d<=last and (end or d)>=start
def label_type(value):
    value=clean(value,100)
    if value in ("출시","정식 출시","정식출시","Release"): return "게임출시","정식 출시"
    if re.search(r"테스트|데모|얼리\s*액세스|Early Access|Beta|Demo|소프트런칭|Soft Launch|체험판",value,re.I):
        return "테스트·데모",value
    if re.search(r"팝업|전시|Pop-up",value,re.I): return "팝업/전시",value
    return None
def names(arr,mapping):
    if not isinstance(arr,list): return ""
    return "/".join(mapping.get(x,x) for x in arr if isinstance(x,str))[:100]
def parse_newgame(raw):
    text=raw.decode("utf-8","strict") if isinstance(raw,bytes) else raw
    parts=[]
    for match in re.finditer(r"self\.__next_f\.push\((\[.*?\])\)</script>",text,re.S):
        try:
            arr=json.loads(match.group(1))
            if len(arr)>1 and isinstance(arr[1],str): parts.append(arr[1])
        except (ValueError,TypeError): continue
    wire="".join(parts); dec=json.JSONDecoder(); accepted=[]; seen=set(); count=0
    for m in re.finditer(r'\{"id":"game-[^"]+","slug":',wire):
        try: item,_=dec.raw_decode(wire[m.start():])
        except ValueError: continue
        slug=item.get("slug","")
        if not isinstance(slug,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,150}",slug) or slug in seen: continue
        seen.add(slug); count+=1
        if item.get("status")!="published" or item.get("datePrecision")!="EXACT": continue
        d=valid_date(item.get("releaseDate")); title=clean(item.get("title"),160); typ=label_type(item.get("releaseType"))
        if not d or not title or not typ or not in_window(d): continue
        cat,kind=typ; note=" · ".join(x for x in [kind,names(item.get("platforms"),PLAT),names(item.get("regions"),REG)] if x)
        accepted.append({"id":"feed_newgame_"+slug,"title":title,"date":d.isoformat(),"category":cat,"note":note,"source":"신작게임달력","sourceUrl":"https://newgame-calendar.vercel.app/games/"+slug})
    if count<5: raise Stop("Newgame public calendar schema missing or changed")
    return accepted,count

def unfold_ics(text):
    return re.sub(r"\r?\n[ \t]","",text)
def ics_unescape(s):
    return s.replace(r"\n","\n").replace(r"\N","\n").replace(r"\,",",").replace(r"\;",";").replace(r"\\","\\")
def parse_wame(raw):
    text=raw.decode("utf-8","strict") if isinstance(raw,bytes) else raw
    events=re.findall(r"BEGIN:VEVENT\r?\n(.*?)\r?\nEND:VEVENT",unfold_ics(text),re.S); accepted=[]; skipped=0
    if len(events)<5: raise Stop("WAME calendar feed schema missing or changed")
    for event in events:
        f={}
        for line in event.splitlines():
            k,sep,v=line.partition(":")
            if sep: f[k]=v
        uid=re.fullmatch(r"calendar-(\d+)@www\.wame\.is",f.get("UID",""))
        start=f.get("DTSTART;VALUE=DATE",""); end=f.get("DTEND;VALUE=DATE","")
        if not uid or not re.fullmatch(r"\d{8}",start) or not re.fullmatch(r"\d{8}",end): continue
        try: d=dt.datetime.strptime(start,"%Y%m%d").date(); e=dt.datetime.strptime(end,"%Y%m%d").date()-dt.timedelta(days=1)
        except ValueError: continue
        if e<d or not in_window(d,e): continue
        title,sep,kind=ics_unescape(f.get("SUMMARY","")).rpartition(" — ")
        typ=label_type(kind); title=clean(title,160)
        if not sep or not title or not typ: continue
        cat,kind=typ
        # Calendar-only release boundary dates can represent month/year estimates.
        if cat=="게임출시" and (e!=d or d.day in (1,calendar.monthrange(d.year,d.month)[1])):
            skipped+=1; continue
        if cat!="게임출시" and (e-d).days>366: skipped+=1; continue
        u=urlsplit(f.get("URL",""))
        if u.scheme!="https" or u.hostname!="www.wame.is" or not re.fullmatch(r"/ko/game/\d+",u.path): continue
        desc=ics_unescape(f.get("DESCRIPTION",""))
        details=[]
        for line in desc.splitlines():
            k,sep,v=line.partition(":")
            if sep and k in ("플랫폼","지역","퍼블리셔","스토어"):
                details.append(clean(v,100))
        item={"id":"feed_wame_"+uid.group(1),"title":title,"date":d.isoformat(),"category":cat,"note":" · ".join([kind]+[v for v in details if v])[:350],"source":"WAME","sourceUrl":"https://www.wame.is"+u.path}
        if e>d: item["endDate"]=e.isoformat()
        accepted.append(item)
    return accepted,len(events),skipped

def norm(title):
    return re.sub(r"[^\w가-힣]","",title).lower()
def merge(old, candidates):
    new=list(old); seen={r["id"] for r in old}; keys={(norm(r["title"]),r["date"],r["category"]) for r in old}; titles={(norm(r["title"]),r["category"]) for r in old}
    added=conflict=0
    for item in candidates:
        key=(norm(item["title"]),item["date"],item["category"])
        if item["id"] in seen or key in keys: continue
        if (key[0],key[2]) in titles:
            # Do not silently supersede a different verified date or region.
            conflict+=1; continue
        new.append(item);seen.add(item["id"]);keys.add(key);titles.add((key[0],key[2]));added+=1
    return new,added,conflict
def collect(c):
    # All sources must respond and parse; no partial commit or overwriting prior verified records.
    a,ac=parse_newgame(request(NEWGAME,timeout=45));b,bc,bs=parse_wame(request(WAME,timeout=45))
    if not a or not b: raise Stop("one or both calendar sources returned zero verified events")
    merged,added,conflict=merge(c["schedules"],a+b)
    c["schedules"]=merged
    c["scheduleUpdatedAt"]=DAY
    c["scheduleCoverage"]=f"{DAY} 공개 신작게임달력 EXACT {len(a)}건 / WAME ICS {len(b)}건 확인. 신규 {added}건, 정밀도 불확실 {bs}건 및 기존 제목/일정 상충 {conflict}건 보류. 기존 기록 보존."
    print(f"Calendar sources checked: Newgame {len(a)}/{ac}; WAME {len(b)}/{bc}; new {added}; conflicts {conflict}; ambiguous {bs}")
