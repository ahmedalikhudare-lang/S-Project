"""Checks the map without Unreal and draws what each camera sees.  python3 Tools/map_check.py <output folder>"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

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
    if p["solid"] and not p.get("dyn") and not p["name"].startswith(("Bridge", "Floors")):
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

# where the player can walk: one grid of 25 cm cells per floor (56 cm wide body, 45 cm step, crouching to 100 cm where it is low), joined by the stairs
CELL = 25
GX, GY = -900, -11100
NX, NY = (21500 - GX) // CELL, (9100 - GY) // CELL


def floor_map(z):
    free = np.zeros((NX, NY), bool)
    for r in L.ROOMS.values():
        if abs(r["z"] - z) < 1:
            free[int((r["x0"] - GX) // CELL):int((r["x1"] - GX) // CELL), int((r["y0"] - GY) // CELL):int((r["y1"] - GY) // CELL)] = True
    for i in np.flatnonzero((lo[:, 2] < z + 100) & (hi[:, 2] > z + 45)):
        a = np.ceil((lo[i, :2] - 28 - (GX, GY)) / CELL - .5).astype(int).clip(0)
        b = np.floor((hi[i, :2] + 28 - (GX, GY)) / CELL - .5).astype(int)
        free[a[0]:b[0] + 1, a[1]:b[1] + 1] = False
    return ndimage.label(free)[0]


FLOORS = {z: floor_map(z) for z in (0.0, L.F, -1400.0)}


def spot(x, y, z, r=6):
    """The connected area near a point (0 = blocked)."""
    m = FLOORS[z]
    i, j = int((x - GX) // CELL), int((y - GY) // CELL)
    w = m[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
    w = w[w > 0]
    return 0 if not len(w) else int(np.bincount(w).argmax())


for n, (x, y) in dict(Studio=(-200, 0), Bathroom=(0, 800)).items():
    check(spot(x, y, 0.0) == spot(0, -700, 0.0) != 0, "the player can walk from the stairs to " + n)
MAIN = spot(850, 0, L.F)
check(MAIN and spot(100, -2200, L.F) == MAIN, "the top of the stairs leads to the tunnel")


def share(n, label):
    r = L.ROOMS[n]
    m = FLOORS[r["z"]][int((r["x0"] - GX) // CELL):int((r["x1"] - GX) // CELL), int((r["y0"] - GY) // CELL):int((r["y1"] - GY) // CELL)]
    return (m == label).sum() / max((m > 0).sum(), 1)


# the fenced path: from each hall's way in, the floor you can reach touches the way out and stays a small part of the hall
P = L.PLAY
STAIRS = {"EscapeDown", "EscapeUp", "DeepStairs", "Stairs"}
route_ok, last = True, None
for a, b in zip(L.ROUTE, L.ROUTE[1:]):
    if a in STAIRS or b in STAIRS or a == "Tunnel":
        continue
    ra, rb = L.ROOMS[a], L.ROOMS[b]
    pa = P.CHECK[a][:2] if a in P.WALK else ((ra["x0"] + ra["x1"]) / 2, (ra["y0"] + ra["y1"]) / 2)
    pb = P.CHECK[b][:2] if b in P.WALK else ((rb["x0"] + rb["x1"]) / 2, (rb["y0"] + rb["y1"]) / 2)
    if not (spot(*pa, ra["z"], 3) and spot(*pa, ra["z"], 3) == spot(*pb, rb["z"], 3)):
        check(False, "no way from %s to %s" % (a, b))
        route_ok = False
check(route_ok, "with its doors open, the way leads through all %d places" % len(L.ROUTE))
for n in P.WALK:
    r = L.ROOMS[n]
    m = FLOORS[r["z"]][int((r["x0"] - GX) // CELL):int((r["x1"] - GX) // CELL), int((r["y0"] - GY) // CELL):int((r["y1"] - GY) // CELL)]
    part = (m == spot(*P.CHECK[n][:2], r["z"], 3)).sum() / m.size
    check(part < .2, "%s: the fence keeps you on %.0f%% of the floor" % (n, part * 100))
for n in ("Backstage", "Stage", "Station", "Maintenance", "Workshop"):
    check(share(n, MAIN) > .9, "the player can walk to %s" % n)
for w, v in P.WALK.items():
    check(not v["left"], "%s has its challenges: %s" % (w, ", ".join(v["placed"]) or "none wanted"))
# one way only: every place on the route has just the place before it and the place after it
gates = {(p["room"], p["name"][5:]) for p in L.PIECES if p["name"].startswith("Shut_")}
links = {n: set() for n in L.ROOMS}
for o, p in zip(L.OPENINGS, L.OPENINGS[1:]):
    if o["at"] == p["at"] and o["w"] == p["w"] and o["h"] == p["h"] and o["side"][1] == p["side"][1] and o["side"][0] != p["side"][0] and not {(o["room"], p["room"]), (p["room"], o["room"])} & gates:
        A, B = L.ROOMS[o["room"]], L.ROOMS[p["room"]]
        k = o["side"][1]
        if o["room"] != p["room"] and abs(A[k + ("1" if o["side"][0] == "+" else "0")] - B[k + ("1" if p["side"][0] == "+" else "0")]) < 1:
            links[o["room"]].add(p["room"]); links[p["room"]].add(o["room"])
wrong = [n for i, n in enumerate(L.ROUTE) if i and {x for x in links[n] if not x.endswith("_Trap")} != set(L.ROUTE[i - 1:i] + L.ROUTE[i + 1:i + 2])]
check(not wrong, "one way through %d places, with no side door %s" % (len(L.ROUTE), wrong or ""))
traps = [n for n in L.ROOMS if n.endswith("_Trap")]
check(len(traps) == len(P.DEAD) >= 8 and all(len(links[n]) == 1 for n in traps), "%d lying arrows, each with a dead end behind it" % len(traps))
check(len(gates) == 10, "ten shutters are down")
for a, b in (("Step_", "Stairs"), ("DeepStep_", "DeepStairs"), ("Step_", "EscapeDown"), ("Step_", "EscapeUp")):
    tops = sorted(p["c"][2] + p["s"][2] / 2 for p in L.PIECES if p["room"] == b and p["name"].startswith(a))
    check(max(y - x for x, y in zip(tops, tops[1:])) < 20 and tops[0] - L.ROOMS[b]["z"] < 20, "%s has no step over 20 cm" % b)
length = 0
for a, b in zip(L.CHASE, L.CHASE[1:]):
    d = math.dist(a, b)
    length += d
    n = max(int(d / 20), 1)
    flat = abs(a[2] - b[2]) < 1
    if flat:
        for i in range(n + 1):
            p = [a[k] + (b[k] - a[k]) * i / n for k in range(3)]
            x = hits(p, 30, 185, 45)
            if x:
                check(False, "chase blocked near %s by %s" % ([round(v) for v in p], x))
                break
check(not bad or not any("chase" in t for t in bad), "the chase path is clear, %.0f m" % (length / 100))

# pictures
LO = np.array([[c[i] - s[i] / 2 for i in range(3)] for _, c, s, _ in seen])
HI = np.array([[c[i] + s[i] / 2 for i in range(3)] for _, c, s, _ in seen])
COL = np.array([L.COLORS[c] for *_, c in seen])
MAT = [c for *_, c in seen]
KINDS = sorted({v[0] for v in L.SURFACE.values()})
TEX = np.stack([np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map_textures", k + ".png")).convert("L")) / 255.0 for k in KINDS])
LC = {"red": (1, .16, .1), "warm": (1, .75, .47), "sick": (.84, .88, .47), "blue_cold": (.47, .65, 1)}
LC.update({k: tuple(c / 255 for c in v) for k, v in L.PLAY.LIGHT_COLORS.items()})
DC = {"Father": (.7, .05, .05), "Mother": (.95, .6, .75), "Child": (.2, .6, 1)}


CORE = np.flatnonzero((LO[:, 0] < 2600) & (LO[:, 2] > -500))
LO, HI, COL, MAT = LO[CORE], HI[CORE], COL[CORE], [MAT[i] for i in CORE]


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

K = 0.07
X0, Y0 = -900, -11100
plan = Image.new("RGB", (int(20300 * K) + 20, int(21800 * K) + 20), (18, 18, 20))
d = ImageDraw.Draw(plan)


def pt(x, y):
    return ((y - Y0) * K + 10, (20900 - x) * K + 10)


for n, r in L.ROOMS.items():
    a, b = pt(r["x1"], r["y0"]), pt(r["x0"], r["y1"])
    d.rectangle([a[0], a[1], b[0], b[1]], outline=(200, 60, 60) if r["z"] < 400 else (150, 150, 150))
    d.text((a[0] + 5, a[1] + 4), "" if n[:3] == "Esc" else n, fill=(255, 255, 255))
for doll, nodes in L.DOLLS.items():
    q = [pt(*p[:2]) for _, p, _ in nodes]
    col = tuple(int(v * 255) for v in DC[doll])
    d.line(q, fill=col, width=2)
    for x, y in q:
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col)
d.line([pt(*p[:2]) for p in L.CHASE], fill=(255, 210, 0), width=1)
for n in L.PLAY.WALK:
    pass
d.line([pt(*q) for q in L.PLAY.TOUR[:0]], fill=(0, 0, 0))
for A, B in zip(L.ESCAPE, L.ESCAPE[1:]):
    if A[2] == B[2] and math.dist(A[:2], B[:2]) < 3000:
        d.line([pt(*A[:2]), pt(*B[:2])], fill=(80, 200, 255) if A[3] == "Vent" else (255, 90, 60), width=3)
plan.save(os.path.join(OUT, "map_plan.png"))
print("%d boxes, %d lights, %.0f square metres" % (len(seen), len(L.LIGHTS), L.AREA))
print("ALL PASSED" if not bad else "%d FAILED" % len(bad))
sys.exit(bool(bad))
