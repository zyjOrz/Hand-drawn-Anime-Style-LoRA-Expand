"""Write render jobs for worn pieces.  usage: make_jobs.py <out.json> <kind> <base> <ids|all> <seeds> [strength] [steps]
   make_jobs.py <out.json> hi <base> <render ids...>   -> detail pass at 1.5x"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import designs as D

ROOT = Path(__file__).resolve().parent.parent
out, kind, base, *rest = sys.argv[1:]
BGP = "grey background"


def prompt(kind, key):
    if kind == "dress":
        return D.WHO + D.UPDO + D.DRESS[key] + ", " + BGP + D.END, "straps, " if "strapless" in D.DRESS[key] else ""
    if kind == "hair":
        return D.WHO + D.HAIR[key] + ", strapless white short slip dress, bare shoulders, " + BGP + D.END, "hat, hair ornament, jewelry, earrings, "
    return D.WHO + D.UPDO + "strapless white short slip dress, bare legs, wearing " + D.SHOES[key] + ", feet, " + BGP + D.END, "barefoot, toes, socks, "


jobs = []
if kind == "hi":
    for i in rest:
        k, name = i.split("/")
        key = name.rstrip("0123456789")
        p, n = (D.WHO + D.UPDO + "strapless white short slip dress, barefoot, " + BGP + D.END, "") if k == "base" else prompt(k, key)
        jobs.append(dict(id=f"hi/{k}_{key}", mode="tile", init=f"out/{i}.png", prompt=p, neg=n + D.NEG, scale=1.5, tile=1024, strength=0.28, seed=7, steps=26, cfg=4.5))
else:
    ids, seeds = rest[0], [int(s) for s in rest[1].split(",")]
    strength = float(rest[2]) if len(rest) > 2 else 1.0
    steps = int(rest[3]) if len(rest) > 3 else 22
    table = dict(dress=D.DRESS, hair=D.HAIR, shoes=D.SHOES)[kind]
    for key in table if ids == "all" else ids.split(","):
        m = f"masks/{kind}_{key}.png"
        for s in seeds:
            p, n = prompt(kind, key)
            jobs.append(dict(id=f"{kind}/{key}{s}", prompt=p, neg=n + D.NEG, w=832, h=1216, seed=s, steps=steps, cfg=5.0, init=base,
                             mask=m if (ROOT / m).exists() else f"masks/{kind}.png", strength=strength))
Path(ROOT / out).write_text(json.dumps(jobs, indent=1), encoding="utf-8")
print(len(jobs), "jobs ->", out)
