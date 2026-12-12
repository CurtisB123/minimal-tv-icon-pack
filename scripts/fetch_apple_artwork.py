"""Retrieve public tvOS listing artwork, accepting only genuine landscape images.
No square iOS icons, screenshots, placeholders or synthetic upscaling.
Usage: python scripts/fetch_apple_artwork.py [--download]
"""
import json, re, sys, io, html
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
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
        valid=[]
        for u,w,h in sorted(set(found),key=lambda t:t[1]*t[2],reverse=True):
            u=u.replace("{w}",str(w)).replace("{h}",str(h)).replace("{f}","png").replace("{c}","bb")
            host=urlparse(u).hostname or ""
            if urlparse(u).scheme!="https" or not host.endswith(".mzstatic.com"): continue
            try:
                data=get(u,20_000_000)
                with Image.open(io.BytesIO(data)) as im:
                    iw,ih=im.size
                    if iw<640 or not 1.6 <= iw/ih <= 1.9: continue
                    valid.append({"url":u,"width":iw,"height":ih})
                    if "--download" in sys.argv:
                        im.convert("RGB").save(out/(name+".png"))
                    break
            except Exception as e: print(name,"candidate rejected:",e)
        report[name]={"listing":url,"candidates":valid,"status":"review required" if valid else "no verified landscape artwork"}
    except Exception as e: report[name]={"listing":url,"status":str(e)}
(out/"report.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
