"""Preview developer-supplied Google Play listing icons on TV banners.
No production publishing. Square source artwork is not native 4K.
"""
import io,json,re,html
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from urllib.parse import urlparse
from PIL import Image,ImageOps,ImageFilter
from statistics import median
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
def render_banner(logo,style):
    # Extend the original background using edge colours at each row.
    # Preserve the central artwork without attempting to redraw the logo.
    rgb=logo.convert("RGB")
    w,h=rgb.size
    strip=max(2,w//16)
    edge=Image.new("RGB",(2,h))
    for y in range(h):
        for side,x0 in enumerate((strip,w-2*strip)):
            pixels=[rgb.getpixel((x,y)) for x in range(x0,x0+strip)]
            edge.putpixel((side,y),tuple(int(median(p[k] for p in pixels)) for k in range(3)))
    edge=edge.filter(ImageFilter.GaussianBlur(3))
    # Match the source's vertical gradient across the full canvas.
    bg=edge.resize((3840,2160),Image.Resampling.BICUBIC).convert("RGBA")
    mark=ImageOps.contain(logo,(2160,2160),Image.Resampling.LANCZOS)
    # Feather the outer source edges to avoid a visible square tile.
    mw,mh=mark.size
    mask=Image.new("L",(mw,mh),0)
    from PIL import ImageDraw,ImageChops
    inset=int(min(mw,mh)*0.10)
    ImageDraw.Draw(mask).rectangle((inset,inset,mw-inset-1,mh-inset-1),fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(inset/2))
    mark.putalpha(ImageChops.multiply(mark.getchannel("A"),mask))
    bg.alpha_composite(mark,((3840-mw)//2,(2160-mh)//2))
    if style=="soft":
        # Only soften the outer background; keep the original artwork crisp.
        pass
    return bg.convert("RGB")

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
            for style in ("solid",):
                render_banner(logo,style).save(OUT/(name+"-"+style+".webp"),lossless=True)
            report[name]={"listing":url,"source":source,"source_dimensions":logo.size,"status":"preview only; edge-colour extension and feathered source; not native 4K"}
            break
        else: report[name]={"listing":url,"status":"no suitable official listing icon"}
    except Exception as e: report[name]={"listing":url,"status":str(e)}
(OUT/"report.json").write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
