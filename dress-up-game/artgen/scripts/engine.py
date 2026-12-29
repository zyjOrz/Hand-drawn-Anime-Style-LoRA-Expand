"""Low-VRAM SDXL batch renderer (4 GB): fp8 UNet storage, cached prompts, optional LoRA / transparent output.

usage: engine.py jobs.json [--style 0.6] [--ld]
Each job: {id, prompt, neg?, w, h, seed, steps?, cfg?, init?, mask?, strength?, mode?: "gen"|"tile", scale?}
"""
import argparse
import gc
import hashlib
import json
import math
import re
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from safetensors import safe_open
from safetensors.torch import load_file, save_file

ROOT = Path(__file__).resolve().parent.parent
SPLIT, OUT, CACHE = ROOT / "models/split", ROOT / "out", ROOT / "out/_emb"
DEV = "cuda"
torch.cuda.set_per_process_memory_fraction(0.92)  # reuse cached blocks instead of spilling into slow shared memory
torch.backends.cuda.matmul.allow_tf32 = torch.backends.cudnn.allow_tf32 = True
QUALITY = ", masterpiece, high score, great score, absurdres"
NEG = ("lowres, bad anatomy, bad hands, text, error, missing finger, extra digits, fewer digits, cropped, worst quality, "
       "low quality, low score, bad score, average score, signature, watermark, username, blurry")
STYLE_LORA = ROOT / "ref/hand_drawn_lora/Hand-drawn Anime Style for LoRA.safetensors"
LD_LORA = ROOT / "models/ld_attn/layer_xl_transparent_attn.safetensors"
LD_DEC = ROOT / "models/ld_decoder/vae_transparent_decoder.safetensors"


# ---------- text ----------
def emb_path(p):
    return CACHE / (hashlib.sha1(p.encode()).hexdigest()[:20] + ".safetensors")


@torch.inference_mode()
def encode_prompts(prompts):
    todo = [p for p in dict.fromkeys(prompts) if not emb_path(p).exists()]
    if not todo:
        return
    from transformers import CLIPTextModel, CLIPTextModelWithProjection, CLIPTokenizer
    CACHE.mkdir(parents=True, exist_ok=True)
    toks = [CLIPTokenizer.from_pretrained(SPLIT / n) for n in ("tokenizer", "tokenizer_2")]
    res = {p: [] for p in todo}
    for idx, (cls, name) in enumerate([(CLIPTextModel, "text_encoder"), (CLIPTextModelWithProjection, "text_encoder_2")]):
        te = cls.from_pretrained(SPLIT / name, dtype=torch.float16).to(DEV).eval()
        tok = toks[idx]
        for p in todo:
            ids = tok(p, add_special_tokens=False, truncation=False, verbose=False).input_ids
            chunks = [ids[i:i + 75] for i in range(0, max(len(ids), 1), 75)]
            hs, pooled = [], None
            for c in chunks:
                full = [tok.bos_token_id] + c + [tok.eos_token_id]
                full += [tok.pad_token_id] * (77 - len(full))
                o = te(torch.tensor([full], device=DEV), output_hidden_states=True)
                hs.append(o.hidden_states[-2])
                if pooled is None and idx == 1:
                    pooled = o.text_embeds
            res[p].append((torch.cat(hs, 1).cpu(), None if pooled is None else pooled.cpu()))
        del te
        gc.collect()
        torch.cuda.empty_cache()
    for p, ((a, _), (b, pooled)) in res.items():
        save_file({"h": torch.cat([a, b], -1).contiguous(), "p": pooled.contiguous()}, str(emb_path(p)))


def load_pair(pos, neg):
    a, b = load_file(emb_path(pos)), load_file(emb_path(neg))
    n = max(a["h"].shape[1], b["h"].shape[1])

    def pad(x):
        return torch.cat([x] + [x[:, -77:]] * ((n - x.shape[1]) // 77), 1)
    return torch.cat([pad(b["h"]), pad(a["h"])]).to(DEV), torch.cat([b["p"], a["p"]]).to(DEV)


# ---------- unet ----------
def ldm_to_diffusers(key):
    """diffusion_model.input_blocks.4.1.X -> down_blocks.1.attentions.0.X (SDXL layout)."""
    key = key.removeprefix("diffusion_model.")
    m = re.match(r"(input_blocks|output_blocks|middle_block)\.(\d+)\.(?:(\d+)\.)?(.*)", key)
    kind, a, _, rest = m.groups()
    a = int(a)
    if kind == "middle_block":
        return f"mid_block.attentions.0.{key.split('.', 2)[2]}"
    if kind == "input_blocks":
        return f"down_blocks.{(a - 1) // 3}.attentions.{(a - 1) % 3}.{rest}"
    return f"up_blocks.{a // 3}.attentions.{a % 3}.{rest}"


def lora_deltas(style, ld):
    """target weight name -> list of (up, down, scale)"""
    d = {}
    if style:
        s = load_file(STYLE_LORA)
        for k in s:
            if k.endswith(".lora.up.weight"):
                base = k[len("unet."):-len(".lora.up.weight")]
                d.setdefault(base + ".weight", []).append((s[k], s[k.replace(".up.", ".down.")], style))
    if ld:
        s = load_file(LD_LORA)
        for k in s:
            if k.endswith("::lora::0"):
                d.setdefault(ldm_to_diffusers(k[:-len("::lora::0")]), []).append((s[k], s[k[:-1] + "1"], 1.0))
    return d


def load_unet(style, ld):
    from accelerate import init_empty_weights
    from accelerate.utils import set_module_tensor_to_device
    from diffusers import UNet2DConditionModel
    with init_empty_weights():
        unet = UNet2DConditionModel.from_config(UNet2DConditionModel.load_config(SPLIT / "unet"))
    fp8 = {f"{n}.{p}" for n, m in unet.named_modules() if isinstance(m, (nn.Linear, nn.Conv2d)) for p in ("weight", "bias")}
    deltas = lora_deltas(style, ld)
    hit = 0
    with safe_open(next((SPLIT / "unet").glob("*.safetensors")), "pt", device="cpu") as f:
        for k in f.keys():
            t = f.get_tensor(k).to(DEV, torch.float16)
            for up, down, sc in deltas.get(k, []):
                t = t + (up.to(DEV, torch.float32) @ down.to(DEV, torch.float32) * sc).to(torch.float16)
                hit += 1
            dt = torch.float8_e4m3fn if k in fp8 else torch.float16
            set_module_tensor_to_device(unet, k, DEV, value=t.to(dt), dtype=dt)
    want = sum(len(v) for v in deltas.values())
    assert hit == want, f"LoRA layers applied {hit}/{want}"
    unet.enable_layerwise_casting(storage_dtype=torch.float8_e4m3fn, compute_dtype=torch.float16)
    return unet.eval()


# ---------- transparent decoder, after LayerDiffuse UNet1024 (github.com/lllyasviel/LayerDiffuse, Apache-2.0) ----------
class AlphaDecoder(nn.Module):
    def __init__(self):
        super().__init__()
        from diffusers.models.unets.unet_2d_blocks import UNetMidBlock2D, get_down_block, get_up_block
        ch = (32, 32, 64, 128, 256, 512, 512)
        down = ["DownBlock2D"] * 4 + ["AttnDownBlock2D"] * 3
        kw = dict(temb_channels=None, resnet_eps=1e-5, resnet_act_fn="silu", resnet_groups=4, attention_head_dim=8,
                  resnet_time_scale_shift="default")
        self.conv_in = nn.Conv2d(3, ch[0], 3, padding=1)
        self.latent_conv_in = nn.Conv2d(4, ch[2], 1)
        self.down_blocks, self.up_blocks = nn.ModuleList(), nn.ModuleList()
        o = ch[0]
        for i, t in enumerate(down):
            inp, o = o, ch[i]
            last = i == len(ch) - 1
            self.down_blocks.append(get_down_block(t, num_layers=2, in_channels=inp, out_channels=o, add_downsample=not last,
                                                   downsample_padding=1, downsample_type="conv", **kw))
        self.mid_block = UNetMidBlock2D(in_channels=ch[-1], temb_channels=None, dropout=0.0, resnet_eps=1e-5, resnet_act_fn="silu",
                                        output_scale_factor=1, resnet_time_scale_shift="default", attention_head_dim=8,
                                        resnet_groups=4, attn_groups=None, add_attention=True)
        rev = ch[::-1]
        o = rev[0]
        for i, t in enumerate(["AttnUpBlock2D"] * 3 + ["UpBlock2D"] * 4):
            prev, o = o, rev[i]
            self.up_blocks.append(get_up_block(t, num_layers=3, in_channels=rev[min(i + 1, len(ch) - 1)], out_channels=o,
                                               prev_output_channel=prev, add_upsample=i != len(ch) - 1, upsample_type="conv", **kw))
        self.conv_norm_out = nn.GroupNorm(4, ch[0], eps=1e-5)
        self.conv_out = nn.Conv2d(ch[0], 4, 3, padding=1)

    def forward(self, x, latent):
        s = self.conv_in(x)
        res = (s,)
        for i, b in enumerate(self.down_blocks):
            if i == 3:
                s = s + self.latent_conv_in(latent)
            s, r = b(hidden_states=s, temb=None)
            res += r
        s = self.mid_block(s, None)
        for b in self.up_blocks:
            n = len(b.resnets)
            r, res = res[-n:], res[:-n]
            s = b(s, r, None)
        return self.conv_out(F.silu(self.conv_norm_out(s)))

    def run(self, rgb, latent, augs=4):
        ys = []
        for k in range(augs):  # flips average out decoder noise
            dims = [d for d, on in ((2, k & 1), (3, k & 2)) if on]
            f = (lambda t: torch.flip(t, dims)) if dims else (lambda t: t)
            ys.append(f(self(f(rgb), f(latent))).clip(0, 1).float().cpu())
        return torch.stack(ys).median(0).values


# ---------- renderer: encode -> sample -> decode, only one network in VRAM at a time ----------
def free():
    gc.collect()
    torch.cuda.empty_cache()


def load_vae():
    from diffusers import AutoencoderKL
    vae = AutoencoderKL.from_pretrained(SPLIT / "vae", torch_dtype=torch.float32).to(DEV).eval()
    vae.enable_tiling()  # wide tiles: only very large pictures are split
    vae.tile_sample_min_size, vae.tile_latent_min_size = 768, 96
    return vae


def to_img(t):
    return Image.fromarray((t[0].permute(1, 2, 0).cpu().numpy() * 255).round().astype("uint8"))


_betas = torch.linspace(0.00085 ** 0.5, 0.012 ** 0.5, 1000, dtype=torch.float64) ** 2
_ac = torch.cumprod(1 - _betas, 0)
ALL_SIGMAS = ((1 - _ac) / _ac).sqrt()


def sigmas(n, strength):
    total = max(int(round(n / strength)), n)
    ts = torch.linspace(999, 0, total)[-n:]
    lo = ts.floor().long()
    s = torch.lerp(ALL_SIGMAS[lo], ALL_SIGMAS[(lo + 1).clamp(max=999)], (ts - lo).double())
    return torch.cat([s, torch.zeros(1, dtype=s.dtype)]), ts


@torch.inference_mode()
def sample(unet, emb, w, h, seed, steps=26, cfg=5.0, init=None, mask=None, strength=1.0):
    ctx, pooled = emb
    g = torch.Generator("cpu").manual_seed(seed)

    def noise():
        return torch.randn((1, 4, h // 8, w // 8), generator=g).to(DEV)
    n = steps if init is None else max(int(round(steps * strength)), 6)
    sig, ts = sigmas(n, 1.0 if init is None else strength)
    x = noise() * (float(sig[0]) if init is not None else math.sqrt(1 + float(sig[0]) ** 2))
    if init is not None:
        init = init.to(DEV)
        x = x + init
    ids = torch.tensor([[h, w, 0, 0, h, w]], device=DEV, dtype=torch.float16)
    for i in range(n):
        s, sn = float(sig[i]), float(sig[i + 1])
        inp, tt = (x / math.sqrt(s * s + 1)).to(torch.float16), ts[i].to(DEV)
        u, c = (unet(inp, tt, encoder_hidden_states=ctx[k:k + 1], added_cond_kwargs={"text_embeds": pooled[k:k + 1], "time_ids": ids}).sample.float()
                for k in (0, 1))
        den = x - s * (u + cfg * (c - u))
        if mask is not None:  # differential: soft mask values join in progressively
            m = (mask > 1 - (i + 1) / n * 0.999).float() if i < n - 1 else (mask > 0).float()
            den = den * m + init * (1 - m)
        up = min(sn, math.sqrt(max(sn * sn * (s * s - sn * sn) / (s * s), 0)))
        dn = math.sqrt(max(sn * sn - up * up, 0))
        x = x + (x - den) / s * (dn - s)
        if sn > 0:
            x = x + noise() * up
    return x.cpu()


OV = 160


def tiles(W, H, T):
    def starts(L):
        if L <= T:
            return [0]
        k = math.ceil((L - OV) / (T - OV))
        return [int(round(i * (L - T) / (k - 1) / 8)) * 8 for i in range(k)]
    return [(x, y, min(T, W), min(T, H)) for y in starts(H) for x in starts(W)]


def tile_source(j):
    src = Image.open(ROOT / j["init"])
    if j.get("crop"):
        src = src.crop(j["crop"])
    if src.mode == "RGBA":
        bg = Image.new("RGBA", src.size, tuple(j.get("bg", (150, 146, 158))) + (255,))
        bg.alpha_composite(src)
        src = bg
    W, H = [int(round(v * j.get("scale", 2) / 8)) * 8 for v in src.size]
    return src.convert("RGB").resize((W, H), Image.LANCZOS)


@torch.inference_mode()
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs")
    ap.add_argument("--style", type=float, default=0.0)
    ap.add_argument("--ld", action="store_true")
    a = ap.parse_args()
    jobs = [j for j in json.loads(Path(a.jobs).read_text(encoding="utf-8")) if not (OUT / f"{j['id']}.png").exists()]
    if not jobs:
        return print("nothing to do")
    for j in jobs:
        (OUT / j["id"]).parent.mkdir(parents=True, exist_ok=True)
    encode_prompts([j["prompt"] + QUALITY for j in jobs] + [j.get("neg", "") + NEG for j in jobs])

    # 1. encode pictures that serve as starting points
    inits = {}
    if any(j.get("init") for j in jobs):
        vae = load_vae()
        sf = vae.config.scaling_factor

        def enc(img):
            x = torch.from_numpy(np.asarray(img.convert("RGB")).copy()).permute(2, 0, 1)[None].to(DEV).float() / 127.5 - 1
            return (vae.encode(x).latent_dist.mode() * sf).cpu()
        for j in jobs:
            if j.get("mode") == "tile":
                src = tile_source(j)
                j["size"] = src.size
                inits[j["id"]] = [enc(src.crop((x, y, x + w, y + h))) for x, y, w, h in tiles(*src.size, j.get("tile", 1024))]
            elif j.get("init"):
                inits[j["id"]] = enc(Image.open(ROOT / j["init"]).convert("RGB").resize((j["w"], j["h"]), Image.LANCZOS))
        del vae
        free()

    # 2. sample
    t = time.time()
    unet = load_unet(a.style, a.ld)
    print(f"loaded style={a.style} ld={a.ld} in {time.time() - t:.0f}s, vram {torch.cuda.memory_allocated() / 1e9:.2f} GB", flush=True)
    lat = {}
    for j in jobs:
        t, i = time.time(), j["id"]
        emb = load_pair(j["prompt"] + QUALITY, j.get("neg", "") + NEG)
        kw = dict(steps=j.get("steps", 26), cfg=j.get("cfg", 5.0))
        if j.get("mode") == "tile":
            lat[i] = [sample(unet, emb, w, h, j["seed"] + k, init=z, strength=j.get("strength", 0.3), **kw)
                      for k, ((_, _, w, h), z) in enumerate(zip(tiles(*j["size"], j.get("tile", 1024)), inits[i]))]
        else:
            init, mask = inits.get(i), None
            if j.get("zinit"):  # exact latent of an earlier render: everything outside the mask stays the same figure
                init = load_file(OUT / f"{j['zinit']}.z.safetensors")["z"]
            if j.get("mask"):
                m = Image.open(ROOT / j["mask"]).convert("L").resize((j["w"] // 8, j["h"] // 8), Image.BOX)
                mask = torch.from_numpy(np.asarray(m).copy())[None, None].float().to(DEV) / 255
            lat[i] = sample(unet, emb, j["w"], j["h"], j["seed"], init=init, mask=mask, strength=j.get("strength", 1.0), **kw)
            save_file({"z": lat[i].contiguous()}, str(OUT / f"{i}.z.safetensors"))
        print(f"sampled {i} {time.time() - t:.0f}s", flush=True)
    del unet
    free()

    # 3. decode
    vae = load_vae()
    sf = vae.config.scaling_factor
    alpha = None
    if a.ld:
        alpha = AlphaDecoder()
        alpha.load_state_dict(load_file(LD_DEC))
        alpha.to(DEV, torch.float16).eval()

    def dec(z):
        return (vae.decode(z.to(DEV) / sf).sample.float() * 0.5 + 0.5).clip(0, 1)
    for j in jobs:
        i = j["id"]
        if j.get("mode") == "tile":
            W, H = j["size"]
            acc, wt = np.zeros((H, W, 3), "f4"), np.zeros((H, W, 1), "f4")
            for (x, y, w, h), z in zip(tiles(W, H, j.get("tile", 1024)), lat[i]):
                out = np.asarray(to_img(dec(z)), "f4")

                def ramp(n, lead, tail):
                    r = np.full(n, float(OV))
                    r = np.minimum(r, np.arange(n) + 1) if lead else r
                    return np.minimum(r, np.arange(n)[::-1] + 1) if tail else r
                m = (ramp(h, y > 0, y + h < H)[:, None] * ramp(w, x > 0, x + w < W)[None] / OV ** 2)[..., None].astype("f4")
                acc[y:y + h, x:x + w] += out * m
                wt[y:y + h, x:x + w] += m
            img = Image.fromarray((acc / wt).round().clip(0, 255).astype("uint8"))
        else:
            rgb = dec(lat[i])
            free()
            if alpha is not None and not j.get("init"):
                y = alpha.run(rgb.to(torch.float16), (lat[i].to(DEV) / sf).to(torch.float16))
                rgb = torch.cat([y[:, 1:], y[:, :1]], 1)
            img = to_img(rgb)
        img.save(OUT / f"{i}.png")
        free()
        print(f"done {i} {img.size}", flush=True)


if __name__ == "__main__":
    main()
