"""Writes the browser version of the map and its game.  python3 Tools/export_walk.py <output folder> [pyodide folder]   (needs Pillow)

The pyodide folder is the unpacked npm package "pyodide" (0.27.0); without it the page shows the map but does not play."""
import json
import math
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Content", "Python"))
from redrooms_map import layout as L  # noqa: E402

out = sys.argv[1]
os.makedirs(os.path.join(out, "tex"), exist_ok=True)
shutil.copy(os.path.join(HERE, "walk", "index.html"), out)
for kind in {v[0] for v in L.SURFACE.values()}:
    Image.open(os.path.join(HERE, "map_textures", kind + ".png")).convert("L").save(os.path.join(out, "tex", kind + ".jpg"), quality=82)
shapes, mats = ["Cube", "Cylinder", "Sphere", "Cone"], list(L.COLORS)
rows = []


def row(shape, color, c, s, tilt, solid, top, rm, hidden=False, dyn=-1):
    rows.append([shapes.index(shape), mats.index(color)] + [round(v, 1) for v in (*c, *s)] + [tilt, int(solid), int(top), rm, int(hidden), dyn])


names, moving = list(L.ROOMS), list(L.PLAY.DYN)
for i, n in enumerate(names):
    r = L.ROOMS[n]
    for part, c, s, color in L.walls(n):
        row("Cube", color, c, s, 0, True, part == "Ceiling", i)
for p in L.PIECES + [q for v in L.DOLL_PARTS.values() for q in v]:
    # "top" pieces hide the view from above, so the overview leaves them out
    hide = any(k in p["name"] for k in ("Truss_", "Beam_", "Cord", "Shade", "Arch_", "Crane_"))
    row(p["shape"], p["color"], p["c"], p["s"], p["rot"][2], p["solid"], hide, names.index(p["room"]), p.get("hidden", False), moving.index(p["dyn"]) if p.get("dyn") else -1)
data = dict(mats=[[*L.COLORS[m], *L.SURFACE[m]] for m in mats], rows=rows,
            rooms=[[n, r["x0"], r["y0"], r["x1"], r["y1"], r["z"], r["h"]] for n, r in L.ROOMS.items()],
            lights=[[*d["p"], d["color"], d["power"], d["radius"]] for d in L.LIGHTS],
            texts=[[t["text"], *t["p"], t["yaw"], t["size"], *t["color"]] for t in L.TEXTS],
            route=L.ESCAPE, escape=round(sum(math.dist(a[:3], b[:3]) for a, b in zip(L.ESCAPE, L.ESCAPE[1:]) if math.dist(a[:3], b[:3]) < 3000) / 100),
            dyn=[[k, *v] for k, v in L.PLAY.DYN.items()], tour=L.PLAY.TOUR, jumps=[j[:3] for j in L.PLAY.JUMPS], tints=L.PLAY.LIGHT_COLORS,
            cams=[[c["name"], *c["p"], *c["look"], c["fov"]] for c in L.CAMERAS], area=round(L.AREA))
with open(os.path.join(out, "map.json"), "w") as f:
    json.dump(data, f, separators=(",", ":"))
# the rules of the game run in the page from the very same Python files
SRC = os.path.join(HERE, "..", "Content", "Python", "redrooms_map")
with open(os.path.join(out, "code.json"), "w") as f:
    json.dump({n: open(os.path.join(SRC, n), encoding="utf-8").read() for n in sorted(os.listdir(SRC)) if n.endswith(".py")}, f)
if len(sys.argv) > 2:       # the folder of an unpacked "pyodide" npm package
    os.makedirs(os.path.join(out, "py"), exist_ok=True)
    for n in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"):
        shutil.copy(os.path.join(sys.argv[2], n), os.path.join(out, "py"))
print(len(rows), "pieces")
