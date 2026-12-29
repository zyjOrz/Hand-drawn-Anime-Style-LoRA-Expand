import ssl,time,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
base="https://raw.githubusercontent.com/zyjOrz/Hand-drawn-Anime-Style-LoRA-Expand/master/"
dest=Path(__file__).resolve().parent.parent/"ref"/"hand_drawn_lora"
names=["Hand-drawn Anime Style for LoRA.safetensors","README.md","dataset/metadata.jsonl"]+[f"dataset/{i}.jpg" for i in range(1,13)]
def one(n):
    for i in range(8):
        try:
            d=urllib.request.urlopen(urllib.request.Request(base+urllib.parse.quote(n),headers={"User-Agent":"python-urllib"}),timeout=60).read()
            (dest/n).write_bytes(d); return f"{n} {len(d)}"
        except Exception as e: err=e; time.sleep(1+i)
    return f"FAILED {n} {err}"
with ThreadPoolExecutor(6) as ex: print("\n".join(ex.map(one,names)))
