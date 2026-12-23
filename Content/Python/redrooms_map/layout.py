"""The whole RED ROOMS map as plain numbers. No Unreal in here, so it can be checked anywhere.

Unreal units (cm): X forward, Y right, Z up. The player's chair looks along +X, so
the steel door is on the left (-Y), the high windows are ahead (+X) and the bathroom is on the right (+Y).
The factory floor is F above the basement floor.
"""
F = 450.0      # height of the factory floor over the basement floor
T = 20.0       # wall thickness, inside each room's own size

ROOMS = {}     # name -> dict(x0,y0,x1,y1,z,h,color)
OPENINGS = []  # dict(room, side, at, w, h, sill)
PIECES = []    # dict(name, room, shape, c, s, color, rot, solid)
LIGHTS = []    # dict(room, p, color, power, radius, kind, look)
CAMERAS = []   # dict(name, room, p, look, fov)
DOLLS = {}     # doll -> [(place, (x,y,z), yaw)]
CHASE = []     # points of the night 5 run
DOLL_SIZE = {"Father": (90, 230), "Mother": (75, 210), "Child": (55, 140)}

COLORS = {
    "concrete": (.30, .30, .31), "plaster": (.46, .43, .38), "tile": (.55, .60, .56), "steel": (.22, .24, .27),
    "wood": (.33, .20, .11), "red": (.45, .03, .03), "gold": (.75, .52, .10), "pearl": (.85, .80, .80),
    "pink": (.85, .35, .50), "blue": (.20, .50, .85), "yellow": (.90, .72, .12), "green": (.15, .50, .25),
    "black": (.03, .03, .03), "screen": (.10, .16, .22), "cream": (.62, .56, .44), "wet": (.13, .16, .17),
    "redwall": (.30, .05, .05), "redcloth": (.42, .02, .02), "trim": (.12, .12, .13), "checker": (.50, .42, .32), "hazard": (.85, .62, .05),
    "lamp_red": (1, .10, .05), "lamp_warm": (1, .72, .40), "lamp_sick": (.85, .9, .45), "lamp_cold": (.5, .7, 1),
    "glow_screen": (.10, .22, .34), "glow_window": (.9, .6, .25),
}
# material -> (surface picture, its size in cm, roughness, metal, glow)
SURFACE = {
    "concrete": ("concrete", 300, .9, 0, 0), "plaster": ("plaster", 350, .9, 0, 0), "tile": ("tile", 160, .35, 0, 0), "steel": ("metal", 250, .45, .8, 0),
    "wood": ("wood", 220, .7, 0, 0), "cream": ("plaster", 400, .8, 0, 0), "wet": ("concrete", 260, .2, 0, 0), "redwall": ("plaster", 350, .85, 0, 0),
    "redcloth": ("cloth", 160, .95, 0, 0), "trim": ("metal", 200, .5, .6, 0), "checker": ("checker", 400, .4, 0, 0), "hazard": ("hazard", 80, .7, 0, 0),
    "gold": ("plain", 200, .3, .9, 0), "green": ("plain", 200, .6, 0, 0),
    "lamp_red": ("plain", 200, .5, 0, 12), "lamp_warm": ("plain", 200, .5, 0, 12), "lamp_sick": ("plain", 200, .5, 0, 10), "lamp_cold": ("plain", 200, .5, 0, 12),
    "glow_screen": ("plain", 200, .2, 0, 2.5), "glow_window": ("plain", 200, .3, 0, 3),
}
for _c in COLORS:
    SURFACE.setdefault(_c, ("plain", 200, .5, 0, 0))


def room(name, x0, y0, x1, y1, z, h, wall, floor):
    ROOMS[name] = dict(x0=x0, y0=y0, x1=x1, y1=y1, z=z, h=h, wall=wall, floor=floor)


def opening(rooms, side_of_first, at, w, h, sill=0.0):
    """A hole in the wall. With two rooms, the matching hole is made in the wall of the second one."""
    other = {"+x": "-x", "-x": "+x", "+y": "-y", "-y": "+y"}
    names = rooms if isinstance(rooms, tuple) else (rooms,)
    for n, side in zip(names, (side_of_first, other[side_of_first])):
        OPENINGS.append(dict(room=n, side=side, at=at, w=w, h=h, sill=sill))


def box(rm, name, x, y, z, sx, sy, sz, color, shape="Cube", rot=(0, 0, 0), solid=True):
    """x, y are the centre and z is the underside, measured from the room's own floor."""
    PIECES.append(dict(name=name, room=rm, shape=shape, c=(x, y, ROOMS[rm]["z"] + z + sz / 2), s=(sx, sy, sz),
                       color=color, rot=rot, solid=solid))


def light(rm, x, y, z, color, power, radius, kind="point", look=None):
    LIGHTS.append(dict(room=rm, p=(x, y, ROOMS[rm]["z"] + z), color=color, power=power, radius=radius, kind=kind,
                       look=None if look is None else (look[0], look[1], ROOMS[rm]["z"] + look[2])))


def camera(name, rm, p, look, fov=90):
    z = ROOMS[rm]["z"]
    CAMERAS.append(dict(name=name, room=rm, p=(p[0], p[1], z + p[2]), look=(look[0], look[1], z + look[2]), fov=fov))


# ------------------------------------------------------------------ rooms
room("Studio", -450, -600, 450, 600, 0, 320, "plaster", "concrete")            # 12 x 9 m
room("Bathroom", -175, 600, 175, 1050, 0, 280, "tile", "tile")                 # 4.5 x 3.5 m
room("Vent", 450, -400, 770, 400, 180, 130, "steel", "steel")
room("Stairs", -200, -1800, 200, -600, 0, 770, "concrete", "concrete")
room("Backstage", -600, -2600, 600, -1800, F, 420, "concrete", "wood")
room("Stage", -800, -4200, 600, -2600, F, 520, "redwall", "wood")
room("Tunnel", 600, -4200, 1100, 1200, F, 400, "concrete", "concrete")
room("Station", 1100, -4200, 2500, -2300, F, 520, "cream", "checker")
room("Maintenance", -400, 500, 600, 1200, F, 340, "steel", "wet")
room("Workshop", -600, -400, 600, 500, F, 340, "wood", "concrete")

opening(("Studio", "Stairs"), "-y", 0, 110, 215)
opening(("Studio", "Bathroom"), "+y", 0, 95, 210)
opening(("Studio", "Vent"), "+x", -200, 150, 70, 220)
opening(("Studio", "Vent"), "+x", 200, 150, 70, 220)
opening(("Stairs", "Backstage"), "-y", 0, 140, 220, 0)     # at the top: the sill is set below
OPENINGS[-2]["sill"] = F
opening(("Backstage", "Tunnel"), "+x", -2200, 220, 260)
opening(("Stage", "Tunnel"), "+x", -3750, 320, 300)
opening(("Tunnel", "Station"), "+x", -3300, 900, 340)
opening(("Tunnel", "Maintenance"), "-x", 850, 150, 220)
opening(("Tunnel", "Workshop"), "-x", 50, 130, 215)

# ------------------------------------------------------------------ studio (the real one stays in MainRoom)
R = "Studio"
box(R, "Desk", 150, 0, 0, 90, 220, 75, "wood")
box(R, "Chair_Seat", 20, 0, 0, 55, 55, 48, "black")
box(R, "Chair_Back", -5, 0, 48, 10, 55, 65, "black")
for i in range(9):
    box(R, "CRT_%d" % (i + 1), 395, -120 + 120 * (i % 3), 40 + 58 * (i // 3), 60, 105, 52, "screen")
box(R, "Broadcast_Screen", 175, -85, 75, 12, 80, 50, "screen")
box(R, "Webcam_Tripod", 110, 85, 75, 8, 8, 45, "black", "Cylinder")
box(R, "Webcam", 110, 85, 120, 14, 12, 10, "red")
box(R, "OnAir_Sign", 0, -575, 235, 80, 10, 25, "red")
box(R, "SteelDoor", -108, -572, 0, 106, 12, 212, "steel")
box(R, "FourthChair_Seat", -330, 430, 0, 45, 45, 46, "red")
box(R, "FourthChair_Back", -350, 430, 46, 6, 45, 60, "red")
box(R, "DinnerPicture", -428, 0, 140, 4, 120, 80, "gold")
light(R, 330, 0, 200, "blue_cold", 900, 700)
light(R, 0, -530, 250, "red", 350, 420)

R = "Bathroom"
box(R, "Sink", 135, 720, 65, 40, 60, 20, "pearl")
box(R, "BrokenMirror", 152, 720, 120, 4, 60, 80, "screen")
box(R, "Drain", -60, 900, 0, 90, 90, 4, "black", "Cylinder", solid=False)
box(R, "SewerPipe", -110, 985, 0, 60, 60, 280, "steel", "Cylinder")
light(R, 0, 820, 250, "sick", 450, 500)

R = "Vent"
box(R, "Shaft_From_Tunnel", 710, 0, 125, 90, 90, 4, "black", solid=False)
light(R, 700, 0, 90, "red", 120, 350)

# ------------------------------------------------------------------ stairs: 25 steps of 18 cm
R = "Stairs"
for i in range(25):
    box(R, "Step_%02d" % (i + 1), 0, -850 - 28 * i - 14, 0, 360, 28, 18 * (i + 1), "concrete")
box(R, "TopLanding", 0, -1665, 0, 360, 230, F, "concrete")
box(R, "PrizeRoom_LockedDoor", 176, -720, 0, 8, 100, 210, "yellow")
light(R, 0, -700, 290, "warm", 350, 700)
light(R, 0, -1660, F + 270, "red", 220, 600)

# ------------------------------------------------------------------ behind the curtain
R = "Backstage"
box(R, "PrizeDoor_Frame", -572, -2200, 0, 16, 170, 250, "gold")
box(R, "PrizeDoor", -560, -2200, 0, 12, 130, 225, "pink")
box(R, "Missing_Board", -300, -1826, 100, 260, 8, 130, "cream")
for i in range(8):
    box(R, "Missing_Poster_%d" % (i + 1), -385 + 57 * (i % 4), -1832, 112 + 58 * (i // 4), 40, 4, 50, "pearl")
for i, (x, y, s) in enumerate([(-480, -1900, 90), (-480, -1990, 70), (440, -1900, 100), (470, -2490, 110), (350, -2510, 80)]):
    box(R, "Crate_%d" % (i + 1), x, y, 0, s, s, s, "wood")
for i in range(3):
    box(R, "Cable_%d" % (i + 1), -200 + 170 * i, -2200, 330 + 12 * i, 6, 700, 6, "black", solid=False)
light(R, 150, -2300, 360, "warm", 300, 900)
light(R, -480, -2200, 290, "red", 250, 500)

# ------------------------------------------------------------------ the stage
R = "Stage"
box(R, "Platform", -100, -2850, 0, 1100, 460, 80, "wood")
box(R, "Curtain", -100, -2632, 80, 1100, 20, 400, "red")
box(R, "Curtain_Left", -600, -3050, 80, 90, 30, 400, "red")
box(R, "Curtain_Right", 400, -3050, 80, 90, 30, 400, "red")
box(R, "Family_Picture", -100, -2648, 300, 260, 8, 150, "gold")
box(R, "DinnerTable", -100, -2830, 80, 260, 100, 76, "cream")
for i, (x, col) in enumerate([(-300, "red"), (-160, "pink"), (-40, "blue"), (100, "black")]):
    box(R, "Chair%d_Seat" % (i + 1), x, -2735, 80, 44, 44, 46, col)
    box(R, "Chair%d_Back" % (i + 1), x, -2712, 126, 44, 6, 60, col)
for i in range(3):
    box(R, "StageStep_%d" % (i + 1), 250, -3097.5 - 35 * i, 0, 180, 35, 60 - 20 * i, "wood")
for r in range(4):
    for k in (-1, 1):
        box(R, "Bench_%d%s" % (r + 1, "L" if k < 0 else "R"), -100 + 270 * k, -3330 - 170 * r, 0, 400, 45, 45, "yellow" if r % 2 else "blue")
light(R, -100, -3500, 480, "warm", 4500, 1400, "spot", (-100, -2800, 100))
light(R, -650, -3900, 300, "red", 250, 900)

# ------------------------------------------------------------------ the tunnel: rails, belts, half-built dolls
R = "Tunnel"
for k in (-1, 1):
    box(R, "Rail_%s" % ("L" if k < 0 else "R"), 960 + 35 * k, -1500, 0, 8, 5340, 8, "steel", solid=False)
for i in range(26):
    box(R, "Sleeper_%02d" % (i + 1), 960, -4080 + 205 * i, 0, 120, 22, 4, "wood", solid=False)
box(R, "Conveyor", 665, -1050, 0, 70, 1300, 80, "black")
for i in range(5):
    y = -1600 + 260 * i
    box(R, "HalfDoll_Body_%d" % (i + 1), 665, y, 80, 34, 40, 55, ("red", "pearl", "blue")[i % 3])
    box(R, "HalfDoll_Head_%d" % (i + 1), 665, y, 135, 30, 30, 30, "cream", "Sphere")
for i in range(3):
    y = -1470 + 430 * i
    box(R, "RobotArm_Post_%d" % (i + 1), 650, y, 250, 30, 30, 150, "yellow", "Cylinder", solid=False)
    box(R, "RobotArm_Hand_%d" % (i + 1), 690, y, 225, 110, 22, 25, "yellow", solid=False)
box(R, "PF04_EmptyBox_Base", 680, -1950, 0, 110, 130, 15, "wood")
box(R, "PF04_EmptyBox_Back", 632, -1950, 15, 12, 130, 200, "wood")
box(R, "PF04_EmptyBox_SideA", 685, -2009, 15, 94, 12, 200, "wood")
box(R, "PF04_EmptyBox_SideB", 685, -1891, 15, 94, 12, 200, "wood")
box(R, "VentGrate", 710, 300, 0, 110, 110, 6, "black", solid=False)
for i, y in enumerate((-3950, -2500, -1300, -100, 1000)):
    light(R, 850, y, 350, "red" if i % 2 else "warm", 380, 950)

# ------------------------------------------------------------------ station and playground
R = "Station"
for k in (-1, 1):
    box(R, "StationRail_%s" % ("A" if k < 0 else "B"), 1800, -3950 + 35 * k, 0, 1300, 8, 8, "steel", solid=False)
for i, col in enumerate(("red", "yellow", "blue", "green")):
    x = 1350 + 230 * i
    box(R, "Train_Car%d" % (i + 1), x, -3950, 25, 200, 110, 70, col)
    for k in (-1, 1):
        box(R, "Train_Car%d_Bench%s" % (i + 1, "A" if k < 0 else "B"), x + 45 * k, -3950, 95, 35, 100, 25, "cream")
box(R, "Train_Chimney", 1290, -3950, 95, 35, 35, 70, "black", "Cylinder")
box(R, "Platform", 1750, -3760, 0, 1000, 130, 25, "cream")
box(R, "TicketBooth", 2380, -3500, 0, 160, 160, 230, "red")
box(R, "MainGate_Locked", 2472, -3100, 0, 16, 340, 300, "steel")
bx, by, bw = 1520, -2640, 420
for n, x, y, sx, sy in (("N", bx, by + bw / 2, bw, 20), ("S", bx, by - bw / 2, bw, 20), ("E", bx + bw / 2, by, 20, bw), ("W", bx - bw / 2, by, 20, bw)):
    box(R, "BallPit_%s" % n, x, y, 0, sx, sy, 60, "blue")
box(R, "BallPit_Fill", bx, by, 0, bw - 20, bw - 20, 30, "yellow")
for i in range(36):
    a, b = i % 6, i // 6
    box(R, "Ball_%02d" % (i + 1), bx - 160 + 64 * a + 9 * (b % 2), by - 160 + 64 * b, 28, 28, 28, 28, ("red", "blue", "green", "pink")[(a * 3 + b) % 4], "Sphere", solid=False)
box(R, "LostShoe", bx + 60, by - 90, 57, 22, 9, 9, "pearl", solid=False)
box(R, "Slide_Tower", 2150, -2480, 0, 120, 120, 190, "green")
box(R, "Slide_Ramp", 2150, -2660, 85, 80, 300, 10, "yellow", rot=(0, 0, 36))
light(R, 1750, -3500, 480, "warm", 900, 1500)
light(R, 1500, -2600, 380, "blue_cold", 450, 900)
light(R, 2300, -2600, 380, "red", 300, 800)

# ------------------------------------------------------------------ maintenance (over the bathroom)
R = "Maintenance"
for i in range(4):
    box(R, "Pipe_%d" % (i + 1), 100, 1130 - 45 * i, 285 - 8 * (i % 2), 960, 22, 22, ("steel", "red")[i % 2], solid=False)
box(R, "Boiler", -300, 1050, 0, 130, 130, 230, "steel", "Cylinder")
box(R, "FuseBox", 250, 526, 110, 90, 14, 130, "yellow")
box(R, "BigDrain", -60, 900, 0, 150, 150, 5, "black", "Cylinder", solid=False)
box(R, "PartyHat", 30, 940, 5, 18, 18, 24, "pink", "Cone", solid=False)
box(R, "Puddle", 200, 760, 0, 260, 170, 1.5, "black", "Cylinder", solid=False)
light(R, 350, 850, 300, "warm", 280, 700)
light(R, -200, 750, 300, "sick", 260, 600)

# ------------------------------------------------------------------ the engineer's workshop (sound only on CAM 7)
R = "Workshop"
box(R, "Workbench", -150, 440, 0, 500, 80, 90, "wood")
box(R, "Dummy_Stand", -350, -150, 0, 70, 70, 15, "steel", "Cylinder")
box(R, "PF04_Frame", -350, -150, 15, 60, 40, 180, "steel")
box(R, "Warning_Sign", 100, 474, 150, 160, 6, 60, "yellow")
box(R, "Shelf", -568, 100, 0, 40, 400, 220, "wood")
light(R, -150, 300, 290, "warm", 220, 700)

# ------------------------------------------------------------------ the seven cameras
camera("CAM1_Stage", "Stage", (-560, -3900, 330), (-80, -2850, 170), 58)
camera("CAM2_Station", "Station", (2380, -3700, 400), (1600, -2950, 60), 80)
camera("CAM3_Tunnel", "Tunnel", (985, -2345, 345), (800, -1650, 70), 80)
camera("CAM4_Backstage", "Backstage", (560, -1840, 360), (-250, -2330, 80), 95)
camera("CAM5_Maintenance", "Maintenance", (555, 545, 300), (-60, 930, 40), 95)
camera("CAM6_Stairs", "Stairs", (-165, -640, 285), (40, -1000, 90), 95)
camera("CAM7_Workshop", "Workshop", (550, -350, 300), (-250, 200, 80), 95)

# ------------------------------------------------------------------ where each doll can stand (yaw 0 looks along +X)
S80 = F + 80
DOLLS["Father"] = [("CAM1_Stage", (-330, -2920, S80), -90), ("CAM4_Backstage", (-120, -2250, F), 45),
                   ("CAM6_Stairs", (0, -745, 0), 90), ("DOOR", (0, -530, 0), 90)]
DOLLS["Mother"] = [("CAM1_Stage", (-100, -2960, S80), -90), ("CAM3_Tunnel", (830, -1750, F), -90),
                   ("VENT", (700, 0, 180), 180), ("WINDOW", (530, 200, 180), 180)]
DOLLS["Child"] = [("CAM1_Stage", (130, -2920, S80), -90), ("CAM2_Station", (1900, -3080, F), -50),
                  ("CAM5_Maintenance", (110, 830, F), -45), ("BATHROOM", (0, 650, 0), -90)]
CRAWLS = {("Mother", "VENT"), ("Mother", "WINDOW")}   # the duct is low: she is on hands and knees here

# night 5: stairs, behind the curtain, tunnel, stage
CHASE = [(0, -540, 0), (0, -780, 0), (0, -1560, F), (0, -1700, F), (0, -1950, F), (250, -2200, F), (850, -2200, F),
         (850, -3750, F), (500, -3750, F), (500, -3240, F), (250, -3240, F), (250, -3000, S80), (250, -2900, S80)]

PLAYER = dict(p=(20, 0, 100), yaw=0)


def walls(name):
    """Cuts a room's walls around its openings. Returns (piece name, centre, size, colour)."""
    r = ROOMS[name]
    out = []
    for side in ("-x", "+x", "-y", "+y"):
        along_y = side[1] == "x"
        a0, a1 = (r["y0"], r["y1"]) if along_y else (r["x0"] + T, r["x1"] - T)
        edge = r[("x" if along_y else "y") + ("1" if side[0] == "+" else "0")]
        mid = edge - T / 2 if side[0] == "+" else edge + T / 2
        holes = sorted((o for o in OPENINGS if o["room"] == name and o["side"] == side), key=lambda o: o["at"])
        parts, cur = [], a0
        for o in holes:
            h0, h1 = o["at"] - o["w"] / 2, o["at"] + o["w"] / 2
            parts.append((cur, h0, 0, r["h"]))
            if o["sill"] > 0:
                parts.append((h0, h1, 0, o["sill"]))
            parts.append((h0, h1, o["sill"] + o["h"], r["h"]))
            cur = h1
        parts.append((cur, a1, 0, r["h"]))
        for i, (p0, p1, z0, z1) in enumerate(parts):
            if p1 - p0 < 0.5 or z1 - z0 < 0.5:
                continue
            c, s = (p0 + p1) / 2, p1 - p0
            zc = r["z"] + (z0 + z1) / 2
            out.append(("Wall_%s%s_%d" % ("East" if along_y else "South", "P" if side[0] == "+" else "N", i),
                        (mid, c, zc) if along_y else (c, mid, zc), (T, s, z1 - z0) if along_y else (s, T, z1 - z0), r["wall"]))
    cx, cy, sx, sy = (r["x0"] + r["x1"]) / 2, (r["y0"] + r["y1"]) / 2, r["x1"] - r["x0"], r["y1"] - r["y0"]
    out.append(("Floor", (cx, cy, r["z"] - T / 2), (sx, sy, T), r["floor"]))
    out.append(("Ceiling", (cx, cy, r["z"] + r["h"] + T / 2), (sx, sy, T), "concrete"))
    return out


# the vent openings are given from the studio floor; the duct's own floor is higher
for _o in OPENINGS:
    if _o["room"] == "Vent":
        _o["sill"] = 220 - 180


from . import bigfactory as _big  # noqa: E402,F401  (must come before details, which dresses every room)
from . import details as _details  # noqa: E402,F401  (adds its pieces to PIECES)
from . import escape as _escape  # noqa: E402,F401  (after details: it dresses its own corridors)

DOLL_PARTS = _big.DOLL_PARTS   # already standing at their first place on the stage
ESCAPE, ROUTE = _escape.ESCAPE, _escape.ROUTE
from . import play as PLAY  # noqa: E402  (last: looks, life, the fenced path, traps and missions)

AREA = sum((r["x1"] - r["x0"]) * (r["y1"] - r["y0"]) for r in ROOMS.values()) / 10000.0   # square metres
TEXTS = _details.TEXTS + _big.BIG_TEXTS
