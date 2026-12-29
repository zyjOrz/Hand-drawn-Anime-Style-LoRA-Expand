"""One-time: fetch the small config/tokenizer files from the same Animagine repo, then split the checkpoint into fp16 parts."""
import json, sys, gc
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from fetch import get, retry, text, ROOT
repo = "cagliostrolab/animagine-xl-4.0"; cfg = ROOT/"models/animagine_cfg"
files = [s["rfilename"] for s in json.loads(text(f"https://huggingface.co/api/models/{repo}?blobs=true"))["siblings"]
         if s["size"] < 5_000_000 and (s["rfilename"]=="model_index.json" or s["rfilename"].split("/")[0] in ("unet","vae","text_encoder","text_encoder_2","tokenizer","tokenizer_2","scheduler"))]
def dl(n):
    p = cfg/n; p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists(): p.write_bytes(retry(lambda: get(f"https://huggingface.co/{repo}/resolve/main/{n}").read()))
with ThreadPoolExecutor(6) as ex: list(ex.map(dl, files))
print("config files:", len(files), flush=True)
import torch
from diffusers import StableDiffusionXLPipeline
pipe = StableDiffusionXLPipeline.from_single_file(str(ROOT/"models/animagine/animagine-xl-4.0-opt.safetensors"), config=str(cfg), local_files_only=True, torch_dtype=torch.float16, add_watermarker=False)
out = ROOT/"models/split"
for n in ("vae","text_encoder","text_encoder_2","unet"):
    getattr(pipe, n).save_pretrained(out/n, max_shard_size="20GB"); print("saved", n, flush=True)
for n in ("tokenizer","tokenizer_2","scheduler"): getattr(pipe, n).save_pretrained(out/n)
print("DONE", flush=True)
