"""crop.py out.jpg x0,y0,x1,y1 scale files...  - same region of several renders side by side (832-wide units)"""
import sys
from PIL import Image
out, box, sc, *fs = sys.argv[1:]; b = [int(v) for v in box.split(",")]; ims = []
for f in fs:
    im = Image.open(f"out/{f}.png").convert("RGB"); k = im.width / 832
    ims.append(im.crop([round(v * k) for v in b]).resize((round((b[2]-b[0])*float(sc)), round((b[3]-b[1])*float(sc))), Image.LANCZOS))
s = Image.new("RGB", (sum(i.width for i in ims) + 6 * len(ims), ims[0].height)); x = 0
for i in ims: s.paste(i, (x, 0)); x += i.width + 6
s.save(out, quality=92)
