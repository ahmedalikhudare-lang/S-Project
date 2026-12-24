"""Writes the browser version of the map and its game.  python3 Tools/export_walk.py <output folder>   (needs Pillow)

The page plays by walk/rules.js, a copy of night.py and game.py; Tools/parity_check.py keeps the two the same."""
import json
import math
import os
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Content", "Python"))
from redrooms_map import game as G, layout as L, night as N  # noqa: E402

out = sys.argv[1]
os.makedirs(os.path.join(out, "tex"), exist_ok=True)
shutil.copy(os.path.join(HERE, "walk", "index.html"), out)
shutil.copy(os.path.join(HERE, "walk", "rules.js"), out)
for kind in {v[0] for v in L.SURFACE.values()}:
    Image.open(os.path.join(HERE, "map_textures", kind + ".png")).convert("L").save(os.path.join(out, "tex", kind + ".jpg"), quality=82)
shapes, mats = ["Cube", "Cylinder", "Sphere", "Cone"], list(L.COLORS)
rows = []


def row(shape, color, c, s, tilt, solid, top, rm, hidden=False, dyn=-1):
    rows.append([shapes.index(shape), mats.index(color)] + [round(v, 1) for v in (*c, *s)] + [tilt, int(solid), int(top), rm, int(hidden), dyn])


names, moving = list(L.ROOMS), list(L.PLAY.DYN) + ["DOLL_" + d for d in L.DOLLS]
of_doll = {id(q): "DOLL_" + d for d, v in L.DOLL_PARTS.items() for q in v}
for i, n in enumerate(names):
    r = L.ROOMS[n]
    for part, c, s, color in L.walls(n):
        row("Cube", color, c, s, 0, True, part == "Ceiling", i)
for p in L.PIECES + [q for v in L.DOLL_PARTS.values() for q in v]:
    # "top" pieces hide the view from above, so the overview leaves them out
    hide = any(k in p["name"] for k in ("Truss_", "Beam_", "Cord", "Shade", "Arch_", "Crane_"))
    row(p["shape"], p["color"], p["c"], p["s"], p["rot"][2], p["solid"], hide, names.index(p["room"]), p.get("hidden", False), moving.index(p.get("dyn") or of_doll[id(p)]) if p.get("dyn") or id(p) in of_doll else -1)
data = dict(mats=[[*L.COLORS[m], *L.SURFACE[m]] for m in mats], rows=rows,
            rooms=[[n, r["x0"], r["y0"], r["x1"], r["y1"], r["z"], r["h"]] for n, r in L.ROOMS.items()],
            lights=[[*d["p"], d["color"], d["power"], d["radius"]] for d in L.LIGHTS],
            texts=[[t["text"], *t["p"], t["yaw"], t["size"], *t["color"]] for t in L.TEXTS],
            route=L.ESCAPE, escape=round(sum(math.dist(a[:3], b[:3]) for a, b in zip(L.ESCAPE, L.ESCAPE[1:]) if math.dist(a[:3], b[:3]) < 3000) / 100),
            dyn=[[k, *v] for k, v in L.PLAY.DYN.items()] + [["DOLL_" + d, *v[0][1]] for d, v in L.DOLLS.items()],
            dolls={d: v[0][2] for d, v in L.DOLLS.items()}, dollsAt=L.DOLLS,
            night={k: getattr(N, k) for k in ("SIDE", "RULE", "HOUR", "NIGHTS", "HOLD", "TEXT", "CHAT", "NAMES", "FACE", "VOTE", "SPELL", "LOVED")}, gameChat=G.CHAT,
            play={k: getattr(L.PLAY, k) for k in ("START", "CHECK", "INDEX", "ITEMS", "MISSIONS", "LOCKS", "CRUSH", "LASER", "ZONES", "DEAD", "CHASES", "END", "TEXT", "DYN", "LIFTS")}, chair=L.PLAYER["p"], tour=L.PLAY.TOUR, jumps=[j[:3] for j in L.PLAY.JUMPS], tints=L.PLAY.LIGHT_COLORS,
            cams=[[c["name"], *c["p"], *c["look"], c["fov"]] for c in L.CAMERAS], area=round(L.AREA))
with open(os.path.join(out, "map.json"), "w") as f:
    json.dump(data, f, separators=(",", ":"))
print(len(rows), "pieces")
