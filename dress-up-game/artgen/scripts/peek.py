"""Decode finished latents on the CPU while the GPU is busy: peek.py out.jpg id [id...]"""
import sys, torch
from pathlib import Path
from PIL import Image
from safetensors.torch import load_file
from diffusers import AutoencoderKL
R = Path(__file__).resolve().parent.parent; torch.set_num_threads(6)
vae = AutoencoderKL.from_pretrained(R / "models/split/vae", torch_dtype=torch.float32).eval()
ims = []
with torch.inference_mode():
    for i in sys.argv[2:]:
        z = load_file(R / "out" / f"{i}.z.safetensors")["z"] / vae.config.scaling_factor
        z = torch.nn.functional.interpolate(z, scale_factor=0.75, mode="area")
        x = (vae.decode(z).sample[0] * .5 + .5).clip(0, 1)
        ims.append(Image.fromarray((x.permute(1, 2, 0).numpy() * 255).round().astype("uint8")))
s = Image.new("RGB", (sum(i.width for i in ims), ims[0].height)); x = 0
for i in ims: s.paste(i, (x, 0)); x += i.width
s.save(R / "out" / sys.argv[1], quality=90)
