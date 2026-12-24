"""What makes the map a game: each place gets its own look and its own life, one fenced path runs through every hall,
and on that path stand the challenges (lasers, crushers, parkour, bridges), the missions and their locked doors.

Everything here is data. game.py reads it and judges the player; the Unreal builder and the browser page only draw it."""
import heapq
import math

from . import escape as E
from . import layout as L
from .bigfactory import BIG_TEXTS

box, light, F, T, ROOMS = L.box, L.light, L.F, L.T, L.ROOMS
DYN = {}          # id of a thing that moves in play -> where its pivot starts (x, y, z)
ITEMS, MISSIONS, LOCKS = [], [], {}
ZONES, CRUSH, LASER, JUMPS = [], [], [], []
LIFTS, STOREY = [], 420    # lifts that carry the player between floors; a floor is 4.2 m above the one below
CHECK, WALK, TOUR = {}, {}, []
TOY = ("red", "blue", "yellow", "pink", "green", "pearl")

# ------------------------------------------------------------------ a look of its own for every place
NEW = {
    "f_lobby": ((.72, .20, .18), ("checker", 300, .35, 0, 0)), "w_lobby": ((.70, .58, .38), ("plaster", 400, .8, 0, 0)),
    "f_store": ((.90, .45, .68), ("checker", 200, .3, 0, 0)), "w_store": ((.80, .40, .58), ("plaster", 300, .8, 0, 0)),
    "f_town": ((.16, .44, .20), ("plaster", 260, .95, 0, 0)), "w_town": ((.28, .52, .85), ("plaster", 500, .9, 0, 0)),
    "f_avenue": ((.13, .13, .15), ("concrete", 400, .8, 0, 0)), "w_avenue": ((.46, .19, .13), ("tile", 90, .9, 0, 0)),
    "f_office": ((.08, .30, .33), ("cloth", 120, .98, 0, 0)), "w_office": ((.42, .28, .16), ("wood", 260, .6, 0, 0)),
    "f_cafe": ((.88, .88, .86), ("checker", 120, .25, 0, 0)), "w_cafe": ((.46, .74, .64), ("tile", 60, .3, 0, 0)),
    "f_power": ((.15, .20, .15), ("metal", 200, .4, .8, 0)), "w_power": ((.09, .16, .11), ("concrete", 300, .9, 0, 0)),
    "f_mold": ((.22, .12, .09), ("concrete", 260, .8, 0, 0)), "w_mold": ((.17, .08, .06), ("plaster", 300, .95, 0, 0)),
    "f_assembly": ((.44, .41, .35), ("concrete", 500, .5, 0, 0)), "w_assembly": ((.24, .32, .44), ("metal", 300, .5, .5, 0)),
    "f_ware": ((.30, .30, .33), ("concrete", 300, .9, 0, 0)), "w_ware": ((.15, .24, .40), ("metal", 110, .5, .7, 0)),
    "f_paint": ((.56, .28, .64), ("plaster", 220, .3, 0, 0)), "w_paint": ((.82, .82, .84), ("tile", 80, .3, 0, 0)),
    "f_lab": ((.80, .88, .90), ("tile", 100, .2, 0, 0)), "w_lab": ((.16, .46, .50), ("tile", 60, .3, 0, 0)),
    "f_grave": ((.06, .06, .08), ("concrete", 260, .12, 0, 0)), "w_grave": ((.15, .05, .06), ("plaster", 300, .9, 0, 0)),
    "path_red": ((.55, .04, .05), ("cloth", 160, .95, 0, 0)), "path_yellow": ((.85, .65, .08), ("plain", 200, .6, 0, 0)),
    "path_blue": ((.10, .25, .60), ("cloth", 160, .95, 0, 0)), "path_white": ((.85, .85, .85), ("tile", 100, .3, 0, 0)),
    "toxic": ((.25, 1, .15), ("plain", 200, .3, 0, 5)), "lava": ((1, .30, .04), ("plain", 200, .3, 0, 7)), "volt": ((.3, .7, 1), ("plain", 200, .3, 0, 6)),
    "laser": ((1, .03, .03), ("plain", 200, .3, 0, 25)), "lockred": ((.5, .05, .05), ("hazard", 80, .6, 0, .25)),
    "neon_pink": ((1, .25, .6), ("plain", 200, .3, 0, 9)), "neon_blue": ((.2, .6, 1), ("plain", 200, .3, 0, 9)), "neon_green": ((.3, 1, .4), ("plain", 200, .3, 0, 9)),
    "lamp_pink": ((1, .45, .7), ("plain", 200, .5, 0, 12)), "lamp_green": ((.4, 1, .5), ("plain", 200, .5, 0, 12)), "lamp_purple": ((.7, .4, 1), ("plain", 200, .5, 0, 12)),
    "lamp_white": ((1, 1, 1), ("plain", 200, .5, 0, 12)), "lamp_orange": ((1, .55, .15), ("plain", 200, .5, 0, 12)), "lamp_teal": ((.3, 1, .9), ("plain", 200, .5, 0, 12)),
    "brown": ((.35, .18, .08), ("plain", 200, .7, 0, 0)),
}
for _n, (_c, _s) in NEW.items():
    L.COLORS[_n], L.SURFACE[_n] = _c, _s
LIGHT_COLORS = {"pink": (255, 110, 180), "green": (110, 255, 130), "purple": (180, 110, 255), "white": (255, 250, 240), "orange": (255, 140, 40), "teal": (80, 255, 230)}
LOOK = {   # place: floor, wall, light, carpet of the path, rail
    "Lobby": ("f_lobby", "w_lobby", "warm", "path_red", "gold"), "ToyStore": ("f_store", "w_store", "pink", "path_blue", "pearl"),
    "ToyTown": ("f_town", "w_town", "blue_cold", "path_yellow", "pearl"), "Avenue": ("f_avenue", "w_avenue", "orange", "path_yellow", "yellow"),
    "Offices": ("f_office", "w_office", "sick", "path_red", "gold"), "Cafeteria": ("f_cafe", "w_cafe", "white", "path_red", "red"),
    "Power": ("f_power", "w_power", "green", "path_yellow", "yellow"), "Molding": ("f_mold", "w_mold", "orange", "path_yellow", "yellow"),
    "Assembly": ("f_assembly", "w_assembly", "white", "path_blue", "yellow"), "Warehouse": ("f_ware", "w_ware", "blue_cold", "path_yellow", "yellow"),
    "Painting": ("f_paint", "w_paint", "purple", "path_white", "pink"), "Lab": ("f_lab", "w_lab", "teal", "path_blue", "pearl"),
    "Graveyard": ("f_grave", "w_grave", "red", "path_red", "black"),
}
_GLOW = {"warm": "lamp_warm", "sick": "lamp_sick", "blue_cold": "lamp_cold"}
for _rm, (_f, _w, _l, _, _) in LOOK.items():
    ROOMS[_rm]["floor"], ROOMS[_rm]["wall"] = _f, _w
    for _d in L.LIGHTS:
        if _d["room"] == _rm and _d["color"] != "red":
            _d["color"] = _l
    for _p in L.PIECES:
        if _p["room"] == _rm and _p["name"].startswith("Lamp_") and _p["name"].endswith("_Glow") and _p["color"] != "lamp_red":
            _p["color"] = _GLOW.get(_l, "lamp_" + _l)


def piece(rm, name, x, y, z, sx, sy, sz, color, shape="Cube", solid=False, dyn=None, hidden=False):
    box(rm, name, x, y, z, sx, sy, sz, color, shape, solid=solid)
    p = L.PIECES[-1]
    if dyn:
        p["dyn"] = dyn
        DYN.setdefault(dyn, (x, y, ROOMS[rm]["z"] + z))
    if hidden:
        p["hidden"] = True


def figure(rm, tag, x, y, z, h, body, trim, yaw=0, dyn=None, eyes="black"):
    """A doll of ten simple shapes. yaw 0 looks along +X; only quarter turns."""
    u = h / 100.0
    f = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[yaw % 360]
    if dyn:
        DYN[dyn] = (x, y, ROOMS[rm]["z"] + z)

    def part(name, a, b, zz, la, lb, lz, color, shape="Cube"):
        piece(rm, tag + "_" + name, x + (a * f[0] - b * f[1]) * u, y + (a * f[1] + b * f[0]) * u, z + zz * u,
              (la if f[0] else lb) * u, (lb if f[0] else la) * u, lz * u, color, shape, False, dyn)

    part("Legs", 0, 0, 0, 16, 24, 32, "black")
    part("Body", 0, 0, 30, 22, 32, 38, body, "Cylinder")
    part("Head", 0, 0, 66, 26, 27, 27, "cream", "Sphere")
    part("Hat", 0, 0, 90, 17, 17, 10, trim, "Cylinder")
    part("Smile", 12, 0, 71, 2.6, 13, 1.6, "red")
    for k in (-1, 1):
        part("Arm%d" % k, 0, 21 * k, 34, 8, 8, 30, body, "Cylinder")
        part("Eye%d" % k, 11.5, 5.5 * k, 78, 4, 6, 8, eyes, "Sphere")


def sign(rm, name, text, x, y, z, yaw, size, color):
    BIG_TEXTS.append(dict(room=rm, name=name, text=text, p=(x, y, ROOMS[rm]["z"] + z), yaw=yaw, size=size, color=color))


# ------------------------------------------------------------------ life: the diner, the shop till, the ticket booth
R = "Cafeteria"
piece(R, "Till_Counter", 6250, -9500, 0, 110, 420, 105, "red", solid=True)
piece(R, "Till_Top", 6250, -9500, 105, 124, 434, 6, "pearl")
piece(R, "Till_Register", 6250, -9420, 111, 44, 54, 34, "black")
piece(R, "Till_Screen", 6226, -9420, 150, 4, 40, 26, "neon_green")
piece(R, "Till_Tray", 6240, -9600, 111, 50, 70, 4, "brown")
figure(R, "Cashier", 6390, -9500, 0, 185, "pink", "pearl", 180, eyes="lamp_red")
piece(R, "Menu_Board", 6466, -9500, 230, 8, 520, 150, "black")
sign(R, "Menu1", "BURGER 2   FRIES 1", 6458, -9500, 335, 180, 34, (255, 230, 120))
sign(R, "Menu2", "A SMILE IS FREE", 6458, -9500, 280, 180, 34, (255, 110, 180))
sign(R, "Menu3", "ORDER HERE", 6458, -9500, 405, 180, 46, (120, 255, 140))
piece(R, "Neon_Diner", 4500, -10972, 470, 900, 8, 16, "neon_pink")
for _i in range(4):
    piece(R, "Drinks_%d" % _i, 5200 + 170 * _i, -10920, 0, 130, 90, 210, ("red", "blue", "green", "yellow")[_i], solid=True)
    piece(R, "Drinks_%d_Front" % _i, 5200 + 170 * _i, -10872, 90, 100, 6, 100, ("neon_pink", "neon_blue", "neon_green", "lamp_warm")[_i])
piece(R, "Fridge", 5950, -8080, 0, 200, 110, 220, "steel", solid=True)
piece(R, "Stove", 6250, -8080, 0, 260, 110, 95, "black", solid=True)
piece(R, "Stove_Fire", 6250, -8080, 95, 180, 60, 4, "lava")
piece(R, "Hood", 6250, -8080, 250, 300, 130, 60, "steel")
for _a in range(5):
    for _b in range(4):
        _x, _y = 3000 + 700 * _a, -10500 + 640 * _b
        for _i in range(3):
            piece(R, "Cup_%d%d%d" % (_a, _b, _i), _x - 100 + 100 * _i, _y + 26, 76, 9, 9, 14, ("red", "blue", "yellow")[(_a + _i) % 3], "Cylinder")
            if (_a + _b + _i) % 2:
                piece(R, "Burger_%d%d%d" % (_a, _b, _i), _x - 100 + 100 * _i, _y, 79, 17, 17, 11, "brown", "Sphere")
        if (_a * 3 + _b) % 4 == 0:
            figure(R, "Guest_%d%d" % (_a, _b), _x - 80, _y + 150, 0, 135, TOY[(_a + _b) % 6], "black", 270)
            figure(R, "Guest_%d%db" % (_a, _b), _x + 80, _y - 150, 0, 135, TOY[(_a + _b + 3) % 6], "gold", 90)
light(R, 6150, -9500, 260, "pink", 700, 900)
R = "ToyStore"
piece(R, "Till_Counter", 2750, 700, 0, 120, 360, 100, "blue", solid=True)
piece(R, "Till_Register", 2750, 760, 100, 44, 54, 34, "black")
piece(R, "Till_Screen", 2776, 760, 138, 4, 40, 26, "neon_pink")
figure(R, "Cashier", 2620, 700, 0, 180, "yellow", "red", 0, eyes="lamp_red")
sign(R, "Pay", "PAY HERE", 2526, 700, 300, 0, 40, (255, 110, 180))
for _i in range(5):
    piece(R, "Neon_%d" % _i, 2900 + 800 * _i, -1172, 640, 500, 8, 14, ("neon_pink", "neon_blue", "neon_green")[_i % 3])
R = "Lobby"
L.PIECES[:] = [p for p in L.PIECES if not (p["room"] == "Lobby" and p["name"] == "Bench_1_0")]      # it stood in the office door
piece(R, "Booth", 2800, -2500, 0, 260, 320, 260, "redcloth", solid=True)
piece(R, "Booth_Window", 2932, -2500, 110, 6, 200, 90, "glow_window")
piece(R, "Booth_Roof", 2800, -2500, 260, 320, 380, 30, "gold")
sign(R, "Tickets", "TICKETS", 2940, -2500, 232, 0, 30, (255, 230, 120))
for _i in range(5):
    figure(R, "Queue_%d" % _i, 3120 + 150 * _i, -2500, 0, 150 + 12 * (_i % 3), TOY[_i], "black", 180)


# ------------------------------------------------------------------ the fenced path
def cells(rm):
    """Which 1 m cells of a hall are free of furniture."""
    r = ROOMS[rm]
    nx, ny = int((r["x1"] - r["x0"]) // 100), int((r["y1"] - r["y0"]) // 100)
    free = [[True] * ny for _ in range(nx)]
    for p in L.PIECES:
        if p["room"] != rm or not p["solid"] or p.get("dyn"):
            continue
        z0 = p["c"][2] - p["s"][2] / 2 - r["z"]
        if z0 + p["s"][2] <= 3 or z0 >= 170:
            continue
        i0, i1 = int((p["c"][0] - p["s"][0] / 2 - 35 - r["x0"]) // 100), int((p["c"][0] + p["s"][0] / 2 + 35 - r["x0"]) // 100)
        j0, j1 = int((p["c"][1] - p["s"][1] / 2 - 35 - r["y0"]) // 100), int((p["c"][1] + p["s"][1] / 2 + 35 - r["y0"]) // 100)
        for i in range(max(i0, 0), min(i1, nx - 1) + 1):
            for j in range(max(j0, 0), min(j1, ny - 1) + 1):
                free[i][j] = False
    return free, nx, ny


def trail(free, wide, nx, ny, a, b):
    """The way from cell a to cell b with few turns, keeping to cells with room on both sides."""
    start = (a, (0, 0))
    dist, par, heap, n, goal = {start: 0}, {}, [(0, 0, a, (0, 0))], 0, None
    while heap:
        d, _, c, dr = heapq.heappop(heap)
        if c == b:
            goal = (c, dr)
            break
        if d > dist[(c, dr)]:
            continue
        for e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (c[0] + e[0], c[1] + e[1])
            if not (0 <= q[0] < nx and 0 <= q[1] < ny) or not free[q[0]][q[1]]:
                continue
            nd = d + 1 + (0 if wide[q[0]][q[1]] else 8) + (5 if dr != (0, 0) and e != dr else 0)
            if nd < dist.get((q, e), 1e18):
                dist[(q, e)], par[(q, e)] = nd, (c, dr)
                n += 1
                heapq.heappush(heap, (nd, n, q, e))
    if goal is None:
        raise RuntimeError("no way from %s to %s" % (a, b))
    out = [goal[0]]
    while goal in par:
        goal = par[goal]
        out.append(goal[0])
    return out[::-1]


def frame(rm, tag, c0, d):
    """Local measures for a challenge: s along the path from the edge of cell c0, c to its right."""
    r = ROOMS[rm]
    ox, oy = r["x0"] + c0[0] * 100 + 50 - d[0] * 50, r["y0"] + c0[1] * 100 + 50 - d[1] * 50

    def at(s, c=0):
        return ox + d[0] * s - d[1] * c, oy + d[1] * s + d[0] * c

    def put(name, s, c, z, ls, lc, lz, color, shape="Cube", solid=False, dyn=None, hidden=False):
        x, y = at(s, c)
        piece(rm, tag + "_" + name, x, y, z, ls if d[0] else lc, lc if d[0] else ls, lz, color, shape, solid, dyn, hidden)

    def rect(s0, s1, half=150):
        (ax, ay), (bx, by) = at(s0, -half), at(s1, half)
        return dict(x0=min(ax, bx), y0=min(ay, by), x1=max(ax, bx), y1=max(ay, by), z=r["z"])
    return at, put, rect


def lasers(rm, tag, c0, d, sweep=False):
    """Jump the low beam, duck the high one, jump again. With sweep the last beam slides to and fro."""
    at, put, rect = frame(rm, tag, c0, d)
    for i, (s, z) in enumerate(((250, 25), (640, 100), (1030, 25))):
        move = sweep and i == 2
        ident = tag + "_B%d" % i if move else None
        for k in (-1, 1):
            put("Post%d%d" % (i, k), s, 146 * k, 0, 12, 8, 150, "black")
        for j, zz in enumerate((z,) if z < 60 else (z, z + 22, z + 44)):
            put("Beam%d%d" % (i, j), s, 0, zz, 5, 290, 5, "laser", dyn=ident)
        x, y = at(s)
        LASER.append(dict(dyn=ident, x=x, y=y, d=d, z=ROOMS[rm]["z"] + z + 2, amp=110 if move else 0, period=2.2))
    return 13


def crushers(rm, tag, c0, d):
    """Three presses come down one after the other. Run through while they are up."""
    at, put, rect = frame(rm, tag, c0, d)
    for i, s in enumerate((250, 640, 1030)):
        for k in (-1, 1):
            put("Post%d%d" % (i, k), s, 160 * k, 0, 30, 14, 330, "yellow")
        put("Top%d" % i, s, 0, 330, 200, 334, 40, "trim")
        put("Mark%d" % i, s, 0, 2.6, 180, 290, 1, "hazard")
        ident = tag + "_H%d" % i
        put("Head%d" % i, s, 0, 254, 180, 290, 76, "steel", dyn=ident)
        put("Head%d_Teeth" % i, s, 0, 246, 170, 280, 8, "lockred", dyn=ident)
        put("Head%d_Rod" % i, s, 0, 330, 30, 30, 300, "trim", "Cylinder", dyn=ident)
        DYN[ident] = at(s) + (ROOMS[rm]["z"] + 250,)
        CRUSH.append(dict(dyn=ident, phase=i * .87, **rect(s - 90, s + 90)))
    return 13


def parkour(rm, tag, c0, d, pool="toxic", why="fell"):
    """Ten metres of floor you may not touch, and five boxes to cross it."""
    at, put, rect = frame(rm, tag, c0, d)
    put("Pool", 600, 0, 2.6, 1000, 300, 3, pool)
    for i, (s, c) in enumerate(((160, 0), (400, 60), (660, -60), (900, 30), (1040, 0))):
        put("Step%d" % i, s, c, 0, 120, 120, 40, "wood" if i % 2 else "steel", solid=True)
        put("Step%d_Edge" % i, s, c, 40, 124, 124, 3, "hazard")
    for k in (-1, 1):
        put("Lamp%d" % k, 600, 146 * k, 0, 1000, 6, 8, "lamp_" + {"toxic": "green", "lava": "orange", "volt": "cold"}[pool])
    ZONES.append(dict(top=20, why=why, **rect(100, 1100)))
    return 12


def bridge(rm, tag, c0, d):
    """Up the steps, over the gap, down the steps. The pit under the gap is not empty."""
    at, put, rect = frame(rm, tag, c0, d)
    for i in range(10):
        put("Up%02d" % i, 30 + 29 * i + 14.5, 0, 0, 29, 300, 18 * (i + 1), "wood", solid=True)
        put("Down%02d" % i, 1170 - 29 * i - 14.5, 0, 0, 29, 300, 18 * (i + 1), "wood", solid=True)
    for n, s in (("A", 420), ("B", 780)):
        put("Deck" + n, s, 0, 0, 200, 300, 180, "wood", solid=True)
        put("Deck%s_Edge" % n, s + (96 if n == "A" else -96), 0, 180, 8, 300, 3, "hazard")
    put("Pit", 600, 0, 2.6, 160, 300, 3, "lava")
    for k in (-1, 1):
        put("Side%d" % k, 600, 146 * k, 0, 1200, 6, 330, "trim", solid=True, hidden=True)
        put("Rail%d" % k, 600, 147 * k, 280, 560, 6, 8, "yellow")
        for s in (330, 510, 690, 870):
            put("RailPost%d_%d" % (k, s), s, 147 * k, 180, 8, 6, 100, "yellow")
    ZONES.append(dict(top=120, why="fell", **rect(522, 678)))
    for s in (498, 702):        # where to take off, coming from either side
        JUMPS.append(at(s) + (ROOMS[rm]["z"] + 180, d))
    return 12


def floors(rm, tag, c0, d, top=3):
    """A building inside the hall: a lift up to floor 2 (and another to floor 3), a walk along each floor
    with the factory below, and a lift back down. The lifts are called by the game to the floor you are on."""
    at, put, rect = frame(rm, tag, c0, d)
    z0, yaw = ROOMS[rm]["z"], {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}[d]
    deck = 700 if top == 2 else 600
    end = 300 + (top - 1) * (deck + 300)
    look = (("w_office", "wood", "lamp_warm"), ("w_lab", "steel", "lamp_green"))

    def lift(n, s, lo, hi):
        ident = "%s_%s_L%d" % (rm, tag, n)
        x, y = at(s + 150)
        put("Lift%d_Pad" % n, s + 150, 0, lo, 284, 284, 12, "hazard", solid=True, dyn=ident)
        put("Lift%d_Rim" % n, s + 150, 0, lo + 12, 240, 240, 2, "yellow", dyn=ident)
        for k in (-1, 1):
            put("Lift%d_Rail%d" % (n, k), s + 150, 138 * k, lo + 12, 284, 6, 96, "yellow", dyn=ident)
            for e in (-1, 1):
                put("Lift%d_Post%d%d" % (n, k, e), s + 150 + 146 * e, 146 * k, 0, 10, 10, max(lo, hi) + 300, "black")
        put("Lift%d_Lamp" % n, s + 150, 0, max(lo, hi) + 296, 60, 60, 8, "lamp_warm")
        light(rm, x, y, max(lo, hi) + 250, "warm", 380, 900)
        r = rect(s + 8, s + 292, 142)
        LIFTS.append(dict(id=ident, p=DYN[ident], x0=r["x0"], y0=r["y0"], x1=r["x1"], y1=r["y1"], lo=z0 + lo + 12, hi=z0 + hi + 12))

    s = 0
    for f in range(2, top + 1):
        base, h = (f - 2) * STOREY, (f - 1) * STOREY
        lift(f - 1, s, base, h)
        wall, floor, lamp = look[(f - 2) % 2]
        # the storey below this floor is a closed block: you cannot walk under it
        put("Storey%d" % f, s + 300 + (deck + (300 if f < top else 0)) / 2, 0, 0, deck + (300 if f < top else 0), 300, h, wall, solid=True)
        put("Floor%d" % f, s + 300 + deck / 2, 0, h, deck, 300, 2, floor)
        put("Roof%d" % f, s + 300 + deck / 2, 0, h + 300, deck + 40, 340, 10, "black")
        put("Back%d" % f, s + 300 + deck / 2, -147, h, deck, 6, 300, wall)
        for a in range(3):      # lit windows in the wall, and the open side looks down on the hall
            put("Window%d_%d" % (f, a), s + 300 + deck * (a + .5) / 3, -143, h + 130, 90, 3, 90, lamp)
        put("Rail%d" % f, s + 300 + deck / 2, 147, h + 100, deck, 6, 8, "yellow")
        put("RailMid%d" % f, s + 300 + deck / 2, 147, h + 52, deck, 4, 5, "yellow")
        for a in range(0, deck + 1, 150):
            put("RailPost%d_%d" % (f, a), s + 300 + a, 147, h, 8, 6, 104, "yellow")
        for a in range(2):      # somebody lives up here
            x, y = at(s + 300 + deck * (a + .5) / 2, -95)
            put("Desk%d_%d" % (f, a), s + 300 + deck * (a + .5) / 2 - 110, -105, h, 120, 60, 72, "brown")
            figure(rm, "%s_Tenant%d_%d" % (tag, f, a), x, y, h, 150 + 12 * a, TOY[(f + a) % 6], "gold", (yaw + 90) % 360, eyes="lamp_red" if a else "black")
        mx, my = at(s + 300 + deck / 2)
        light(rm, mx, my, h + 250, "warm" if f == 2 else "green", 420, 900)
        nx, ny = at(s + 302)
        sign(rm, "%s_No%d" % (tag, f), "FLOOR %d" % f, at(s + 300 + deck / 2, -140)[0], at(s + 300 + deck / 2, -140)[1], h + 250, yaw + 90, 44, (255, 205, 80))
        s += 300 + deck
    lift(top, s, 0, (top - 1) * STOREY)
    high = (top - 1) * STOREY
    for k in (-1, 1):       # unseen walls keep you on the building
        put("Side%d" % k, end / 2, 149 * k, 0, end, 4, high + 150, "trim", solid=True, hidden=True)
    put("Stop", end - 2, 0, 200, 4, 300, high - 60, "trim", solid=True, hidden=True)      # out only at the bottom
    put("Stop_Bar", end - 2, 0, 200, 6, 300, 12, "hazard")
    x, y = at(-40)
    sign(rm, tag + "_Up", "LIFT", at(8)[0], at(8)[1], 330, yaw + 180, 50, (120, 255, 140))
    return end // 100


def hall(rm, prev, nxt, vias=(), want=()):
    """Lays the fenced path through a hall, from the door it is entered by to the door that leads on."""
    r, z = ROOMS[rm], ROOMS[rm]["z"]
    carpet, rail = LOOK[rm][3], LOOK[rm][4]
    free, nx, ny = cells(rm)
    wide = [[0 < i < nx - 1 and 0 < j < ny - 1 and all(free[i + a][j + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) for j in range(ny)] for i in range(nx)]

    def mid(c):
        return r["x0"] + c[0] * 100 + 50, r["y0"] + c[1] * 100 + 50

    def cell(x, y):
        return min(max(int((x - r["x0"]) // 100), 0), nx - 1), min(max(int((y - r["y0"]) // 100), 0), ny - 1)

    def snap(c):
        for n in range(14):
            for i in range(c[0] - n, c[0] + n + 1):
                for j in range(c[1] - n, c[1] + n + 1):
                    if max(abs(i - c[0]), abs(j - c[1])) == n and 0 <= i < nx and 0 <= j < ny and wide[i][j]:
                        return i, j
        raise RuntimeError("no room near %s in %s" % (c, rm))

    def gate(other):
        o = E.door(rm, other)
        x, y, yaw = E.on_wall(rm, o["side"], o["at"] + 1, 150)
        flat, c, apron = o["side"][1] == "x", cell(x, y), set()
        for depth in range(3):
            for k in range(ny if flat else nx):
                q = ((nx - 1 - depth if o["side"][0] == "+" else depth), k) if flat else (k, (ny - 1 - depth if o["side"][0] == "+" else depth))
                if abs(mid(q)[1 if flat else 0] - o["at"]) <= o["w"] / 2 and free[q[0]][q[1]]:
                    apron.add(q)
        return c, (x, y, z, yaw), apron

    c_in, start, apron_in = gate(prev)
    c_out, _, apron_out = gate(nxt)
    stops = [c_in] + [snap(cell(*v)) for v in vias] + [c_out]
    path = [c_in]
    for a, b in zip(stops, stops[1:]):
        path += trail(free, wide, nx, ny, a, b)[1:]
    walk = set(apron_in) | set(apron_out)
    for c in path:
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                q = (c[0] + a, c[1] + b)
                if 0 <= q[0] < nx and 0 <= q[1] < ny and free[q[0]][q[1]]:
                    walk.add(q)
    CHECK[rm] = start

    # straight stretches, each once
    runs, i, seen = [], 0, set()
    while i < len(path) - 1:
        d = (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])
        j = i + 1
        while j < len(path) - 1 and (path[j + 1][0] - path[j][0], path[j + 1][1] - path[j][1]) == d:
            j += 1
        if frozenset(path[i:j + 1]) not in seen:
            seen.add(frozenset(path[i:j + 1]))
            runs.append((path[i:j + 1], d))
        i = j
    used, todo, n_ch, placed = set(snap(cell(*v)) for v in vias), list(want), 0, []
    for k, (cs, d) in enumerate(runs):
        (ax, ay), (bx, by) = mid(cs[0]), mid(cs[-1])
        piece(rm, "Path_%02d" % k, (ax + bx) / 2, (ay + by) / 2, 0, abs(bx - ax) + 300, abs(by - ay) + 300, 2.4, carpet)
        streak = 0
        for m in range(2, len(cs) - 2):
            c = cs[m]
            side = [(c[0] - d[1] * e, c[1] + d[0] * e) for e in (-2, 2)]
            good = wide[c[0]][c[1]] and c not in used and not any(q in walk for q in side) and not any((c[0] + a, c[1] + b) in used for a in (-1, 0, 1) for b in (-1, 0, 1))
            streak = streak + 1 if good else 0
            need = lambda t: {"bridge": 12, "parkour": 12, "floors": 15 if t[1:] == (2,) else 22}.get(t[0], 13)      # noqa: E731
            if todo and streak >= need(todo[0]):
                size = need(todo[0])
                kind, *arg = todo.pop(0)
                first = cs[m - size + 1]
                n_ch += 1
                {"lasers": lasers, "crushers": crushers, "parkour": parkour, "bridge": bridge, "floors": floors}[kind](rm, "%s%d" % (kind.title(), n_ch), first, d, *arg)
                used.update(cs[m - size + 1:m + 1])
                placed.append(kind)
                streak = -3
    # the fence: wherever the path's floor meets floor that is not the path
    edges = {}
    for (i, j) in walk:
        for e, key, pos in (((1, 0), ("v", i + 1), j), ((-1, 0), ("v", i), j), ((0, 1), ("h", j + 1), i), ((0, -1), ("h", j), i)):
            q = (i + e[0], j + e[1])
            if 0 <= q[0] < nx and 0 <= q[1] < ny and q not in walk:
                edges.setdefault(key, set()).add(pos)
    n = 0
    for (way, line), spots in sorted(edges.items()):
        spots = sorted(spots)
        a = 0
        while a < len(spots):
            b = a
            while b + 1 < len(spots) and spots[b + 1] == spots[b] + 1:
                b += 1
            lo, hi = spots[a] * 100, spots[b] * 100 + 100
            fx, fy = (r["x0"] + line * 100, r["y0"] + (lo + hi) / 2) if way == "v" else (r["x0"] + (lo + hi) / 2, r["y0"] + line * 100)
            sx, sy = (1, hi - lo) if way == "v" else (hi - lo, 1)
            n += 1
            piece(rm, "Fence_%03d" % n, fx, fy, 0, max(sx, 10), max(sy, 10), 130, "trim", solid=True, hidden=True)
            piece(rm, "Fence_%03d_Top" % n, fx, fy, 98, max(sx, 7), max(sy, 7), 7, rail)
            piece(rm, "Fence_%03d_Mid" % n, fx, fy, 50, max(sx, 4), max(sy, 4), 5, rail)
            for t in range(lo, hi + 1, 200):
                if t < 10 or t > (ny if way == "v" else nx) * 100 - 10:
                    continue        # the wall is already there
                px, py = (fx, r["y0"] + t) if way == "v" else (r["x0"] + t, fy)
                piece(rm, "Fence_%03d_Post%d" % (n, t), px, py, 0, 8, 8, 105, rail)
            a = b + 1
    # somebody to watch you go by
    crowd = 0
    for k, (cs, d) in enumerate(runs):
        for m in range(2, len(cs) - 1, 5):
            e = 2 if (m // 5 + k) % 2 else -2
            q = (cs[m][0] - d[1] * e, cs[m][1] + d[0] * e)
            if crowd < 16 and cs[m] not in used and 0 < q[0] < nx - 1 and 0 < q[1] < ny - 1 and wide[q[0]][q[1]] and q not in walk:
                look = (cs[m][0] - q[0], cs[m][1] - q[1])
                yaw = {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}[(look[0] // 2, look[1] // 2)]
                figure(rm, "Watcher_%02d" % crowd, mid(q)[0], mid(q)[1], 0, 150 + 14 * ((m + k) % 4), TOY[(m + k) % 6], ("black", "gold", "red")[(m + k) % 3], yaw,
                       eyes="lamp_red" if (m + k) % 5 == 0 else "black")
                crowd += 1
    WALK[rm] = dict(cells=len(walk), metres=len(path), want=[w[0] for w in want], placed=placed, left=[t[0] for t in todo])
    return [mid(c) for c in path], [mid(snap(cell(*v))) for v in vias]


# ------------------------------------------------------------------ missions: things to find, and the door each one opens
def lock(a, b, mission):
    o = E.door(a, b)
    x, y, _ = E.on_wall(a, o["side"], o["at"], T / 2)
    flat = o["side"][1] == "x"
    ident = "K_" + mission
    piece(a, "Lock_" + b, x, y, o["sill"], 14 if flat else o["w"], o["w"] if flat else 14, o["h"], "lockred", solid=True, dyn=ident)
    LOCKS[mission] = dict(id=ident, p=DYN[ident], h=o["h"] + 6)


def item(rm, mission, kind, x, y, keep=False):
    ident = "I%02d" % len(ITEMS)
    z0 = ROOMS[rm]["z"]
    DYN[ident] = (x, y, z0 + (0 if keep else 95))
    n = "Item%s_" % ident
    piece(rm, n + "Stand", x, y, 0, 46, 46, 62 if not keep else 4, "black", "Cylinder")
    if kind == "key":
        piece(rm, n + "Stem", x, y, 95, 6, 6, 34, "gold", "Cylinder", dyn=ident)
        piece(rm, n + "Wing", x, y, 126, 8, 30, 24, "gold", "Sphere", dyn=ident)
    elif kind == "ticket":
        piece(rm, n + "Card", x, y, 100, 4, 34, 22, "lamp_warm", dyn=ident)
    elif kind == "tool":
        piece(rm, n + "Grip", x, y, 95, 9, 9, 18, "yellow", "Cylinder", dyn=ident)
        piece(rm, n + "Blade", x, y, 113, 4, 4, 30, "steel", "Cylinder", dyn=ident)
    elif kind == "card":
        piece(rm, n + "Card", x, y, 100, 4, 30, 20, "neon_blue", dyn=ident)
    elif kind == "heart":
        piece(rm, n + "Heart", x, y, 95, 30, 30, 34, "lamp_red", "Sphere", dyn=ident)
        piece(rm, n + "Ring", x, y, 108, 40, 40, 5, "gold", "Cylinder", dyn=ident)
    else:    # a lever on a box: it stays where it is and goes down when pulled
        piece(rm, n + "Box", x, y, 0, 46, 46, 105, "yellow", solid=False)
        piece(rm, n + "Arm", x, y, 105, 8, 8, 46, "black", "Cylinder", dyn=ident)
        piece(rm, n + "Knob", x, y, 148, 20, 20, 20, "lamp_red", "Sphere", dyn=ident)
    light(rm, x, y, 170, "warm", 160, 420)
    ITEMS.append(dict(id=ident, m=mission, p=(x, y, z0), keep=keep))


def mission(ident, rm, en, ar, kind, spots, door=None, keep=False):
    for x, y in spots:
        item(rm, ident, kind, x, y, keep)
    if door:
        lock(door[0], door[1], ident)
    MISSIONS.append(dict(id=ident, room=rm, en=en, ar=ar, n=len(spots)))


def run_tour(tag):
    return [E.RUNS[tag][0]["a"]] + [m["end"] for m in E.RUNS[tag]]


_p, _v = hall("ToyStore", "Service", "ToyTown", vias=((3400, 850), (6150, 300), (3250, 2650)))
TOUR += _p
mission("keys", "ToyStore", "FIND 3 WIND-UP KEYS", "دوّر على 3 مفاتيح تدوير", "key", _v, ("ToyStore", "ToyTown"))
_p, _v = hall("ToyTown", "ToyStore", "Avenue", vias=((4500, 8450),), want=(("lasers",),))
TOUR += _p
mission("wheel", "ToyTown", "PULL THE LEVER OF THE BIG WHEEL", "اسحب ذراع العجلة الكبيرة", "lever", _v, ("ToyTown", "Avenue"), keep=True)
_p, _v = hall("Avenue", "ToyTown", "Lobby", want=(("bridge",), ("lasers", True), ("parkour", "volt", "shocked")))
TOUR += _p
_p, _v = hall("Lobby", "Avenue", "Offices", vias=((4500, -2950), (3000, -4850)), want=(("floors", 2),))
TOUR += _p
mission("tickets", "Lobby", "FIND 2 TICKETS", "دوّر على تذكرتين", "ticket", _v, ("Lobby", "Offices"))
_p, _v = hall("Offices", "Lobby", "Cafeteria")
TOUR += _p
_p, _v = hall("Cafeteria", "Offices", "Esc1Top_01_Vent", vias=((6080, -9500),))
TOUR += _p
mission("tool", "Cafeteria", "TAKE THE SCREWDRIVER FROM THE CASHIER", "خذ المفك من عند الكاشير", "tool", _v, ("Cafeteria", "Esc1Top_01_Vent"))
TOUR += run_tour("Esc1Top") + [(400, -8900), (400, E.low), (600, E.low)] + run_tour("Esc1") + [(20700, -7000), (20700, E.up_top), (20250, E.up_top)]
_p, _v = hall("Power", "EscapeExit", "Molding", vias=((19000, -10300), (16500, -9300), (16500, -5600)), want=(("floors", 3), ("parkour", "volt", "shocked")))
TOUR += _p
mission("power", "Power", "SWITCH ON 3 BREAKERS", "شغّل 3 قواطع كهرب", "lever", _v, ("Power", "Molding"), keep=True)
_p, _v = hall("Molding", "Power", "Assembly", vias=((11000, -7900),), want=(("crushers",), ("parkour", "lava", "burned")))
TOUR += _p
_p, _v = hall("Assembly", "Molding", "Warehouse", want=(("bridge",), ("crushers",), ("lasers", True), ("parkour", "toxic", "fell")))
TOUR += _p
_p, _v = hall("Warehouse", "Assembly", "Painting", vias=((8600, 5900),), want=(("lasers",), ("floors", 3)))
TOUR += _p
mission("card", "Warehouse", "FIND THE BLUE CARD", "دوّر على البطاقة الزرقا", "card", _v, ("Warehouse", "Painting"))
_p, _v = hall("Painting", "Warehouse", "Lab", vias=((17000, 6600),), want=(("parkour", "toxic", "fell"), ("crushers",)))
TOUR += _p
_p, _v = hall("Lab", "Painting", "DeepStairs", vias=((17000, -1800),))
TOUR += _p
mission("heart", "Lab", "TAKE THE CLOCK HEART", "خذ قلب الساعة", "heart", _v, ("Lab", "DeepStairs"))
TOUR += [(20400, 1500), (20400, -2400)]
_p, _v = hall("Graveyard", "DeepStairs", "Esc2_01_Vent", vias=((17300, -1300),))
TOUR += _p
TOUR += run_tour("Esc2")[:-1] + [(4700, -1500), (4300, -1290), (4300, -1500), (3960, -1500)]
mission("lift", "Esc2_14_Room", "PULL THE LEVER AND GET IN THE LIFT", "اسحب الذراع وادخل المصعد", "lever", [(4260, -1240)], keep=True)
END = dict(x0=3810, y0=-1700, x1=4120, y1=-1300, z=-1400.0)

# ------------------------------------------------------------------ where you come back to after you die
CHECK["Studio"] = L.PLAYER["p"][:2] + (0.0, L.PLAYER["yaw"])
CHECK["Service"] = (1250, -100, F, 0)
CHECK["EscapeDown"] = (400, -8900, F, -90)
CHECK["EscapeUp"] = (20700, -7000, 0.0, -90)
CHECK["DeepStairs"] = (20400, 1500, F, -90)
for _tag in ("Esc1Top", "Esc1", "Esc2"):
    for _i, _m in enumerate(E.RUNS[_tag]):
        if _i == 0 or _m["kind"] == "Room":
            _d = _m["d"]
            CHECK[_m["name"]] = (_m["a"][0] + _d[0] * 130, _m["a"][1] + _d[1] * 130, ROOMS[_m["name"]]["z"], {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): -90}[_d])
START = CHECK["Studio"]
INDEX = {n: i for i, n in enumerate(L.ROUTE)}
DEAD = E.DEADENDS

# ------------------------------------------------------------------ the two things that come after you
CHASES = []
for _id, _tag, _body in (("C1", "Esc1", "black"), ("C2", "Esc2", "redwall")):
    _legs = E.RUNS[_tag]
    _pts = [(E.RUNS[_tag][0]["a"][0], E.RUNS[_tag][0]["a"][1], _legs[0]["kind"])] + [(m["end"][0], m["end"][1], _legs[min(i + 1, len(_legs) - 1)]["kind"]) for i, m in enumerate(_legs)]
    _z = ROOMS[_legs[0]["name"]]["z"]
    figure(_legs[0]["name"], "Chaser", _pts[0][0] + _legs[0]["d"][0] * 150, _pts[0][1] + _legs[0]["d"][1] * 150, 0, 118, _body, "lockred", 0, dyn=_id, eyes="lamp_red")
    CHASES.append(dict(id=_id, prefix=_tag + "_", pts=_pts, z=_z))

TEXT = {
    "path": ("FOLLOW THE PATH", "امش على المسار"), "run": ("RUN. THE ARROWS LIE.", "اهرب. الأسهم تكذب."), "open": ("THE DOOR IS OPEN", "انفتح الباب"),
    "fell": ("YOU FELL", "طحت"), "shocked": ("SHOCKED", "صعقك الكهرب"), "burned": ("BURNED", "احترقت"), "laser": ("THE LASER GOT YOU", "صادك الليزر"),
    "crushed": ("CRUSHED", "انسحقت"), "caught": ("IT CAUGHT YOU", "مسكك"), "bitten": ("DEAD END", "طريق مسدود"), "end": ("YOU ESCAPED", "هربت من المصنع"),
}
