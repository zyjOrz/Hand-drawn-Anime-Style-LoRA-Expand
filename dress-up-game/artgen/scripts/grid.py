"""grid.py out.jpg x0,y0,x1,y1 scale file...  - crops with a coordinate grid (832-wide units)"""
import sys
from PIL import Image, ImageDraw
out, b, sc, *fs = sys.argv[1:]; b = [int(v) for v in b.split(",")]; sc = float(sc); ims = []
for f in fs:
    im = Image.open(f"out/{f}.png").convert("RGB"); k = im.width / 832
    im = im.crop([round(v * k) for v in b]).resize((round((b[2]-b[0])*sc), round((b[3]-b[1])*sc)), Image.LANCZOS); d = ImageDraw.Draw(im)
    for x in range(b[0] // 20 * 20, b[2], 20): d.line([((x-b[0])*sc, 0), ((x-b[0])*sc, im.height)], fill=(255,255,0) if x % 100 == 0 else (150,150,120), width=1); d.text(((x-b[0])*sc+1, 0), str(x), fill="white")
    for y in range(b[1] // 20 * 20, b[3], 20): d.line([(0, (y-b[1])*sc), (im.width, (y-b[1])*sc)], fill=(255,255,0) if y % 100 == 0 else (150,150,120), width=1); d.text((1, (y-b[1])*sc), str(y), fill="white")
    ims.append(im)
s = Image.new("RGB", (sum(i.width for i in ims), ims[0].height)); x = 0
for i in ims: s.paste(i, (x, 0)); x += i.width
s.save(out, quality=90)
