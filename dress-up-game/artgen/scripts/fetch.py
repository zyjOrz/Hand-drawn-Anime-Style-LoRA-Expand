"""Resumable multi-connection downloader with SHA256 verification.

usage: fetch.py <models|torch>
TLS certificates are verified normally (Python default context).
"""
import hashlib
import json
import os
import re
import ssl
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CTX = ssl.create_default_context()
UA = {"User-Agent": "python-urllib"}
SEG = 16 * 1024 * 1024


def get(url, headers=None, timeout=30):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    return urllib.request.urlopen(req, timeout=timeout, context=CTX)


def retry(fn, tries=12):
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # flaky network: back off and try again
            if i == tries - 1:
                raise
            time.sleep(min(1.0 + i, 6))


def text(url):
    return retry(lambda: get(url).read().decode("utf-8", "replace"))


def hf_job(repo, name, dest):
    meta = json.loads(text(f"https://huggingface.co/api/models/{repo}?blobs=true"))
    f = next(s for s in meta["siblings"] if s["rfilename"] == name)
    return (f"https://huggingface.co/{repo}/resolve/main/{name}", ROOT / dest / name,
            f["size"], f["lfs"]["sha256"])


def wheel_job(pkg, version, dest):
    index = text(f"https://download-r2.pytorch.org/whl/cu126/{pkg}/")
    pat = rf'href="([^"]*{pkg}-{re.escape(version)}%2Bcu126-cp312-cp312-win_amd64\.whl)#sha256=([0-9a-f]{{64}})"'
    url, sha = re.search(pat, index).groups()
    if url.startswith("/"):
        url = "https://download-r2.pytorch.org" + url
    size = retry(lambda: int(get(url, {"Range": "bytes=0-0"}).headers["Content-Range"].split("/")[1]))
    name = url.rsplit("/", 1)[1].replace("%2B", "+")
    return url, ROOT / dest / name, size, sha


def fetch(job, workers):
    url, path, size, sha = job
    path.parent.mkdir(parents=True, exist_ok=True)
    part, state = path.with_suffix(path.suffix + ".part"), path.with_suffix(path.suffix + ".json")
    if path.exists() and path.stat().st_size == size:
        print(f"have {path.name}", flush=True)
        return
    done = set(json.loads(state.read_text())) if state.exists() and part.exists() else set()
    if not part.exists():
        with open(part, "wb") as f:
            f.truncate(size)
    lock, t0, last, got = threading.Lock(), time.time(), [time.time()], [0]

    def seg(i):
        a, b = i * SEG, min((i + 1) * SEG, size) - 1

        def once():
            with get(url, {"Range": f"bytes={a}-{b}"}) as r:
                if r.status != 206:
                    raise IOError(f"status {r.status}")
                data = r.read()
            if len(data) != b - a + 1:
                raise IOError("short read")
            return data

        data = retry(once)
        with lock:
            with open(part, "r+b") as f:
                f.seek(a)
                f.write(data)
            done.add(i)
            got[0] += len(data)
            state.write_text(json.dumps(sorted(done)))
            if time.time() - last[0] > 20:
                last[0] = time.time()
                print(f"{path.name}: {len(done) * SEG / size:.0%}  {got[0] / (time.time() - t0) / 1e6:.1f} MB/s", flush=True)

    todo = [i for i in range((size + SEG - 1) // SEG) if i not in done]
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(seg, todo))
    h = hashlib.sha256()
    with open(part, "rb") as f:
        while chunk := f.read(8 << 20):
            h.update(chunk)
    if h.hexdigest() != sha:
        state.unlink()
        raise SystemExit(f"SHA256 MISMATCH for {path.name}")
    os.replace(part, path)
    state.unlink()
    print(f"OK {path.name} {size / 1e9:.2f} GB sha256 verified in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "models":
        jobs = [
            hf_job("LayerDiffusion/layerdiffusion-v1", "vae_transparent_decoder.safetensors", "models/ld_decoder"),
            hf_job("LayerDiffusion/layerdiffusion-v1", "layer_xl_transparent_attn.safetensors", "models/ld_attn"),
            hf_job("cagliostrolab/animagine-xl-4.0", "animagine-xl-4.0-opt.safetensors", "models/animagine"),
        ]
    else:
        jobs = [wheel_job("torchvision", "0.24.1", "wheels"), wheel_job("torch", "2.9.1", "wheels")]
    for j in jobs:
        fetch(j, 8)
