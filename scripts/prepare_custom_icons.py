"""Reproduce approved Solid preview banners from pinned developer listing image URLs."""
import io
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
out=Path("custom-icons/solid");out.mkdir(parents=True,exist_ok=True)
for name,url in SOURCES.items():
    with urlopen(Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=30) as r:
        data=r.read(15000001)
    if len(data)>15000000: raise ValueError("Oversized source")
    with Image.open(io.BytesIO(data)) as im:
        if min(im.size)<128 or not .95<=im.width/im.height<=1.05: raise ValueError("Unexpected source "+name)
        render_banner(im.convert("RGBA"),"solid").save(out/(name+".webp"),lossless=True)
    print("Prepared approved Solid artwork:",name)
