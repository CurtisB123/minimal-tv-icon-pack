"""Retrieve public tvOS listing artwork, accepting only genuine landscape images.
Square images are excluded; screenshots and placeholders require visual review. No synthetic upscaling.
Usage: python scripts/fetch_apple_artwork.py [--download]
"""
import json, re, sys, io, html
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from html.parser import HTMLParser
from PIL import Image

APPS = {
    "unifiprotect": "https://apps.apple.com/ch/app/unifi-protect/id1392492235?l=en-GB&platform=tv",
    "implayer": "https://apps.apple.com/ie/app/implayer-iptv-player/id6695725513?platform=tv",
    "windscribe": "https://apps.apple.com/st/app/vpn-ad-blocker-windscribe/id1129435228?platform=tv",
}
def get(url, limit):
    with urlopen(Request(url, headers={"User-Agent":"Mozilla/5.0", "Accept-Language":"en-GB,en;q=0.9"}), timeout=25) as r:
        data=r.read(limit+1)
        if len(data)>limit: raise ValueError("Response too large")
        return data

def candidates(obj):
    if isinstance(obj, dict):
        for k,v in obj.items():
            if k.lower() in ("artwork","icon","appicon","appiconartwork") and isinstance(v,dict):
                u=v.get("url")
                w=v.get("width",0); h=v.get("height",0)
                if isinstance(u,str) and isinstance(w,(int,float)) and isinstance(h,(int,float)) and h and 1.6 <= w/h <= 1.9:
                    yield u,int(w),int(h)
            yield from candidates(v)
    elif isinstance(obj,list):
        for v in obj: yield from candidates(v)

class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls=set()
    def handle_starttag(self, tag, attrs):
        if tag not in ("img","source","meta","link"): return
        for k,v in attrs:
            if k in ("src","srcset","content","href","data-src","data-srcset") and v:
                self.urls.update(re.findall(r'https://[^\s,"<>]+\.mzstatic\.com/[^\s,"<>]+',v))

def direct_urls(page):
    decoded=html.unescape(page).replace(r"\/","/").replace(r"\u002F","/").replace(r"\u002f","/").replace(r"\u0026","&").replace(r'\"','"')
    parser=Images()
    parser.feed(page)
    urls=parser.urls | set(re.findall(r'https://[a-zA-Z0-9.-]+\.mzstatic\.com/[^\s"<>\\,]+',decoded))
    return sorted(u.rstrip(");]") for u in urls)

out=Path("apple-artwork-preview")
out.mkdir(exist_ok=True)
report={}
for name,url in APPS.items():
    try:
        page=get(url,15_000_000).decode("utf-8","replace")
        found=[]
        for body in re.findall(r"<script\b[^>]*>(.*?)</script>",page,re.S|re.I):
            try: obj=json.loads(body.strip())
            except ValueError: continue
            found.extend(candidates(obj))
        direct=direct_urls(page)
        # Save all image references for diagnosis; only fetch bounded candidate sets.
        (out/(name+"-cdn-urls.json")).write_text(json.dumps(direct,indent=2))
        for u in direct:
            dims=re.search(r'/(\d{2,5})x(\d{2,5})(?:[a-zA-Z0-9_-]*)\.(?:png|jpe?g|webp|avif)',u,re.I)
            if dims:
                w,h=map(int,dims.groups())
                if w>=640 and 1.6<=w/h<=1.9: found.append((u,w,h))
        valid=[]
        for u,w,h in sorted(set(found),key=lambda t:t[1]*t[2],reverse=True)[:25]:
            u=u.replace("{w}",str(w)).replace("{h}",str(h)).replace("{f}","png").replace("{c}","bb")
            host=urlparse(u).hostname or ""
            if urlparse(u).scheme!="https" or not host.endswith(".mzstatic.com"): continue
            try:
                data=get(u,20_000_000)
                with Image.open(io.BytesIO(data)) as im:
                    iw,ih=im.size
                    if iw<640 or not 1.6 <= iw/ih <= 1.9: continue
                    # Aspect ratio alone cannot distinguish a banner from a screenshot.
                    # Export candidates for human review, never as approved production assets.
                    index=len(valid)+1
                    valid.append({"url":u,"width":iw,"height":ih,"file":f"{name}-{index}.png"})
                    if "--download" in sys.argv:
                        im.convert("RGB").save(out/f"{name}-{index}.png")
                    if index>=8: break
            except Exception as e: print(name,"candidate rejected:",e)
        report[name]={"listing":url,"cdn_reference_count":len(direct),"candidates":valid,"status":"review required" if valid else "no verified landscape artwork"}
    except Exception as e: report[name]={"listing":url,"status":str(e)}
(out/"report.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
