"""Preview developer-supplied Google Play listing icons on TV banners.
No production publishing. Square source artwork is not native 4K.
"""
import io,json,re,html
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from urllib.parse import urlparse
from PIL import Image,ImageOps
APPS={"implayer":"com.myiptvonline.implayer","unifiprotect":"com.ubnt.unifi.protect","windscribe":"com.windscribe.vpn","nuvioarc":"com.nuvio.tv.test"}
OUT=Path("developer-artwork-preview"); OUT.mkdir(exist_ok=True)
def get(url):
    with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"en-US"}),timeout=25) as r:
        data=r.read(15_000_001)
        if len(data)>15_000_000: raise ValueError("Response too large")
        return data
class Meta(HTMLParser):
    def __init__(self): super().__init__(); self.images=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="meta" and a.get("property",a.get("name")) in ("og:image","twitter:image"):
            self.images.append(a.get("content",""))
report={}
for name,pkg in APPS.items():
    url="https://play.google.com/store/apps/details?id="+pkg+"&hl=en&gl=GB"
    try:
        parser=Meta(); parser.feed(get(url).decode("utf-8","replace"))
        for source in parser.images:
            host=urlparse(source).hostname or ""
            if urlparse(source).scheme!="https" or not host.endswith(".googleusercontent.com"): continue
            with Image.open(io.BytesIO(get(source))) as raw:
                if min(raw.size)<128 or not .95<=raw.width/raw.height<=1.05: continue
                logo=raw.convert("RGBA")
            logo.save(OUT/(name+"-source.png"))
            for style,bg in (("solid","#101216"),("soft","#252A33")):
                canvas=Image.new("RGBA",(3840,2160),bg)
                mark=ImageOps.contain(logo,(1080,1080),Image.Resampling.LANCZOS)
                canvas.alpha_composite(mark,((3840-mark.width)//2,(2160-mark.height)//2))
                canvas.convert("RGB").save(OUT/(name+"-"+style+".webp"),lossless=True)
            report[name]={"listing":url,"source":source,"source_dimensions":logo.size,"status":"preview only; source may contain its own background; not native 4K"}
            break
        else: report[name]={"listing":url,"status":"no suitable official listing icon"}
    except Exception as e: report[name]={"listing":url,"status":str(e)}
(OUT/"report.json").write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
