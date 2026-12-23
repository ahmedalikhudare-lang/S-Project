"""Checks the map without Unreal and draws what each camera sees.  python3 Tools/map_check.py <output folder>"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Content", "Python"))
from redrooms_map import layout as L  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
bad = []


def check(ok, text):
    print("ok   " if ok else "FAIL ", text)
    if not ok:
        bad.append(text)


solid, seen = [], []
for n in L.ROOMS:
    for (name, c, s, col) in L.walls(n):
        solid.append((n + "/" + name, c, s, col))
seen += solid
for p in L.PIECES:
    s = p["s"]
    if p["rot"][2]:   # a turned ramp: draw it as short steps
        a = math.radians(p["rot"][2])
        for i in range(12):
            t = (i - 5.5) / 12 * s[1]
            seen.append((p["name"], (p["c"][0], p["c"][1] + t * math.cos(a), p["c"][2] + t * math.sin(a)), (s[0], s[1] / 12, 24), p["color"]))
        continue
    seen.append((p["room"] + "/" + p["name"], p["c"], s, p["color"]))
    if p["solid"]:
        solid.append((p["room"] + "/" + p["name"], p["c"], s, p["color"]))
lo = np.array([[c[i] - s[i] / 2 for i in range(3)] for _, c, s, _ in solid])
hi = np.array([[c[i] + s[i] / 2 for i in range(3)] for _, c, s, _ in solid])


def hits(p, half, height, step=0):
    a = np.array([p[0] - half, p[1] - half, p[2] + step + .5])
    b = np.array([p[0] + half, p[1] + half, p[2] + height])
    m = np.all((lo < b) & (hi > a), axis=1)
    return [solid[i][0] for i in np.flatnonzero(m)]


# rooms must not run into each other
names = list(L.ROOMS)
labels = [p["room"] + "/" + p["name"] for p in L.PIECES]
check(len(set(labels)) == len(labels), "every piece has its own name")
for i, a in enumerate(names):
    for b in names[i + 1:]:
        A, B = L.ROOMS[a], L.ROOMS[b]
        over = min(A["x1"], B["x1"]) - max(A["x0"], B["x0"]) > 0 and min(A["y1"], B["y1"]) - max(A["y0"], B["y0"]) > 0 \
            and min(A["z"] + A["h"], B["z"] + B["h"]) - max(A["z"], B["z"]) > -40 + 1
        if over:
            check(False, "%s and %s overlap" % (a, b))
# each prop stays inside its room
for p in L.PIECES:
    r = L.ROOMS[p["room"]]
    if not all(r[k + "0"] - 1 <= p["c"][i] - p["s"][i] / 2 and p["c"][i] + p["s"][i] / 2 <= r[k + "1"] + 1 for i, k in enumerate("xy")):
        check(False, "%s sticks out of %s" % (p["name"], p["room"]))

for doll, nodes in L.DOLLS.items():
    w, h = L.DOLL_SIZE[doll]
    for place, p, yaw in nodes:
        hh = 100 if (doll, place) in L.CRAWLS else h
        x = hits(p, w / 2 * .8, hh)
        check(not x, "%s fits at %s %s" % (doll, place, x or ""))

# the player can walk from the basement to every place (30 cm wide, 45 cm step)
CELL = 25


def ground(x, y, z):
    m = (lo[:, 0] < x + 15) & (hi[:, 0] > x - 15) & (lo[:, 1] < y + 15) & (hi[:, 1] > y - 15) & (hi[:, 2] <= z + 45) & (hi[:, 2] >= z - 60)
    return hi[m, 2].max() if m.any() else None


start = (0, -500, 0.0)
todo, done = deque([start]), {(0, -500 // CELL, 0): None}
while todo:
    x, y, z = todo.popleft()
    for dx, dy in ((CELL, 0), (-CELL, 0), (0, CELL), (0, -CELL)):
        q = (x + dx, y + dy)
        g = ground(q[0], q[1], z)
        if g is None or hits((q[0], q[1], g), 15, 180):
            continue
        k = (q[0] // CELL, q[1] // CELL, round(g / 100))
        if k not in done:
            done[k] = (x, y, z)
            todo.append((q[0], q[1], float(g)))
reach = {(k[0], k[1]): k[2] for k in done}


def reached(x, y, z, r=5):
    return any((int(x // CELL) + i, int(y // CELL) + j, round(z / 100) + k) in done for i in range(-r, r + 1) for j in range(-r, r + 1) for k in (-1, 0, 1))


for n, (x, y) in dict(Studio=(-200, 0), Bathroom=(0, 800), Stairs=(0, -700), Backstage=(100, -2200), Stage=(-700, -3700), Tunnel=(850, 0),
                      Station=(1900, -3200), Maintenance=(300, 800), Workshop=(200, 0)).items():
    check(reached(x, y, L.ROOMS[n]["z"]), "the player can walk to " + n)
length = 0
for a, b in zip(L.CHASE, L.CHASE[1:]):
    d = math.dist(a, b)
    length += d
    n = max(int(d / 20), 1)
    flat = abs(a[2] - b[2]) < 1
    if flat:
        for i in range(n + 1):
            p = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
            x = hits(p, 30, 185)
            if x:
                check(False, "chase blocked near %s by %s" % ([round(v) for v in p], x))
                break
check(all(reached(*p) for p in L.CHASE), "the chase path can be walked, %.0f m" % (length / 100))

# pictures
LO = np.array([[c[i] - s[i] / 2 for i in range(3)] for _, c, s, _ in seen])
HI = np.array([[c[i] + s[i] / 2 for i in range(3)] for _, c, s, _ in seen])
COL = np.array([L.COLORS[c] for *_, c in seen])
MAT = [c for *_, c in seen]
KINDS = sorted({v[0] for v in L.SURFACE.values()})
TEX = np.stack([np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map_textures", k + ".png")).convert("L")) / 255.0 for k in KINDS])
LC = {"red": (1, .16, .1), "warm": (1, .75, .47), "sick": (.84, .88, .47), "blue_cold": (.47, .65, 1)}
DC = {"Father": (.7, .05, .05), "Mother": (.95, .6, .75), "Child": (.2, .6, 1)}


def cast(o, d, LO, HI):
    with np.errstate(divide="ignore", invalid="ignore"):
        t1, t2 = (LO - o)[None] / d[:, None], (HI - o)[None] / d[:, None]
    a, b = np.minimum(t1, t2), np.maximum(t1, t2)
    near, far = a.max(2), b.min(2)
    near = np.where((near < far) & (near > 1), near, 1e9)
    i = near.argmin(1)
    return near[np.arange(len(d)), i], i, a[np.arange(len(d)), i].argmax(1)


def shot(cam, W=320, H=180):
    o = np.array(cam["p"], float)
    f = np.array(cam["look"], float) - o
    f /= np.linalg.norm(f)
    r = np.cross([0, 0, 1], f)
    r /= np.linalg.norm(r)
    u = np.cross(f, r)
    k = math.tan(math.radians(cam["fov"] / 2))
    xs, ys = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2)
    d = f + xs.reshape(-1, 1) * k * r + ys.reshape(-1, 1) * k * H / W * u
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[np.abs(d) < 1e-6] = 1e-6
    bl, bh, bc = [LO], [HI], [COL]
    first = len(LO)
    who, notes = [], []
    for doll, nodes in L.DOLLS.items():
        for place, p, yaw in nodes:
            if place == cam["name"]:
                w, h = L.DOLL_SIZE[doll]
                bl.append(np.array([[p[0] - w / 2, p[1] - w / 2, p[2]]]))
                bh.append(np.array([[p[0] + w / 2, p[1] + w / 2, p[2] + h]]))
                bc.append(np.array([DC[doll]]))
                who.append(doll)
    bl, bh, bc = np.vstack(bl), np.vstack(bh), np.vstack(bc)
    t = np.empty(len(d)); i = np.empty(len(d), int); ax = np.empty(len(d), int)
    for a in range(0, len(d), 4096):
        t[a:a + 4096], i[a:a + 4096], ax[a:a + 4096] = cast(o, d[a:a + 4096], bl, bh)
    for n, doll in enumerate(who):
        share = float((i == first + n).mean())
        notes.append((share > .008, "%s sees %s (%.1f%% of the picture)" % (cam["name"], doll, share * 100)))
    c = bc[i].copy()
    pos = o + d * t[:, None]
    nrm = np.zeros_like(d)
    nrm[np.arange(len(d)), ax] = -np.sign(d[np.arange(len(d)), ax])
    mats = MAT + ["pearl"] * len(who)
    kind = np.array([KINDS.index(L.SURFACE[m][0]) for m in mats])[i]
    size = np.array([L.SURFACE[m][1] for m in mats])[i]
    glow = np.array([L.SURFACE[m][4] for m in mats])[i]
    uv = np.where((ax == 2)[:, None], pos[:, [1, 0]], np.where((ax == 0)[:, None], pos[:, [1, 2]], pos[:, [0, 2]])) / size[:, None]
    c *= TEX[kind, (uv[:, 1] * 512).astype(int) % 512, (uv[:, 0] * 512).astype(int) % 512][:, None]
    lit = np.full_like(c, .035)
    room = L.ROOMS[cam["room"]]
    for l in L.LIGHTS:
        v = np.array(l["p"]) - pos
        dist = np.linalg.norm(v, axis=1)
        k = np.clip((nrm * v).sum(1) / np.maximum(dist, 1), 0, 1) * np.clip(1 - (dist / l["radius"]) ** 4, 0, 1) ** 2 / (1 + (dist / 130) ** 2)
        lit += np.outer(k * l["power"] / 160, LC[l["color"]]) * (l["room"] == cam["room"] or dist.min() < 0)
    c = c * lit + bc[i] * (glow > 0)[:, None] * .9
    im = Image.fromarray((np.clip(c / (c + .55) * 1.6, 0, 1) ** .55 * 255).astype("uint8").reshape(H, W, 3))
    ImageDraw.Draw(im).text((6, 4), cam["name"], fill="white")
    return im, notes


W, H = 360, 202
sheet = Image.new("RGB", (W * 3, H * 3))
cams = L.CAMERAS + [dict(name="Studio chair", room="Studio", p=(20, 0, 125), look=(300, 0, 140), fov=100),
                    dict(name="Studio left and back", room="Studio", p=(380, 520, 170), look=(-300, -400, 110), fov=95)]
with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
    for n, (im, notes) in enumerate(pool.map(shot, cams, [W] * len(cams), [H] * len(cams))):
        sheet.paste(im, (W * (n % 3), H * (n // 3)))
        for ok, text in notes:
            check(ok, text)
sheet.save(os.path.join(OUT, "map_cameras.png"))

K = 0.2
X0, Y0 = -900, -4300
plan = Image.new("RGB", (int(5650 * K) + 20, int(3500 * K) + 20), (18, 18, 20))
d = ImageDraw.Draw(plan)


def pt(x, y):
    return ((y - Y0) * K + 10, (2600 - x) * K + 10)


for n, r in L.ROOMS.items():
    a, b = pt(r["x1"], r["y0"]), pt(r["x0"], r["y1"])
    d.rectangle([a[0], a[1], b[0], b[1]], outline=(200, 60, 60) if r["z"] < 400 else (150, 150, 150))
    d.text((a[0] + 5, a[1] + 4), n, fill=(255, 255, 255))
for doll, nodes in L.DOLLS.items():
    q = [pt(*p[:2]) for _, p, _ in nodes]
    col = tuple(int(v * 255) for v in DC[doll])
    d.line(q, fill=col, width=2)
    for x, y in q:
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col)
d.line([pt(*p[:2]) for p in L.CHASE], fill=(255, 210, 0), width=1)
plan.save(os.path.join(OUT, "map_plan.png"))
print("%d boxes, %d lights" % (len(seen), len(L.LIGHTS)))
print("ALL PASSED" if not bad else "%d FAILED" % len(bad))
sys.exit(bool(bad))
