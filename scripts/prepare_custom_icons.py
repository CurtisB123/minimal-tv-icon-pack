"""Reproduce approved Solid preview banners from pinned developer listing image URLs."""
import io,json,re
from html.parser import HTMLParser
from urllib.parse import urlparse
from pathlib import Path
from urllib.request import Request,urlopen
from PIL import Image,ImageOps,ImageFilter
from statistics import median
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

SOURCES={
"implayer":"https://play-lh.googleusercontent.com/V314c75AazBgWSG05o4S1TkeNMQHJrlpLVqvbKrnDr1JxE--xD0M9tbxRxymOA-Hrpa0r6aEpNVRZBIzwBHsJRM=s0-br30",
"unifiprotect":"https://play-lh.googleusercontent.com/UUbXiodLcie6TLfUm2_lG29SqSNaCfJqqo6wrBr8l9bdfyvkh2ftvsENnGaFZ6zH-Wvpz_yf00xtfAXpBOqeUA=s0-br30",
"windscribe":"https://play-lh.googleusercontent.com/Z6ZvnTAv7ujOMuuUmhJcsOwOdnrezJAMmdaSpXO1gvU56ZEZBT0dTiWSpp1DWuuEqshUrcbOhbyCeMuGLrl2pjQ=s0-br30"}
class Meta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="meta" and a.get("property",a.get("name")) in ("og:image","twitter:image"):
            self.images.append(a.get("content",""))

def get(url):
    with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0","Accept-Language":"en-GB"}),timeout=20) as r:
        data=r.read(15000001)
    if len(data)>15000000: raise ValueError("Oversized source")
    return data

out=Path("custom-icons/solid");out.mkdir(parents=True,exist_ok=True)
mapping=json.loads(Path("mappings.json").read_text())
report={}
seen=set()
priority=["youtube","implayer","unifiprotect","windscribe","nuvioarc","xtraplus","sofadrop","aerialviews","at4k","filemanager","overflight","screensavermanager","monet"]
for name in dict.fromkeys(priority+list(mapping)):
    packages=list(dict.fromkeys(v.split("/")[0] for v in mapping.get(name,[])))
    if not packages or all(p in seen for p in packages): continue
    # YouTube must use YouTube's listing, not TizenTube's.
    if name=="youtube": packages=["com.google.android.youtube.tv"]
    urls=[SOURCES[name]] if name in SOURCES else []
    if not urls:
        for pkg in packages:
            try:
                parser=Meta()
                parser.feed(get("https://play.google.com/store/apps/details?id="+pkg+"&hl=en&gl=GB").decode("utf-8","replace"))
                urls.extend(parser.images)
            except Exception as e: print(name,pkg,"listing unavailable:",e)
    for url in dict.fromkeys(urls):
        try:
            host=urlparse(url).hostname or ""
            if urlparse(url).scheme!="https" or not host.endswith(".googleusercontent.com"): continue
            with Image.open(io.BytesIO(get(url))) as im:
                if min(im.size)<128: continue
                ratio=im.width/im.height
                dimensions=list(im.size)
                if 1.73<=ratio<=1.82:
                    banner=ImageOps.fit(im.convert("RGB"),(3840,2160),Image.Resampling.LANCZOS)
                elif .95<=ratio<=1.05:
                    banner=render_banner(im.convert("RGBA"),"solid")
                else: continue
                banner.save(out/(name+".webp"),lossless=True)
            report[name]={"source":url,"source_dimensions":dimensions,"output":[3840,2160]}
            seen.update(v.split("/")[0] for v in mapping[name])
            print("Prepared Android artwork:",name)
            break
        except Exception as e: print(name,"candidate unavailable:",e)
    else: report[name]={"status":"missing official artwork","packages":packages}
if not any(out.glob("*.webp")): raise RuntimeError("No Android artwork generated")
Path("artwork-report.json").write_text(json.dumps(report,indent=2))
