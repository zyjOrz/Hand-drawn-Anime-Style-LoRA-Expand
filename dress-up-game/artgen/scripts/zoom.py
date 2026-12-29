"""zoom.py out.jpg x0,y0,x1,y1 scale cols look...  - preview.py, enlarged"""
import subprocess, sys
from PIL import Image
out, box, sc, cols, *looks = sys.argv[1:]
subprocess.run([sys.executable, "scripts/preview.py", out, box, cols] + looks, check=True)
im = Image.open(out); im.resize((round(im.width * float(sc)), round(im.height * float(sc))), Image.LANCZOS).save(out, quality=92)
