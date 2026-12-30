"""Read-only network diagnostics; never print credentials or media."""
import os, re, json, concurrent.futures, urllib.request, urllib.error
from urllib.parse import urlsplit
from html.parser import HTMLParser

def fetch(url, headers=None, body=None, timeout=30):
    req=urllib.request.Request(url,headers={"User-Agent":"FX-Archive/1.0",**(headers or {})},data=body)
    with urllib.request.urlopen(req,timeout=timeout) as r:
        return r.status,r.read(3_000_000)

def probe(name,url,headers=None,body=None):
    try:
        status,raw=fetch(url,headers,body)
        print(f"{name}: HTTP {status}, {len(raw)} bytes",flush=True)
        if name=="wame":
            text=raw.decode("utf-8","replace")
            match=re.search(r"BEGIN:VEVENT\r?\n.*?END:VEVENT",text,re.S)
            if match: print("WAME sample event:\n"+match.group(0)[:1800],flush=True)
        if name=="newgame":
            text=raw.decode("utf-8","replace")
            print("Newgame HTML scripts:",re.findall(r'<script[^>]+src="([^"]+)"',text)[:20],flush=True)
            print("Newgame contains date and calendar",bool(re.search(r"202[67]-\d\d-\d\d",text)), "EXACT" in text,flush=True)
            for m in re.finditer(r".{0,80}202[67]-\d\d-\d\d.{0,120}",text):
                print("Newgame example:",m.group(0)[:200],flush=True);break
        if name=="newgame":
            # Parse publicly embedded Next.js wire data; print only a limited public event sample.
            payload=[]
            for m in re.finditer(r"self\.__next_f\.push\((\[.*?\])\)</script>",text,re.S):
                try:
                    obj=json.loads(m.group(1))
                    if len(obj)>1 and isinstance(obj[1],str): payload.append(obj[1])
                except ValueError: pass
            wire="".join(payload)
            print("Newgame public wire data:",len(wire),flush=True)
            for pattern in (r"neo-goddess",r'"EXACT"'):
                m=re.search(pattern,wire)
                if m: print("Newgame public record:",wire[max(0,m.start()-500):m.end()+500],flush=True)
        if name=="wame":
            text=raw.decode("utf-8","replace")
            samples=re.findall(r"BEGIN:VEVENT.*?END:VEVENT",text,re.S)
            print("WAME recent exact-day examples:",[x[:1000] for x in samples if re.search(r"DTSTART;VALUE=DATE:20270[12]",x)][:4],flush=True)
        if name=="youtube-watch":
            text=raw.decode("utf-8","replace")
            print("YT public metadata:",re.findall(r'"(?:lengthSeconds|channelId|isLiveContent)":"?[^",}]+',text)[:15],flush=True)
        if name=="youtube-oembed":
            obj=json.loads(raw); print("YT public creator:",obj.get("author_name"),obj.get("author_url"),flush=True)
        if name=="gemini-models":
            items=json.loads(raw).get("models",[])
            print("Gemini model names:",[x.get("name") for x in items if "flash" in x.get("name","")][:15],flush=True)
        if name=="gemini-text":
            print("Gemini text generation received candidate:",bool(json.loads(raw).get("candidates")),flush=True)
        return True
    except urllib.error.HTTPError as e:
        print(f"{name}: HTTP {e.code}",flush=True)
    except Exception as e:
        print(f"{name}: {type(e).__name__}",flush=True)
    return False

if __name__=="__main__":
    key=os.getenv("GEMINI_API_KEY","")
    headers={"x-goog-api-key":key,"Content-Type":"application/json"}
    model=os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite"
    tasks=[
        ("wame","https://api.wame.is/api/v2/calendars/releases.ics?lang=ko",None,None),
        ("newgame","https://newgame-calendar.vercel.app/calendar",None,None),
        ("youtube-oembed","https://www.youtube.com/oembed?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3D8OEVQ2SWi0Q&format=json",None,None),
        ("youtube-watch","https://www.youtube.com/watch?v=8OEVQ2SWi0Q",None,None),
        ("gemini-models","https://generativelanguage.googleapis.com/v1beta/models",headers,None),
        ("gemini-text","https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",headers,json.dumps({"contents":[{"parts":[{"text":"Reply OK."}]}],"generationConfig":{"maxOutputTokens":32}}).encode()),
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(lambda a:probe(*a),tasks))
