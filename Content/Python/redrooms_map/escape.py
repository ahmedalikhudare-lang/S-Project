"""One way through the whole factory: shutters on every spare door, and two escapes of vents and twisting corridors.

Escape 1 leaves the lunch hall through a vent, runs under the factory and comes up in the power plant.
Escape 2 leaves the doll graveyard and ends at the lift.  Same units as layout.py."""
from . import layout as L
from .bigfactory import BIG_TEXTS, deco, giant, words

box, light, room, opening, F, T = L.box, L.light, L.room, L.opening, L.F, L.T
WIDTH = {"Hall": 340, "Vent": 170, "Room": 1000}      # outside width; the walls stand inside it
HEIGHT = {"Hall": 300, "Vent": 125, "Room": 380}
RUNS, DEADENDS = {}, []      # the legs of each run; the last metres of each lying branch
ESCAPE = []      # (x, y, z, kind) in walking order, for a chaser to follow
ROUTE = ["Tunnel", "Service", "ToyStore", "ToyTown", "Avenue", "Lobby", "Offices", "Cafeteria"]   # every place in walking order

# ------------------------------------------------------------------ shutters on the doors that would let you skip ahead
GATED = [("Station", "Lobby"), ("Lobby", "ToyStore"), ("ToyStore", "Avenue"), ("Offices", "Avenue"), ("Cafeteria", "Avenue"), ("Avenue", "Molding"),
         ("Avenue", "Assembly"), ("Avenue", "Warehouse"), ("Assembly", "Lab"), ("Power", "Lab")]


def door(a, b):
    """The hole between two places, as seen from a: (side, at, w, h, sill)."""
    for o, p in zip(L.OPENINGS, L.OPENINGS[1:]):
        for m, n in ((o, p), (p, o)):
            if (m["room"], n["room"]) == (a, b) and m["at"] == n["at"] and m["w"] == n["w"]:
                return m
    raise KeyError((a, b))


def on_wall(rm, side, at, off):
    """A point on a wall, `off` cm into the room, and the yaw that looks into the room."""
    r = L.ROOMS[rm]
    e = r[side[1] + ("1" if side[0] == "+" else "0")] + (-off if side[0] == "+" else off)
    return ((e, at) if side[1] == "x" else (at, e)) + ({"+x": 180, "-x": 0, "+y": -90, "-y": 90}[side],)


for a, b in GATED:
    o = door(a, b)
    x, y, _ = on_wall(a, o["side"], o["at"], T / 2)
    flat = o["side"][1] == "x"
    box(a, "Shut_" + b, x, y, o["sill"], 12 if flat else o["w"], o["w"] if flat else 12, o["h"], "steel")
    for rm, side in ((a, o["side"]), (b, door(b, a)["side"])):
        x, y, _ = on_wall(rm, side, o["at"], 3)
        deco(rm, "GateStripe_%s%s" % (a, b), x, y, o["sill"] + 90, 5 if flat else o["w"], o["w"] if flat else 5, 40, "hazard")
        deco(rm, "GateLamp_%s%s" % (a, b), x, y, o["sill"] + o["h"] + 12, 5 if flat else 60, 60 if flat else 5, 16, "lamp_red")


# ------------------------------------------------------------------ corridors
def run(tag, z, start, legs, first, side, traps=()):
    """Builds a chain of corridors along straight legs. `first` is the place it leaves, through its wall `side`."""
    made, p, back = [], start, 0
    for i, (kind, q) in enumerate(legs):
        dx, dy = (q[0] > p[0]) - (q[0] < p[0]), (q[1] > p[1]) - (q[1] < p[1])
        assert abs(dx) + abs(dy) == 1, (tag, i)
        turn = None
        if i + 1 < len(legs):
            n = legs[i + 1][1]
            tx, ty = (n[0] > q[0]) - (n[0] < q[0]), (n[1] > q[1]) - (n[1] < q[1])
            if (tx, ty) != (dx, dy):
                turn = (tx, ty)
        w, h = WIDTH[kind], HEIGHT[kind]
        ahead = WIDTH[legs[i + 1][0]] / 2 if turn else 0
        a = (p[0] + dx * back, p[1] + dy * back)
        b = (q[0] + dx * ahead, q[1] + dy * ahead)
        name = "%s_%02d_%s" % (tag, i + 1, kind)
        sx, sy = w / 2 * abs(dy), w / 2 * abs(dx)
        wall, floor = {"Hall": ("concrete", "wet"), "Vent": ("steel", "steel"), "Room": ("concrete", "concrete")}[kind]
        room(name, min(a[0], b[0]) - sx, min(a[1], b[1]) - sy, max(a[0], b[0]) + sx, max(a[1], b[1]) + sy, z, h, wall, floor)
        # the way in from the place before
        prev, pk = (made[-1]["name"], made[-1]["kind"]) if made else (first, "Hall")
        where = side if not made else made[-1]["out"]
        ow, oh = min(w, WIDTH[pk]) - 2 * T, min(h, HEIGHT[pk]) - 5
        opening((prev, name), where, p[1] if where[1] == "x" else p[0], ow, oh)
        out = turn or (dx, dy)
        made.append(dict(name=name, kind=kind, a=a, b=b, d=(dx, dy), turn=turn, end=q, w=w, h=h, corner=ahead,
                         out=("+" if sum(out) > 0 else "-") + ("x" if out[0] else "y")))
        ESCAPE.append((p[0], p[1], z, kind))
        p, back = q, (w / 2 if turn else 0)
    ESCAPE.append((p[0], p[1], z, legs[-1][0]))
    RUNS[tag] = made
    for i in traps:
        branch(tag, z, made[i], made[i + 1]["kind"], i)
    for i, m in enumerate(made):
        dress(m, i)
    ROUTE.extend(m["name"] for m in made)
    return made


def branch(tag, z, m, kind, i):
    """A dead end opposite the real turn. The arrow at this corner then points into it."""
    if not m["turn"] or "Room" in (m["kind"], kind):
        return
    (tx, ty), q, w, h, far = m["turn"], m["end"], WIDTH[kind], HEIGHT[kind], 850
    a = (q[0] - tx * m["w"] / 2, q[1] - ty * m["w"] / 2)
    b = (a[0] - tx * far, a[1] - ty * far)
    x0, y0, x1, y1 = min(a[0], b[0]) - w / 2 * abs(ty), min(a[1], b[1]) - w / 2 * abs(tx), max(a[0], b[0]) + w / 2 * abs(ty), max(a[1], b[1]) + w / 2 * abs(tx)
    for r in L.ROOMS.values():
        if min(x1, r["x1"]) > max(x0, r["x0"]) and min(y1, r["y1"]) > max(y0, r["y0"]) and min(z + h, r["z"] + r["h"]) > max(z, r["z"]) - 40:
            return
    name = "%s_%02d_Trap" % (tag, i + 1)
    room(name, x0, y0, x1, y1, z, h, "steel" if kind == "Vent" else "redwall", "steel" if kind == "Vent" else "wet")
    side = ("-" if m["out"][0] == "+" else "+") + m["out"][1]
    opening((m["name"], name), side, q[1] if side[1] == "x" else q[0], min(w, m["w"]) - 2 * T, min(h, m["h"]) - 5)
    m["trap"] = True
    e = (b[0] + tx * 130, b[1] + ty * 130)
    DEADENDS.append(dict(room=name, x0=min(e[0], b[0]) - w / 2 * abs(ty) - 130 * abs(tx), y0=min(e[1], b[1]) - w / 2 * abs(tx) - 130 * abs(ty),
                         x1=max(e[0], b[0]) + w / 2 * abs(ty) + 130 * abs(tx), y1=max(e[1], b[1]) + w / 2 * abs(tx) + 130 * abs(ty), z=z))
    c = (b[0] + tx * 60, b[1] + ty * 60)
    box(name, "Biter", c[0], c[1], 0, 60, 60, min(h - 20, 150), "black", solid=False)
    for k in (-1, 1):
        box(name, "BiterEye_%d" % k, c[0] + tx * 32 + 13 * k * abs(ty), c[1] + ty * 32 + 13 * k * abs(tx), min(h - 55, 110), 10, 10, 12, "lamp_red", "Sphere", solid=False)
    light(name, b[0] + tx * 330, b[1] + ty * 330, h - 25, "red", 150, 520)


def dress(m, i):
    rm, (dx, dy), (ax, ay) = m["name"], m["d"], m["a"]
    long = abs(m["b"][0] - ax) + abs(m["b"][1] - ay)
    free = long - m["corner"] * 2            # the corner itself stays empty
    half = m["w"] / 2 - T

    def put(name, s, c, z, ls, lc, lz, color, shape="Cube", solid=False):
        """s along the way, c to the right of it."""
        box(rm, name, ax + dx * s - dy * c, ay + dy * s + dx * c, z, ls if dx else lc, lc if dx else ls, lz, color, shape, solid=solid)

    def lamp(s, z, color, power, radius):
        light(rm, ax + dx * s, ay + dy * s, z, color, power, radius)

    # an arrow on the wall in front of you: which way the corridor turns
    if m["turn"]:
        right = (dx * m["turn"][1] - dy * m["turn"][0] > 0) != bool(m.get("trap"))      # at a dead end the arrow lies
        s = long - T - 4
        words(rm, "Arrow", ">>>" if right else "<<<", ax + dx * s, ay + dy * s, 62 if m["kind"] == "Vent" else 170,
              {(1, 0): 180, (-1, 0): 0, (0, 1): -90, (0, -1): 90}[(dx, dy)], 34 if m["kind"] == "Vent" else 95, (255, 60, 40))
    if m["kind"] == "Vent":
        n = max(int(long // 220), 1)
        for k in range(n):
            s = (k + .5) * long / n
            if s > free and m["turn"]:
                break
            for c in (-1, 1):
                put("Rib_%02d_%d" % (k, c), s, c * (half - 2), 0, 8, 4, 125, "trim")
            put("RibTop_%02d" % k, s, 0, 121, 8, 2 * half, 4, "trim")
        for k in range(max(int(long // 650), 1)):
            s = min((k + .5) * 650, long / 2 if long < 650 else free)
            put("Slit_%d" % k, s, 0, 122, 70, 34, 2, "lamp_cold" if (i + k) % 2 else "lamp_red")
            lamp(s, 100, "blue_cold" if (i + k) % 2 else "red", 120, 480)
        put("Grille", 70, half - 6, 0, 90, 8, 105, "black")       # the torn-off cover leans on the wall
        if i % 3 == 1 and m["turn"]:       # somebody is looking at you from the corner
            for c in (-1, 1):
                put("Eyes_%d" % c, long - T - 6, 11 * c, 92, 7, 9, 12, "lamp_red", "Sphere")
        return
    for k, (c, z, d, color) in enumerate(((half - 14, 262, 24, "red"), (half - 42, 268, 18, "steel"), (-half + 12, 266, 20, "yellow"))):
        put("Pipe_%d" % k, long / 2, c, z, long - 2 * T - 2, d, d, color)
    if m["kind"] == "Room":
        return
    for k in range(max(int(long // 700), 1)):
        s = min((k + .5) * 700, long - 60)
        put("Bulb_%d" % k, s, 0, 288, 90, 22, 10, "lamp_red" if (i + k) % 2 else "lamp_warm")
        lamp(s, 250, "red" if (i + k) % 2 else "warm", 420, 850)
    # things to dodge: left, right, then a shutter that is only half open
    k, s = 0, 420.0
    while s < free - 330:
        what = (i + k) % 4
        side = 1 if k % 2 else -1
        if what == 3:
            put("Shutter_%d" % k, s, 0, 118, 14, 2 * half, 182, "steel", solid=True)
            put("Shutter_%d_Edge" % k, s, 0, 112, 18, 2 * half, 8, "hazard")
        elif what == 2:
            for j in range(3):
                put("Locker_%d_%d" % (k, j), s + 62 * (j - 1), side * (half - 32), 0, 58, 60, 200, ("blue", "steel", "red")[j], solid=True)
        else:
            put("Crate_%d" % k, s, side * (half - 65), 0, 130, 130, 110, "wood", solid=True)
            put("Crate_%d_Top" % k, s + 10, side * (half - 55), 110, 90, 90, 80, "red" if what else "wood", solid=True)
        s += 480
        k += 1


def stairs(name, x0, x1, y_top, way, side_top):
    """25 steps between the factory floor and z 0, along y. The upper landing is centred on y_top; way is the downhill direction."""
    lip = y_top + 200 * way
    end = lip + 700 * way + 420 * way
    y0, y1 = sorted((y_top - 200 * way, end))
    room(name, x0, y0, x1, y1, 0, 790, "concrete", "concrete")
    x, w = (x0 + x1) / 2, x1 - x0 - 2 * T
    box(name, "Landing", x, y_top + 10 * way, 0, w, 380, F, "concrete")
    for i in range(24):
        top = F - 18 * (i + 1)
        box(name, "Step_%02d" % (i + 1), x, lip + (i * 29 + 14.5) * way, 0, w, 29, top, "concrete")
        deco(name, "StepEdge_%02d" % (i + 1), x, lip + (i * 29 + 27) * way, top - 1.5, w, 3, 2.5, "hazard")
    light(name, x, y_top, F + 260, "warm", 500, 900)
    light(name, x, end - 250 * way, 260, "red", 500, 900)
    return end - 200 * way       # the middle of the free floor at the bottom


# ------------------------------------------------------------------ escape 1: lunch hall -> vent -> under the factory -> power plant
top = run("Esc1Top", F, (2500, -10000), [("Vent", (1400, -10000)), ("Vent", (1400, -8900)), ("Vent", (600, -8900))], "Cafeteria", "-x")
low = stairs("EscapeDown", 200, 600, -8900, -1, "+x")
opening((top[-1]["name"], "EscapeDown"), "-x", -8900, 130, 120)
L.OPENINGS[-1]["sill"] = F
ROUTE.append("EscapeDown")
under = run("Esc1", 0.0, (600, low), [
    ("Hall", (1800, low)), ("Hall", (1800, -7400)), ("Vent", (3400, -7400)), ("Vent", (3400, -9000)), ("Hall", (5200, -9000)),
    ("Room", (6500, -9000)), ("Hall", (8000, -9000)), ("Hall", (8000, -6000)), ("Vent", (9600, -6000)), ("Vent", (9600, -7600)),
    ("Vent", (10900, -7600)), ("Hall", (10900, -4200)), ("Hall", (12500, -4200)), ("Room", (13900, -4200)), ("Vent", (15000, -4200)),
    ("Vent", (15000, -6800)), ("Hall", (16800, -6800)), ("Hall", (16800, -9600)), ("Hall", (18600, -9600)), ("Vent", (18600, -7000)),
    ("Vent", (20500, -7000))], "EscapeDown", "+x", traps=(0, 4, 7, 11, 15, 17, 18))
up_top = -7000 - 200 - 700 - 220
low2 = stairs("EscapeUp", 20500, 20900, up_top, 1, "-x")
assert abs(low2 + 7000) < 1, low2
opening((under[-1]["name"], "EscapeUp"), "+x", -7000, 130, 120)
room("EscapeExit", 20000, up_top - 160, 20500, up_top + 160, F, 300, "concrete", "concrete")
opening(("EscapeExit", "EscapeUp"), "+x", up_top, 200, 240)
L.OPENINGS[-1]["sill"] = F
opening(("Power", "EscapeExit"), "+x", up_top, 200, 240)
light("EscapeExit", 20250, up_top, 250, "sick", 500, 800)
ESCAPE.append((20250, up_top, F, "Hall"))
ROUTE += ["EscapeUp", "EscapeExit", "Power", "Molding", "Assembly", "Warehouse", "Painting", "Lab", "DeepStairs", "Graveyard"]

# the boiler room: the way through is the middle
R = "Esc1_06_Room"
for i in range(3):
    for k in (-1, 1):
        x = 5480 + 380 * i
        box(R, "Boiler_%d%d" % (i, k), x, -9000 + 330 * k, 0, 270, 270, 300, "steel" if i % 2 else "redwall", "Cylinder")
        deco(R, "Boiler_%d%d_Fire" % (i, k), x, -9000 + 192 * k, 60, 80, 10, 50, "lamp_red")
light(R, 5860, -9000, 330, "red", 1500, 1200)
words(R, "Hot", "DO NOT STOP", 5200 + T + 4, -8720, 300, 0, 45, (255, 90, 40))
# the doll store: they stand in two rows and look at the path
R = "Esc1_14_Room"
for i in range(6):
    for k in (-1, 1):
        n = len(L.PIECES)
        giant(R, "Row_%d%d" % (i, k), 12640 + 220 * i, -4200 + 330 * k, 0, 200 + 20 * ((i + k) % 3), ("red", "blue", "pink", "pearl", "yellow", "black")[(i + (k > 0) * 3) % 6], "gold")
        if k < 0:       # this row turns round to face the path
            for q in L.PIECES[n:]:
                q["c"] = (q["c"][0], 2 * (-4200 + 330 * k) - q["c"][1], q["c"][2])
light(R, 13200, -4200, 330, "red", 1300, 1200)
words(R, "Do", "THEY ONLY MOVE WHEN YOU BLINK", 13900 - T - 4, -4200, 300, 180, 38, (255, 235, 200))

# ------------------------------------------------------------------ escape 2: graveyard -> the lift
D = -1400.0
last = run("Esc2", D, (14500, -1900), [
    ("Vent", (13300, -1900)), ("Vent", (13300, -400)), ("Hall", (11600, -400)), ("Hall", (11600, -2600)), ("Vent", (10000, -2600)),
    ("Hall", (10000, 400)), ("Room", (10000, 1700)), ("Hall", (10000, 2900)), ("Hall", (8200, 2900)), ("Vent", (8200, 900)),
    ("Vent", (6800, 900)), ("Hall", (6800, -1500)), ("Hall", (5000, -1500)), ("Room", (3700, -1500))], "Graveyard", "-x", traps=(1, 3, 8, 10, 11))
R = "Esc2_07_Room"      # heads on shelves
for k in (-1, 1):
    for i in range(3):
        box(R, "HeadShelf_%d%d" % (i, k), 10000 + 400 * k, 640 + 400 * i, 0, 90, 340, 250, "wood")
        for s in range(3):
            for j in range(4):
                deco(R, "Head_%d%d%d%d" % (i, k, s, j), 10000 + 340 * k, 520 + 400 * i + 80 * j, 20 + 78 * s, 56, 56, 56, "cream", "Sphere")
                deco(R, "HeadEye_%d%d%d%d" % (i, k, s, j), 10000 + 313 * k, 520 + 400 * i + 80 * j, 46 + 78 * s, 7, 18, 9, "lamp_red" if (i + s + j) % 5 == 0 else "black", "Sphere")
light(R, 10000, 1050, 330, "sick", 1100, 1200)
R = "Esc2_14_Room"      # the lift
box(R, "Lift_Back", 3790, -1500, 0, 20, 420, 330, "steel")
for k in (-1, 1):
    box(R, "Lift_Side_%d" % k, 3960, -1500 + 210 * k, 0, 340, 14, 330, "steel")
    deco(R, "Lift_Frame_%d" % k, 4140, -1500 + 214 * k, 0, 24, 30, 340, "hazard")
    box(R, "Lift_Door_%d" % k, 4138, -1500 + 160 * k, 0, 10, 86, 300, "trim")
deco(R, "Lift_Top", 3960, -1500, 330, 340, 434, 12, "steel")
deco(R, "Lift_Lamp", 3960, -1500, 322, 160, 160, 6, "lamp_warm")
box(R, "Lift_Lever", 4260, -1240, 0, 40, 40, 110, "yellow")
deco(R, "Lift_LeverTop", 4260, -1240, 110, 8, 8, 40, "red")
light(R, 3960, -1500, 290, "warm", 900, 900)
light(R, 4600, -1500, 330, "red", 700, 900)
words(R, "Up", "EXIT", 4153, -1500, 358, 0, 30, (120, 255, 140))

# ------------------------------------------------------------------ a green EXIT over each door that leads on
for a, b in zip(ROUTE, ROUTE[1:]):
    if a[:3] == "Esc" or a == "Tunnel":
        continue
    o = door(a, b)
    x, y, yaw = on_wall(a, o["side"], o["at"], T + 4)
    z = min(o["sill"] + o["h"] + 45, L.ROOMS[a]["h"] - 40)
    size = 40 if o["h"] < 400 else 90
    words(a, "Exit_" + b, "EXIT", x, y, z, yaw, size, (90, 255, 120))
light("Cafeteria", 2640, -10000, 170, "red", 260, 500)
deco("Cafeteria", "VentCover", 2560, -9850, 0, 10, 120, 110, "black")

# the skirting boards were laid before these doors existed: cut them where a door now stands
for rm in ("Cafeteria", "Power", "Graveyard"):
    for o in [o for o in L.OPENINGS if o["room"] == rm and o["side"][1] == "x"]:
        for p in [p for p in L.PIECES if p["room"] == rm and p["name"].startswith("Skirting") and p["s"][0] < 4]:
            edge = L.ROOMS[rm]["x1" if o["side"][0] == "+" else "x0"]
            y0, y1, d0, d1 = p["c"][1] - p["s"][1] / 2, p["c"][1] + p["s"][1] / 2, o["at"] - o["w"] / 2, o["at"] + o["w"] / 2
            if abs(p["c"][0] - edge) > 60 or y1 <= d0 or y0 >= d1:
                continue
            L.PIECES.remove(p)
            for k, (a, b) in enumerate(((y0, d0), (d1, y1))):
                if b - a > 1:
                    L.PIECES.append(dict(p, name=p["name"] + "ab"[k], c=(p["c"][0], (a + b) / 2, p["c"][2]), s=(p["s"][0], b - a, p["s"][2])))
