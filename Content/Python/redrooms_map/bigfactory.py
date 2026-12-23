"""The giant factory around the core: twelve halls on the factory floor and one deep under it. Same units as layout.py."""
from . import layout as L

box, light, room, opening, F = L.box, L.light, L.room, L.opening, L.F
DEEP = -1400.0
BIG_TEXTS = []   # room, name, text, x, y, z, yaw, size, colour


def deco(rm, name, x, y, z, sx, sy, sz, color, shape="Cube", tilt=0):
    box(rm, name, x, y, z, sx, sy, sz, color, shape, (0, 0, tilt), solid=False)


def words(rm, name, text, x, y, z, yaw, size, color=(255, 205, 80)):
    BIG_TEXTS.append(dict(room=rm, name=name, text=text, p=(x, y, L.ROOMS[rm]["z"] + z), yaw=yaw, size=size, color=color))


def spread(a, b, step):
    n = max(int((b - a) // step), 1)
    gap = (b - a) / n
    return [a + gap * (i + .5) for i in range(n)]


# ------------------------------------------------------------------ halls
room("Service", 1100, -400, 2500, 200, F, 350, "steel", "concrete")
room("Lobby", 2500, -5200, 6500, -1200, F, 1500, "cream", "checker")
room("ToyStore", 2500, -1200, 6500, 3000, F, 900, "cream", "checker")
room("ToyTown", 2500, 3000, 6500, 9000, F, 1300, "blue", "green")
room("Offices", 2500, -8000, 6500, -5200, F, 420, "plaster", "wood")
room("Cafeteria", 2500, -11000, 6500, -8000, F, 600, "tile", "checker")
room("Avenue", 6500, -11000, 7500, 9000, F, 1000, "concrete", "concrete")
room("Molding", 7500, -11000, 14500, -5000, F, 1600, "steel", "concrete")
room("Assembly", 7500, -5000, 14500, 3000, F, 1700, "concrete", "concrete")
room("Warehouse", 7500, 3000, 14500, 9000, F, 1500, "steel", "concrete")
room("Power", 14500, -11000, 20000, -3000, F, 1800, "steel", "concrete")
room("Lab", 14500, -3000, 20000, 2000, F, 600, "tile", "tile")
room("Painting", 14500, 2000, 20000, 9000, F, 1300, "concrete", "wet")
room("DeepStairs", 20000, -3000, 20800, 2000, DEEP, 2350, "concrete", "concrete")
room("Graveyard", 14500, -3000, 20000, 2000, DEEP, 1300, "concrete", "wet")

opening(("Tunnel", "Service"), "+x", -100, 260, 270)
opening(("Service", "ToyStore"), "+x", -100, 260, 270)
opening(("Station", "Lobby"), "+x", -2750, 260, 300)
opening(("Lobby", "ToyStore"), "+y", 4500, 900, 600)
opening(("ToyStore", "ToyTown"), "+y", 4500, 700, 500)
opening(("Lobby", "Offices"), "-y", 5600, 240, 260)
opening(("Offices", "Cafeteria"), "-y", 3400, 240, 260)
opening(("Lobby", "Avenue"), "+x", -3200, 1000, 700)
opening(("ToyStore", "Avenue"), "+x", 900, 500, 450)
opening(("ToyTown", "Avenue"), "+x", 6000, 500, 450)
opening(("Offices", "Avenue"), "+x", -6600, 240, 260)
opening(("Cafeteria", "Avenue"), "+x", -9500, 400, 350)
opening(("Avenue", "Molding"), "+x", -8000, 800, 700)
opening(("Avenue", "Assembly"), "+x", -1000, 1200, 800)
opening(("Avenue", "Warehouse"), "+x", 6000, 800, 700)
opening(("Molding", "Assembly"), "+y", 11000, 700, 600)
opening(("Assembly", "Warehouse"), "+y", 11000, 700, 600)
opening(("Molding", "Power"), "+x", -8000, 600, 550)
opening(("Assembly", "Lab"), "+x", -500, 400, 350)
opening(("Warehouse", "Painting"), "+x", 6000, 600, 550)
opening(("Power", "Lab"), "+y", 17000, 300, 300)
opening(("Lab", "Painting"), "+y", 17000, 300, 300)
opening(("Lab", "DeepStairs"), "+x", 1500, 260, 280)
L.OPENINGS[-1]["sill"] = F - DEEP
opening(("Graveyard", "DeepStairs"), "+x", -2400, 400, 400)

# ------------------------------------------------------------------ structure every giant hall shares
for rm, step in (("Lobby", 1000), ("Molding", 1170), ("Assembly", 1170), ("Warehouse", 1170), ("Power", 1100), ("Painting", 1100), ("ToyTown", 1000), ("Graveyard", 1100)):
    r = L.ROOMS[rm]
    for i, x in enumerate(spread(r["x0"], r["x1"], step)):
        deco(rm, "Truss_%d" % i, x, (r["y0"] + r["y1"]) / 2, r["h"] - 70, 40, r["y1"] - r["y0"] - 40, 45, "steel")
        for k, y in ((0, r["y0"] + 45), (1, r["y1"] - 45)):
            clash = any(o["room"] == rm and o["side"] == ("-y", "+y")[k] and abs(o["at"] - x) < o["w"] / 2 + 60 for o in L.OPENINGS)
            if not clash:
                box(rm, "Column_%d_%d" % (i, k), x, y, 0, 50, 50, r["h"] - 70, "trim")
for rm, nx, ny, color, power, z in (
        ("Lobby", 2, 2, "warm", 3200, 900), ("ToyStore", 2, 2, "warm", 1500, 620), ("ToyTown", 2, 3, "blue_cold", 2200, 900), ("Offices", 3, 2, "sick", 600, 330),
        ("Cafeteria", 3, 2, "sick", 900, 450), ("Avenue", 1, 9, "warm", 1500, 700), ("Molding", 3, 3, "red", 3600, 1000), ("Assembly", 3, 3, "warm", 3600, 1100),
        ("Warehouse", 3, 2, "blue_cold", 3400, 1200), ("Power", 2, 3, "sick", 3600, 1100), ("Lab", 3, 2, "blue_cold", 1300, 450), ("Painting", 2, 3, "red", 3000, 900),
        ("Graveyard", 2, 2, "red", 2600, 800), ("Service", 2, 1, "red", 450, 280)):
    r = L.ROOMS[rm]
    for i in range(nx):
        for k in range(ny):
            light(rm, r["x0"] + (r["x1"] - r["x0"]) * (i + .5) / nx, r["y0"] + (r["y1"] - r["y0"]) * (k + .5) / ny, z,
                  "red" if (i + k) % 4 == 3 else color, power, max((r["x1"] - r["x0"]) / nx, (r["y1"] - r["y0"]) / ny) * .95)
light("DeepStairs", 20400, 1500, F - DEEP + 350, "warm", 900, 1400)
light("DeepStairs", 20400, -600, 1500, "red", 900, 1700)
light("DeepStairs", 20400, -2400, 450, "red", 700, 1300)


def giant(rm, tag, x, y, z, h, body, trim, solid=True):
    """A doll made of simple shapes, facing -y. h is its height."""
    u = h / 100.0
    for e in (-1, 1):
        box(rm, tag + "_Leg%d" % e, x + 9 * u * e, y, z, 11 * u, 12 * u, 32 * u, "black", "Cylinder", solid=solid)
        deco(rm, tag + "_Arm%d" % e, x + 21 * u * e, y, z + 34 * u, 8 * u, 8 * u, 30 * u, body, "Cylinder")
        deco(rm, tag + "_Hand%d" % e, x + 21 * u * e, y, z + 28 * u, 10 * u, 10 * u, 10 * u, "pearl", "Sphere")
        deco(rm, tag + "_Eye%d" % e, x + 5.5 * u * e, y - 10.5 * u, z + 78 * u, 6 * u, 4 * u, 8 * u, "pearl", "Sphere")
        deco(rm, tag + "_Pupil%d" % e, x + 5.5 * u * e, y - 12.4 * u, z + 80.5 * u, 2.6 * u, 1.6 * u, 3.4 * u, "lamp_red", "Sphere")
        deco(rm, tag + "_Cheek%d" % e, x + 9 * u * e, y - 9 * u, z + 71 * u, 4.5 * u, 3 * u, 4.5 * u, "pink", "Sphere")
    box(rm, tag + "_Body", x, y, z + 30 * u, 32 * u, 20 * u, 38 * u, body, "Cylinder", solid=solid)
    for i in range(3):
        deco(rm, tag + "_Button%d" % i, x, y - 9.6 * u, z + (38 + 9 * i) * u, 3.4 * u, 2 * u, 3.4 * u, trim, "Sphere")
    deco(rm, tag + "_Collar", x, y, z + 65 * u, 25 * u, 21 * u, 4 * u, trim, "Cylinder")
    deco(rm, tag + "_Head", x, y, z + 66 * u, 27 * u, 25 * u, 27 * u, "cream", "Sphere")
    deco(rm, tag + "_Smile", x, y - 11 * u, z + 71 * u, 13 * u, 2.6 * u, 1.6 * u, "red")
    deco(rm, tag + "_HatBrim", x, y, z + 89 * u, 25 * u, 25 * u, 2 * u, trim, "Cylinder")
    deco(rm, tag + "_Hat", x, y, z + 90 * u, 16 * u, 16 * u, 10 * u, body, "Cylinder")
    deco(rm, tag + "_KeyStem", x, y + 13 * u, z + 50 * u, 3 * u, 10 * u, 3 * u, "gold")
    deco(rm, tag + "_KeyWing", x, y + 18 * u, z + 45 * u, 16 * u, 2 * u, 13 * u, "gold", "Sphere")


# ------------------------------------------------------------------ lobby: the family, ten metres tall
R = "Lobby"
box(R, "Statue_Base", 4500, -2300, 0, 1500, 460, 90, "redwall")
deco(R, "Statue_BaseTrim", 4500, -2300, 90, 1520, 480, 8, "gold")
giant(R, "StatueFather", 4080, -2300, 98, 1080, "red", "gold")
giant(R, "StatueMother", 4560, -2300, 98, 960, "pearl", "pink")
giant(R, "StatueChild", 4960, -2300, 98, 640, "blue", "yellow")
words(R, "Welcome", "THE PERFECT FAMILY TOY COMPANY", 4500, -1225, 1290, -90, 170)
words(R, "Slogan", "EVERY CHILD GOES HOME WITH A FRIEND", 3150, -1225, 760, -90, 50, (230, 70, 50))
for k in (-1, 1):
    box(R, "Reception_%d" % k, 4500 + 560 * k, -4300, 0, 620, 90, 110, "wood")
    deco(R, "Reception_Top_%d" % k, 4500 + 560 * k, -4300, 110, 640, 110, 6, "gold")
    box(R, "Balcony_%d" % k, 4500 + 1850 * k, -3200, 520, 260, 1980 if k < 0 else 900, 30, "wood")
    deco(R, "Balcony_Rail_%d" % k, 4500 + 1722 * k, -3200, 610, 8, 1980 if k < 0 else 900, 10, "gold")
    for i in range(5):
        box(R, "Bench_%d_%d" % (k, i), 4500 + 1150 * k, -4900 + 420 * i, 0, 90, 260, 46, ("red", "blue", "yellow")[i % 3])
for i in range(6):
    deco(R, "Banner_%d" % i, 2900 + 640 * i, -3650, 850, 170, 6, 420, ("redcloth", "blue", "yellow")[i % 3])
for i in range(8):
    box(R, "Turnstile_%d" % i, 3380 + 320 * i, -3300, 0, 40, 130, 105, "steel")

# ------------------------------------------------------------------ toy store
R = "ToyStore"
TOY = ("red", "blue", "yellow", "pink", "green", "pearl")
for a in range(4):
    for b in range(2):
        x, y = 2980 + 820 * a + (220 if a > 1 else 0), 100 + 1500 * b
        box(R, "Aisle_%d_%d" % (a, b), x, y, 0, 70, 900, 260, "wood")
        for s in range(3):
            for i in range(9):
                for e in (-1, 1):
                    deco(R, "Toy_%d%d_%d_%d_%d" % (a, b, s, i, e), x + 46 * e, y - 400 + 100 * i, 25 + 82 * s, 30, 34 + 6 * ((i + s) % 3), 44, TOY[(a + b + s + i) % 6], ("Cube", "Sphere", "Cylinder")[(i + s + a) % 3])
        deco(R, "AisleTop_%d_%d" % (a, b), x, y, 260, 90, 920, 12, "redcloth")
box(R, "Carousel_Base", 4500, 2350, 0, 760, 760, 45, "redcloth", "Cylinder")
box(R, "Carousel_Pole", 4500, 2350, 45, 90, 90, 420, "gold", "Cylinder")
deco(R, "Carousel_Roof", 4500, 2350, 465, 860, 860, 170, "redcloth", "Cone")
for i, (dx, dy) in enumerate(((270, 0), (190, 190), (0, 270), (-190, 190), (-270, 0), (-190, -190), (0, -270), (190, -190))):
    deco(R, "Horse_Pole_%d" % i, 4500 + dx, 2350 + dy, 45, 7, 7, 425, "gold", "Cylinder")
    deco(R, "Horse_Body_%d" % i, 4500 + dx, 2350 + dy, 130 + 20 * (i % 3), 38, 100, 42, TOY[i % 6], "Sphere")
    deco(R, "Horse_Head_%d" % i, 4500 + dx, 2350 + dy - 48, 165 + 20 * (i % 3), 24, 28, 50, TOY[i % 6], "Sphere")
giant(R, "StoreDoll", 6050, 2450, 0, 520, "yellow", "red")
words(R, "Store", "TOY STORE", 4500, 2975, 700, -90, 150, (255, 90, 70))

# ------------------------------------------------------------------ toy town: a street of small houses and a big wheel
R = "ToyTown"
box(R, "Road", 4500, 6000, 0, 620, 5900, 2, "trim", solid=False)
for i in range(20):
    deco(R, "RoadLine_%02d" % i, 4500, 3300 + 290 * i, 2, 14, 130, 1, "pearl")
for i in range(6):
    for k in (-1, 1):
        x, y, h = 4500 + 1080 * k, 3560 + 760 * i, 380 + 90 * ((i + k) % 3)
        if k > 0 and 5600 < y < 6400 or k < 0 and i > 3:
            continue
        c = TOY[(i * 2 + k) % 6]
        t = "House_%d%s_" % (i, "L" if k < 0 else "R")
        box(R, t + "Body", x, y, 0, 620, 520, h, c)
        for j in range(6):
            deco(R, t + "Roof%d" % j, x, y, h + 32 * j, 680 - 100 * j, 580, 32, "redcloth" if i % 2 else "wood")
        deco(R, t + "Door", x - 312 * k, y, 0, 8, 110, 220, "wood")
        for w in (-1, 1):
            deco(R, t + "Window%d" % w, x - 312 * k, y + 165 * w, 150, 8, 90, 110, "glow_window" if (i + w) % 3 else "black")
        deco(R, t + "Chimney", x + 180 * k, y + 120, h, 60, 60, 260, "concrete")
for i in range(7):
    for k in (-1, 1):
        y = 3400 + 850 * i
        if k > 0 and abs(y - 6000) < 420:
            continue
        box(R, "StreetLamp_%d%d" % (i, k), 4500 + 380 * k, y, 0, 14, 14, 380, "black", "Cylinder")
        deco(R, "StreetLamp_%d%d_Glow" % (i, k), 4500 + 380 * k, y, 380, 46, 46, 46, "lamp_warm", "Sphere")
wx, wy, wz = 3300, 7700, 640
for i in range(6):
    deco(R, "Wheel_Spoke_%d" % i, wx, wy, wz - 10, 26, 1060, 20, "steel", "Cube", 30 * i)
import math as _m  # noqa: E402
for i in range(12):
    a = _m.radians(30 * i)
    y, z = wy + 530 * _m.cos(a), wz + 530 * _m.sin(a)
    deco(R, "Wheel_Rim_%d" % i, wx, wy + 512 * _m.cos(a + _m.pi / 12), wz + 512 * _m.sin(a + _m.pi / 12) - 10, 30, 285, 20, "red", "Cube", 30 * i + 15 + 90)
    deco(R, "Wheel_Cabin_%d" % i, wx, y, z - 95, 110, 100, 85, TOY[i % 6])
for k in (-1, 1):
    box(R, "Wheel_Leg_%d" % k, wx + 90 * k, wy, 0, 40, 60, wz, "steel")
words(R, "Town", "FAMILY TOWN", 4500, 8975, 900, -90, 170, (255, 230, 120))

# ------------------------------------------------------------------ offices and cafeteria
R = "Offices"
for a in range(6):
    for b in range(4):
        x, y = 2950 + 560 * a, -7650 + 590 * b
        if abs(x - 5600) < 200 and b == 3 or abs(x - 3400) < 200 and b == 0:
            continue
        t = "Desk_%d%d_" % (a, b)
        box(R, t + "Top", x, y, 0, 180, 80, 76, "wood")
        box(R, t + "Divider", x, y + 55, 0, 240, 8, 150, "cream")
        deco(R, t + "Screen", x - 30, y + 15, 76, 48, 30, 40, "black")
        deco(R, t + "Glass", x - 30, y - 1, 82, 38, 2, 28, "glow_screen" if (a + b) % 4 == 0 else "screen")
        box(R, t + "Chair", x, y - 90, 0, 48, 48, 50, "black")
        deco(R, t + "Paper", x + 50, y, 76, 26, 34, 5, "pearl")
words(R, "Office", "MANAGEMENT", 2525, -6600, 300, 0, 60, (240, 230, 200))
R = "Cafeteria"
for a in range(5):
    for b in range(4):
        x, y = 3000 + 700 * a, -10500 + 640 * b
        t = "Table_%d%d_" % (a, b)
        box(R, t + "Top", x, y, 0, 320, 90, 76, ("red", "blue", "yellow")[(a + b) % 3])
        for e in (-1, 1):
            box(R, t + "Bench%d" % e, x, y + 95 * e, 0, 320, 40, 46, "wood")
        for i in range(3):
            deco(R, t + "Plate%d" % i, x - 100 + 100 * i, y, 76, 30, 30, 3, "pearl", "Cylinder")
box(R, "Counter", 4800, -8230, 0, 1700, 110, 110, "steel")
for i in range(5):
    deco(R, "Pot_%d" % i, 4200 + 300 * i, -8230, 110, 70, 70, 55, "trim", "Cylinder")
words(R, "Lunch", "HAPPY LUNCH HALL", 4500, -10975, 430, 90, 90)

# ------------------------------------------------------------------ the avenue: 200 metres with a train overhead
R = "Avenue"
for k in (-1, 1):
    deco(R, "SkyRail_%d" % k, 7000 + 60 * k, -1000, 560, 14, 19900, 18, "steel")
for i in range(25):
    y = -10700 + 800 * i
    if y > 8900:
        break
    deco(R, "SkyRail_Beam_%02d" % i, 7000, y, 535, 960, 30, 25, "trim")
    deco(R, "Stripe_%02d" % i, 7000, y, 0, 60, 380, 1.5, "hazard")
for i in range(6):
    c = TOY[i % 6]
    deco(R, "SkyTrain_%d" % i, 7000, -3600 + 420 * i, 580, 210, 390, 170, c)
    deco(R, "SkyTrain_%d_Window" % i, 7000, -3600 + 420 * i, 660, 214, 300, 55, "glow_window")
    deco(R, "SkyTrain_%d_Roof" % i, 7000, -3600 + 420 * i, 750, 220, 398, 14, "gold")
for n, t, y in (("A", "ASSEMBLY", -1000), ("M", "MOLDING", -8000), ("W", "WAREHOUSE", 6000)):
    words(R, "Way" + n, t, 7475, y, 830, 180, 120)
for n, t, y in (("L", "LOBBY", -3200), ("T", "TOY STORE", 900), ("F", "FAMILY TOWN", 6000), ("C", "LUNCH HALL", -9500)):
    words(R, "Way" + n, t, 6525, y, 800, 0, 80, (240, 235, 210))
for i in range(12):
    y = -10300 + 1500 * i
    if any(o["room"] == R and abs(o["at"] - y) < o["w"] / 2 + 130 for o in L.OPENINGS):
        continue
    box(R, "Cart_%d" % i, 7330, y, 0, 160, 220, 90, "yellow")
    deco(R, "Cart_%d_Load" % i, 7330, y, 90, 130, 180, 90, "wood")

# ------------------------------------------------------------------ molding: furnaces, presses, vats
R = "Molding"
for i in range(5):
    x = 8250 + 1330 * i
    t = "Furnace_%d_" % i
    box(R, t + "Body", x, -10550, 0, 800, 640, 760, "trim")
    deco(R, t + "Mouth", x, -10226, 90, 380, 12, 240, "lamp_red")
    for j in range(5):
        deco(R, t + "Bar%d" % j, x - 150 + 75 * j, -10216, 80, 14, 10, 260, "black")
    box(R, t + "Chimney", x, -10600, 760, 260, 260, 760, "concrete", "Cylinder")
for a in range(5):
    x = 8300 + 1300 * a
    for b in range(2):
        y = -9100 + 2350 * b
        t = "Press_%d%d_" % (a, b)
        box(R, t + "Base", x, y, 0, 520, 420, 110, "steel")
        for e in (-1, 1):
            box(R, t + "Post%d" % e, x + 220 * e, y, 110, 60, 300, 620, "yellow")
        deco(R, t + "Head", x, y, 730, 540, 420, 160, "trim")
        deco(R, t + "Ram", x, y, 380 + 90 * (a % 3), 300, 300, 350 - 90 * (a % 3), "steel")
        deco(R, t + "HalfHead", x, y, 110, 170, 170, 170, "cream", "Sphere")
for i in range(4):
    box(R, "Vat_%d" % i, 8700 + 1500 * i, -5650, 0, 520, 520, 420, "steel", "Cylinder") if abs(8700 + 1500 * i - 11000) > 620 else None
    if abs(8700 + 1500 * i - 11000) > 620:
        deco(R, "Vat_%d_Melt" % i, 8700 + 1500 * i, -5650, 405, 470, 470, 18, "lamp_red", "Cylinder")
words(R, "Mold", "MOLDING", 7525, -6300, 1000, 0, 190, (255, 80, 50))

# ------------------------------------------------------------------ assembly: six lines, 60 metres each
R = "Assembly"
PART = ("cream", "red", "pearl", "blue", "pink")
for a in range(6):
    x = 8250 + 1100 * a
    for b, (y, n) in enumerate(((-3150, 2700), (1050, 2700))):
        t = "Line_%d%d_" % (a, b)
        box(R, t + "Frame", x, y, 0, 170, n, 88, "steel")
        deco(R, t + "Belt", x, y, 88, 140, n - 20, 3, "black")
        for i in range(9):
            yy = y - 1200 + 300 * i
            deco(R, t + "Body%d" % i, x, yy, 91, 70, 60, 90, PART[(a + i) % 5], "Cylinder")
            if (i + a) % 4:
                deco(R, t + "Head%d" % i, x, yy, 178, 62, 60, 62, "cream", "Sphere")
                for e in (-1, 1):
                    deco(R, t + "Eye%d_%d" % (i, e), x + 13 * e, yy - 27, 205, 12, 8, 14, "black", "Sphere")
        for i in range(3):
            yy = y - 900 + 900 * i
            box(R, t + "ArmBase%d" % i, x + 190, yy, 0, 100, 100, 120, "yellow", "Cylinder")
            deco(R, t + "ArmUp%d" % i, x + 190, yy, 120, 44, 44, 300, "yellow")
            deco(R, t + "ArmOut%d" % i, x + 100, yy, 400, 240, 40, 40, "yellow")
            deco(R, t + "ArmDown%d" % i, x, yy, 290, 30, 30, 120, "trim")
for k, y in enumerate((-3150, 1050)):
    deco(R, "Crane_%d" % k, 11000, y, 1250, 6900, 90, 110, "yellow")
    deco(R, "Crane_%d_Trolley" % k, 9700 + 2600 * k, y, 1130, 240, 200, 120, "trim")
    deco(R, "Crane_%d_Cable" % k, 9700 + 2600 * k, y, 930, 8, 8, 200, "black")
giant(R, "HangingDoll", 9700, -3150, 430, 500, "red", "gold", solid=False)
box(R, "Walkway", 11000, -4750, 480, 6900, 240, 24, "steel")
deco(R, "Walkway_Rail", 11000, -4636, 585, 6900, 8, 10, "yellow")
words(R, "Assemble", "HALL A  ASSEMBLY", 7525, 1300, 1150, 0, 190)

# ------------------------------------------------------------------ warehouse
R = "Warehouse"
for a in range(7):
    x = 8050 + 980 * a
    for b, y in enumerate((4350, 7650)):
        if abs(x - 11000) < 500 and b == 0:
            continue
        n, t = 1700, "Rack_%d%d_" % (a, b)
        for i in range(5):
            for e in (-1, 1):
                box(R, t + "Post%d%d" % (i, e), x + 75 * e, y - n / 2 + n / 4 * i, 0, 14, 14, 1000, "yellow")
        for s in range(5):
            box(R, t + "Shelf%d" % s, x, y, 25 + 200 * s, 170, n, 10, "steel")
            for i in range(6):
                if (a * 7 + b * 3 + s * 5 + i * 2) % 6:
                    deco(R, t + "Box%d_%d" % (s, i), x, y - 700 + 280 * i, 35 + 200 * s, 140, 210, 100 + 25 * ((i + s) % 3), ("wood", "wood", "red", "blue", "cream")[(a + s + i) % 5])
for i in range(6):
    box(R, "Container_%d" % i, 8050 + 1130 * i, 8700, 0, 900, 280, 290, ("red", "blue", "green", "yellow")[i % 4])
for i, (x, y) in enumerate(((9500, 6000), (12600, 6150))):
    box(R, "Forklift_%d" % i, x, y, 0, 220, 130, 130, "yellow")
    deco(R, "Forklift_%d_Cage" % i, x + 20, y, 130, 120, 110, 110, "black")
    deco(R, "Forklift_%d_Mast" % i, x - 125, y, 0, 20, 100, 330, "trim")
words(R, "Store", "WAREHOUSE  3", 7525, 4500, 1150, 0, 170)

# ------------------------------------------------------------------ power plant
R = "Power"
for i in range(3):
    x, y = 16000 + 0 * i, -9900 + 2500 * i
    x = 17800
    t = "Turbine_%d_" % i
    box(R, t + "Base", x, y, 0, 760, 1500, 150, "concrete")
    for s in range(6):
        w = 640 - 60 * (s % 3)
        box(R, t + "Ring%d" % s, x, y - 600 + 240 * s, 150, w, 200, w, ("steel", "red")[s % 2])
    deco(R, t + "Glow", x - 322, y, 330, 8, 900, 40, "lamp_red")
for i in range(4):
    y = -10200 + 1850 * i
    if abs(y + 8000) < 500:
        continue
    box(R, "Coil_%d" % i, 15350, y, 0, 300, 300, 200, "concrete", "Cylinder")
    for s in range(7):
        deco(R, "Coil_%d_Disc%d" % (i, s), 15350, y, 230 + 110 * s, 250, 250, 40, "gold", "Cylinder")
    deco(R, "Coil_%d_Rod" % i, 15350, y, 200, 70, 70, 830, "trim", "Cylinder")
    deco(R, "Coil_%d_Ball" % i, 15350, y, 1030, 290, 290, 220, "lamp_cold", "Sphere")
for i in range(7):
    deco(R, "BigPipe_%d" % i, 19700, -7000, 200 + 190 * i, 120, 7800, 120, ("steel", "red", "yellow")[i % 3])
words(R, "Volt", "POWER  KEEP OUT", 14525, -5300, 1000, 0, 170, (255, 70, 40))

# ------------------------------------------------------------------ the lab
R = "Lab"
for a in range(6):
    for b in range(2):
        x, y = 15150 + 780 * a, -2350 + 3500 * b
        if abs(x - 17000) < 330:
            continue
        t = "Tank_%d%d_" % (a, b)
        box(R, t + "Base", x, y, 0, 280, 280, 70, "steel", "Cylinder")
        box(R, t + "Glass", x, y, 70, 230, 230, 330, "glow_screen", "Cylinder")
        box(R, t + "Cap", x, y, 400, 280, 280, 60, "steel", "Cylinder")
for a in range(4):
    x = 15300 + 1050 * a
    box(R, "Table_%d" % a, x, -900, 0, 260, 110, 90, "steel")
    deco(R, "Table_%d_Doll" % a, x, -900, 90, 150, 50, 34, PART[a % 5], "Cube")
    deco(R, "Table_%d_DollHead" % a, x - 100, -900, 90, 46, 46, 46, "cream", "Sphere")
    deco(R, "Table_%d_Lamp" % a, x, -900, 300, 120, 120, 14, "lamp_cold", "Cylinder")
    deco(R, "Table_%d_LampRod" % a, x, -900, 314, 8, 8, 280, "trim")
words(R, "Heart", "CLOCKHEART PROJECT", 17000 - 1300, 1975, 480, -90, 70, (120, 200, 255))

# ------------------------------------------------------------------ painting: dolls hanging from rails
R = "Painting"
for a in range(5):
    x = 15200 + 1000 * a
    deco(R, "Rail_%d" % a, x, 5500, 900, 24, 6700, 24, "steel")
    for i in range(8):
        y = 2750 + 760 * i
        t = "Hung_%d%d_" % (a, i)
        c = PART[(a + i) % 5]
        deco(R, t + "Hook", x, y, 560, 6, 6, 340, "trim")
        deco(R, t + "Head", x, y, 480, 80, 78, 84, "cream", "Sphere")
        deco(R, t + "Body", x, y, 350, 90, 70, 135, c, "Cylinder")
        for e in (-1, 1):
            deco(R, t + "Leg%d" % e, x + 24 * e, y, 260, 26, 26, 95, c, "Cylinder")
            deco(R, t + "Eye%d" % e, x + 17 * e, y - 36, 515, 14, 10, 18, "lamp_red" if (a * 8 + i) == 19 else "black", "Sphere")
    if abs(x - 17000) > 300:
        for b, c in enumerate(("red", "blue", "yellow")):
            box(R, "PaintVat_%d%d" % (a, b), x + 400, 3400 + 2300 * b + (400 if b == 1 else 0), 0, 360, 360, 180, "steel", "Cylinder")
            deco(R, "PaintVat_%d%d_Paint" % (a, b), x + 400, 3400 + 2300 * b + (400 if b == 1 else 0), 172, 320, 320, 12, c, "Cylinder")
words(R, "Paint", "PAINT  AND  SMILES", 17250, 8975, 950, -90, 170, (255, 150, 190))

# ------------------------------------------------------------------ down: 102 steps of 18 cm to the graveyard
R = "DeepStairs"
RISE = F - DEEP
STEPS = 102
box(R, "Landing", 20400, 1490, 0, 760, 980, RISE, "concrete")
for i in range(STEPS):
    top = RISE - RISE / (STEPS + 1) * (i + 1)
    box(R, "DeepStep_%03d" % (i + 1), 20400, 1000 - 28 * i - 14, 0, 760, 28, top, "concrete")
    if i % 2 == 0:
        deco(R, "DeepStepEdge_%03d" % (i + 1), 20400, 1000 - 28 * i - 26, top - 2, 756, 4, 3, "hazard")
words(R, "Never", "NEVER GO DOWN", 20025, 700, RISE + 330, 0, 60, (255, 50, 40))
R = "Graveyard"
giant(R, "Fallen", 17200, 250, 0, 1150, "black", "red")
for i in range(110):
    a, r = i * 2.39996, 520 + 175 * _m.sqrt(i)
    x, y = 17200 + r * _m.cos(a) * 1.05, -500 + r * _m.sin(a) * .8
    if not (14700 < x < 19400 and -2750 < y < 1750) or _m.hypot(x - 17200, y - 250) < 420:
        continue
    s = 50 + 14 * (i % 4)
    deco(R, "Lost_%03d_Body" % i, x, y, 0, s * 1.5, s, s, PART[i % 5], ("Cylinder", "Cube")[i % 2])
    deco(R, "Lost_%03d_Head" % i, x + s, y + s * .4, 0, s, s, s, "cream", "Sphere")
    deco(R, "Lost_%03d_Eye" % i, x + s, y + s * .4 - s * .46, s * .5, s * .2, s * .12, s * .24, "lamp_red" if i % 9 == 0 else "black", "Sphere")

# ------------------------------------------------------------------ the three walking dolls, built the same way
DOLL_PARTS = {}
for _d, _b, _t in (("Father", "red", "gold"), ("Mother", "pearl", "pink"), ("Child", "blue", "yellow")):
    _n = len(L.PIECES)
    _x, _y, _z = L.DOLLS[_d][0][1]
    giant("Stage", _d, _x, _y, _z - F, L.DOLL_SIZE[_d][1], _b, _t, solid=False)
    DOLL_PARTS[_d] = L.PIECES[_n:]
    del L.PIECES[_n:]
