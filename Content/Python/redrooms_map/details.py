"""Everything that turns the empty rooms into places. Runs on top of layout.py and uses the same units."""
from . import layout as L

box, light, ROOMS, F, T = L.box, L.light, L.ROOMS, L.F, L.T
TEXTS = []


def deco(rm, name, x, y, z, sx, sy, sz, color, shape="Cube", rot=(0, 0, 0)):
    box(rm, name, x, y, z, sx, sy, sz, color, shape, rot, solid=False)


def sign(rm, name, text, side, at, z, size, color=(255, 230, 190), off=1.0):
    """Writing on a wall. side is the wall it hangs on, at is the place along it, off is the distance from it."""
    r = ROOMS[rm]
    p = {"-x": (r["x0"] + T + off, at), "+x": (r["x1"] - T - off, at), "-y": (at, r["y0"] + T + off), "+y": (at, r["y1"] - T - off)}[side]
    TEXTS.append(dict(room=rm, name=name, text=text, p=(p[0], p[1], r["z"] + z), yaw={"-x": 0, "+x": 180, "-y": 90, "+y": -90}[side], size=size, color=color))


# ---------------------------------------------------------------- every room: skirting, door frames, lamps
for rm, r in ROOMS.items():
    if rm != "Vent":
        n = 0
        for part, c, s, _ in L.walls(rm):
            if not part.startswith("Wall") or c[2] - s[2] / 2 > r["z"] + 1:
                continue
            n += 1
            inx = 1 if c[0] < (r["x0"] + r["x1"]) / 2 else -1
            iny = 1 if c[1] < (r["y0"] + r["y1"]) / 2 else -1
            if "East" in part:
                deco(rm, "Skirting_%02d" % n, c[0] + inx * (T / 2 + 1.5), c[1], 0, 3, s[1], 14, "trim")
            else:
                deco(rm, "Skirting_%02d" % n, c[0], c[1] + iny * (T / 2 + 1.5), 0, s[0], 3, 14, "trim")
    for i, o in enumerate([o for o in L.OPENINGS if o["room"] == rm]):
        if o["w"] > 500:
            continue
        edge = r[o["side"][1] + ("1" if o["side"][0] == "+" else "0")]
        mid = edge + (T / 2 + 2) * (-1 if o["side"][0] == "+" else 1)
        for k, (a, w, z, h) in enumerate(((-o["w"] / 2 + 3, 6, o["sill"], o["h"]), (o["w"] / 2 - 3, 6, o["sill"], o["h"]), (0, o["w"], o["sill"] + o["h"] - 6, 6))):
            if o["side"][1] == "x":
                deco(rm, "Frame%d_%d" % (i, k), mid, o["at"] + a, z, T + 5, w, h, "steel")
            else:
                deco(rm, "Frame%d_%d" % (i, k), o["at"] + a, mid, z, w, T + 5, h, "steel")
LAMP = {"red": "lamp_red", "warm": "lamp_warm", "sick": "lamp_sick", "blue_cold": "lamp_cold"}
for i, d in enumerate(list(L.LIGHTS)):
    r = ROOMS[d["room"]]
    top, z = r["z"] + r["h"], d["p"][2] + 14
    if d["room"] == "Vent" or top - z < 4:
        continue
    x, y = d["p"][0], d["p"][1]
    deco(d["room"], "Lamp_%02d_Cord" % i, x, y, z + 8 - r["z"], 4, 4, top - z - 8, "black")
    deco(d["room"], "Lamp_%02d_Shade" % i, x, y, z + 4 - r["z"], 46, 46, 8, "steel", "Cylinder")
    deco(d["room"], "Lamp_%02d_Glow" % i, x, y, z - r["z"], 34, 34, 5, LAMP[d["color"]], "Cylinder")

# ---------------------------------------------------------------- studio
R = "Studio"
deco(R, "Rug", -120, 60, 0, 330, 260, 1.5, "redcloth")
box(R, "Cabinet", -410, -420, 0, 50, 110, 135, "steel")
for i in range(3):
    deco(R, "Cabinet_Handle_%d" % i, -383, -420, 25 + 42 * i, 4, 30, 4, "gold")
box(R, "TapeShelf_Body", -415, 250, 0, 34, 150, 200, "wood")
for i in range(4):
    for k in range(9):
        deco(R, "VHS_%d_%d" % (i, k), -396, 190 + 15 * k, 18 + 47 * i, 12, 4 + (k * i) % 4, 20, ("black", "steel", "red")[(k + i) % 3])
for i in range(6):
    deco(R, "SoundFoam_%d" % i, -330 + 62 * (i % 3), 576, 130 + 62 * (i // 3), 56, 6, 56, "black")
for i in range(3):
    deco(R, "CeilingPipe_%d" % i, -300 + 26 * i, 0, 290, 14, 1150, 14, ("steel", "red", "steel")[i])
for i in range(9):
    y, z = -120 + 120 * (i % 3), 40 + 58 * (i // 3)
    deco(R, "CRT_%d_Glass" % (i + 1), 364, y, z + 7, 3, 84, 38, "glow_screen")
    deco(R, "CRT_%d_Knob" % (i + 1), 364, y + 47, z + 12, 4, 5, 5, "gold")
deco(R, "Broadcast_Glass", 168, -85, 80, 2, 72, 40, "glow_screen")
deco(R, "Keyboard", 128, -30, 75, 18, 48, 3, "black")
deco(R, "PaperStack", 140, 45, 75, 28, 22, 4, "pearl")
deco(R, "Mug", 165, 25, 75, 9, 9, 11, "red", "Cylinder")
for i in range(4):
    deco(R, "FloorCable_%d" % i, 270, -90 + 55 * i, 0, 190, 4, 3, "black")
for i in range(5):
    deco(R, "SteelDoor_Bolt_%d" % i, -108, -564, 25 + 40 * i, 90, 4, 6, "trim")
deco(R, "SteelDoor_Wheel", -108, -560, 100, 34, 8, 34, "red")
sign(R, "Sign_OnAir", "ON AIR", "-y", 0, 247, 20, (255, 235, 230), 16)
sign(R, "Sign_Rooms", "RED ROOMS", "-x", 0, 250, 34, (150, 15, 10))

# ---------------------------------------------------------------- bathroom
R = "Bathroom"
box(R, "Toilet_Bowl", 120, 960, 0, 60, 42, 42, "pearl")
box(R, "Toilet_Tank", 144, 960, 42, 18, 46, 40, "pearl")
box(R, "Bath", -118, 760, 0, 74, 170, 55, "pearl")
deco(R, "Bath_Water", -118, 760, 55, 58, 150, 1, "wet")
deco(R, "Sink_Pipe", 135, 720, 0, 8, 8, 65, "steel", "Cylinder")
deco(R, "Tap", 145, 720, 85, 14, 5, 12, "steel")
for i in range(5):
    deco(R, "Mirror_Crack_%d" % i, 149, 700 + 9 * i, 132 + 11 * i, 1.5, 24, 1.5, "pearl", rot=(0, 0, 35 - 25 * i))
for i in range(5):
    deco(R, "Drain_Bar_%d" % i, -60, 868 + 16 * i, 4, 80, 5, 2, "steel")
deco(R, "WallPipe", -40, 1026, 200, 230, 10, 10, "steel")

# ---------------------------------------------------------------- vent
R = "Vent"
for i in range(9):
    deco(R, "Rib_%d_Top" % i, 610, -360 + 90 * i, 124, 280, 6, 6, "trim")
    deco(R, "Rib_%d_Floor" % i, 610, -360 + 90 * i, 0, 280, 6, 2, "trim")

# ---------------------------------------------------------------- stairs
R = "Stairs"
for side in (-1, 1):
    deco(R, "Rail_%s" % ("L" if side < 0 else "R"), 168 * side, -1200, F / 2 + 90, 6, 832, 6, "steel", rot=(0, 0, -32.7))
    for i in range(0, 25, 4):
        deco(R, "RailPost_%s%d" % ("L" if side < 0 else "R", i), 168 * side, -864 - 28 * i, 18 * (i + 1), 5, 5, 92, "steel", "Cylinder")
for i in range(25):
    deco(R, "StepEdge_%02d" % i, 0, -851.5 - 28 * i, 18 * (i + 1) - 2, 356, 3, 2.5, "hazard")
deco(R, "Prize_Handle", 170, -755, 100, 4, 6, 14, "gold")
deco(R, "Stair_Pipe", -172, -1200, 600, 14, 1160, 14, "red")
sign(R, "Sign_Prize", "PRIZE ROOM", "+x", -720, 232, 20, (240, 190, 60), 4)
sign(R, "Sign_Staff", "STAFF ONLY", "-y", 0, F + 240, 22, (230, 60, 50))

# ---------------------------------------------------------------- behind the curtain
R = "Backstage"
for i in range(4):
    deco(R, "Beam_%d" % i, -450 + 300 * i, -2200, 396, 24, 760, 24, "wood")
box(R, "CostumeRack_PostA", 60, -1880, 0, 6, 6, 180, "steel", "Cylinder")
box(R, "CostumeRack_PostB", 290, -1880, 0, 6, 6, 180, "steel", "Cylinder")
deco(R, "CostumeRack_Bar", 175, -1880, 178, 236, 5, 5, "steel")
for i in range(7):
    deco(R, "Costume_%d" % i, 85 + 30 * i, -1880, 60 + 8 * (i % 3), 20, 46, 112 - 8 * (i % 3), ("redcloth", "pink", "blue", "yellow")[i % 4])
box(R, "HeadShelf", -80, -2560, 0, 320, 44, 170, "wood")
for i in range(4):
    deco(R, "SpareHead_%d" % i, -195 + 76 * i, -2560, 170, 44, 44, 48, ("pearl", "cream", "red", "blue")[i], "Sphere")
    for e in (-1, 1):
        deco(R, "SpareHead_%d_Eye%d" % (i, e), -195 + 76 * i + 9 * e, -2539, 194, 8, 6, 8, "black", "Sphere")
box(R, "PowerPanel", 250, -1828, 120, 120, 14, 120, "steel")
for i in range(6):
    deco(R, "PowerSwitch_%d" % i, 210 + 16 * i, -1837, 175, 7, 5, 16, "lamp_red" if i % 3 == 0 else "black")
for i, (x, y, s, c) in enumerate([(-500, -2440, 60, "yellow"), (-440, -2490, 46, "blue"), (-520, -2520, 40, "pink"), (-498, -2440, 34, "red")]):
    z = 60 if i == 3 else 0
    box(R, "PrizeBox_%d" % i, x, y, z, s, s, s, c)
    deco(R, "PrizeBox_%d_RibbonA" % i, x, y, z, s + 2, 6, s + 1.5, "pearl")
    deco(R, "PrizeBox_%d_RibbonB" % i, x, y, z, 6, s + 2, s + 1.5, "pearl")
for i in range(5):
    deco(R, "PrizeDoor_Stripe_%d" % i, -553, -2250 + 25 * i, 5, 2, 11, 215, ("yellow", "blue")[i % 2])
deco(R, "PrizeDoor_Knob", -550, -2150, 105, 10, 10, 10, "gold", "Sphere")
for i in range(3):
    deco(R, "FloorCable_%d" % i, -80 + 140 * i, -2230, 0, 7, 560, 4, "black")
sign(R, "Sign_LuckyChild", "THE LUCKY CHILD", "-x", -2200, 285, 34, (255, 200, 60))
TEXTS.append(dict(room=R, name="Sign_Missing", text="MISSING", p=(-300, -1823, F + 243), yaw=-90, size=26, color=(220, 40, 30)))

# ---------------------------------------------------------------- stage
R = "Stage"
for i in range(37):
    deco(R, "CurtainFold_%02d" % i, -640 + 30 * i, -2648, 80, 22, 22, 400, "redcloth", "Cylinder")
for side, x0 in (("L", -640), ("R", 360)):
    for i in range(4):
        deco(R, "SideFold_%s%d" % (side, i), x0 + 26 * i, -3062, 80, 24, 24, 400, "redcloth", "Cylinder")
deco(R, "Valance", -100, -3066, 440, 1100, 26, 62, "redcloth")
deco(R, "Valance_Trim", -100, -3081, 434, 1100, 5, 9, "gold")
deco(R, "Platform_Trim", -100, -3082, 66, 1096, 5, 12, "gold")
for i in range(9):
    if not 130 < -560 + 115 * i < 370:
        deco(R, "Footlight_%d" % i, -560 + 115 * i, -3066, 80, 18, 12, 10, "lamp_warm")
for i in range(3):
    deco(R, "Truss_%d" % i, -100, -3420 + 60 * i, 470, 1200, 8, 8, "steel")
for i in range(5):
    deco(R, "TrussLamp_%d" % i, -500 + 200 * i, -3390, 432, 26, 34, 36, "black", "Cylinder")
for i in range(4):
    deco(R, "Beam_%d" % i, -100, -3560 - 170 * i, 492, 1360, 26, 28, "wood")
for i in range(4):
    x = (-300, -160, -40, 100)[i] * .5 - 50
    deco(R, "Plate_%d" % i, x, -2850, 156, 30, 30, 2.5, "pearl", "Cylinder")
    deco(R, "Cup_%d" % i, x + 22, -2835, 156, 9, 9, 13, "gold", "Cylinder")
deco(R, "TableCloth", -100, -2830, 128, 268, 108, 29, "redcloth")
for i, (n, x, y, h, c) in enumerate((("Father", -190, 0, 62, "red"), ("Mother", -115, 0, 56, "pink"), ("Child", -45, 0, 36, "blue"), ("Fourth", 0, 0, 40, "black"))):
    deco(R, "Picture_%s" % n, x + 5 * i, -2653, 318, 34, 3, h, c)
    deco(R, "Picture_%s_Face" % n, x + 5 * i, -2654, 318 + h, 24, 4, 26, "cream", "Sphere")
for i in range(4):
    for k in (-1, 1):
        deco(R, "WallPanel_%d%s" % (i, "A" if k < 0 else "B"), -778 if k < 0 else 578, -4080 + 130 * i if k < 0 else -4110 + 60 * i, 30, 4, 100 if k < 0 else 46, 120, "wood")
sign(R, "Sign_Show", "THE PERFECT FAMILY SHOW", "-x", -3400, 330, 52, (255, 200, 70))
sign(R, "Sign_Exit", "EXIT", "+x", -3750, 325, 26, (90, 255, 120))

# ---------------------------------------------------------------- tunnel
R = "Tunnel"
for i in range(13):
    y = -4060 + 420 * i
    if -3750 <= y <= -2850:
        deco(R, "Arch_%02d_Top" % i, 850, y, 372, 460, 34, 28, "steel")
        continue
    deco(R, "Arch_%02d_Top" % i, 850, y, 372, 460, 34, 28, "steel")
    deco(R, "Arch_%02d_Right" % i, 1068, y, 0, 24, 34, 372, "steel")
for k in (-1, 1):
    deco(R, "TunnelPipe_%d" % k, 1050, -1500, 300 + 22 * k, 16, 5340, 16, "red" if k > 0 else "steel")
deco(R, "Hazard_A", 895, -1500, 0, 9, 5340, 1, "hazard")
for i in range(6):
    deco(R, "Conveyor_Leg_%d" % i, 704, -1660 + 245 * i, 0, 8, 12, 78, "steel")
    deco(R, "Conveyor_Roller_%d" % i, 705, -1640 + 235 * i, 62, 6, 14, 14, "trim", "Cylinder")
deco(R, "Conveyor_Belt", 665, -1050, 80, 58, 1290, 1.5, "wet")
for i in range(5):
    y = -1600 + 260 * i
    for e in (-1, 1):
        deco(R, "HalfDoll_%d_Eye%d" % (i, e), 678, y + 6.5 * e, 149, 6, 6, 6, "black", "Sphere")
        if i % 2:
            deco(R, "HalfDoll_%d_Arm%d" % (i, e), 665, y + 26 * e, 95, 11, 11, 38, "trim", "Cylinder")
for i in range(6):
    box(R, "PartsBin_%d" % i, 1040, -900 + 105 * i, 0, 62, 88, 62, ("blue", "yellow", "red")[i % 3])
    for k in range(3):
        deco(R, "Part_%d_%d" % (i, k), 1028 + 12 * k, -920 + 105 * i + 18 * k, 52, 24, 24, 24, ("cream", "pearl", "pink")[k], "Sphere")
box(R, "ToyCrate_A", 1030, 700, 0, 90, 120, 90, "wood")
box(R, "ToyCrate_B", 1035, 820, 0, 80, 80, 60, "wood")
deco(R, "Grate_Bars", 710, 300, 6, 96, 96, 2, "steel")
TEXTS.append(dict(room=R, name="Sign_PF04", text="PF-04", p=(639, -1950, F + 185), yaw=0, size=26, color=(200, 30, 20)))
sign(R, "Sign_Line", "ASSEMBLY LINE", "-x", -1050, 300, 40, (240, 200, 70))
sign(R, "Sign_Workshop", "ENGINEER", "-x", 50, 235, 20, (240, 230, 200))
sign(R, "Sign_Maint", "MAINTENANCE", "-x", 850, 240, 20, (240, 200, 70))
sign(R, "Sign_Back", "BACKSTAGE", "-x", -2200, 285, 26, (240, 230, 200))

# ---------------------------------------------------------------- station and playground
R = "Station"
for i in range(4):
    x = 1350 + 230 * i
    for a in (-1, 1):
        for b in (-1, 1):
            deco(R, "Wheel_%d_%d%d" % (i, a, b), x + 62 * a, -3950 + 46 * b, 23, 40, 40, 10, "trim", "Cylinder", rot=(0, 0, 90))
    deco(R, "Car%d_Stripe" % i, x, -3950, 72, 203, 113, 7, "gold")
    if i:
        for a in (-1, 1):
            for b in (-1, 1):
                deco(R, "Car%d_Post%d%d" % (i, a, b), x + 92 * a, -3950 + 48 * b, 95, 5, 5, 95, "gold", "Cylinder")
        deco(R, "Car%d_Roof" % i, x, -3950, 190, 208, 122, 8, "redcloth")
    deco(R, "Coupling_%d" % i, x + 115, -3950, 40, 32, 10, 8, "steel")
deco(R, "Train_FaceEyeL", 1249, -3972, 68, 5, 18, 20, "pearl", "Sphere")
deco(R, "Train_FaceEyeR", 1249, -3928, 68, 5, 18, 20, "pearl", "Sphere")
deco(R, "Train_Headlight", 1248, -3950, 42, 6, 22, 22, "lamp_warm", "Sphere")
for i in range(12):
    deco(R, "StationSleeper_%02d" % i, 1200 + 108 * i, -3950, 0, 22, 120, 4, "wood")
deco(R, "Platform_Edge", 1750, -3820, 25, 1000, 12, 1.5, "hazard")
for i in range(6):
    box(R, "Queue_Post_%d" % i, 1600 + 110 * i, -3540, 0, 9, 9, 95, "gold", "Cylinder")
    if i < 5:
        deco(R, "Queue_Rope_%d" % i, 1655 + 110 * i, -3540, 80, 102, 4, 4, "redcloth")
for i in range(5):
    deco(R, "Gate_Bar_%d" % i, 2461, -3240 + 70 * i, 5, 8, 10, 290, "trim")
deco(R, "Gate_Chain", 2456, -3100, 130, 6, 210, 9, "gold")
deco(R, "Gate_Lock", 2453, -3100, 108, 9, 26, 30, "gold")
deco(R, "Booth_Window", 2298, -3500, 110, 4, 110, 70, "glow_window")
deco(R, "Booth_Roof", 2380, -3500, 230, 190, 190, 14, "yellow")
for i in range(3):
    box(R, "GiftShelf_%d" % i, 1290, -2330, 45 + 65 * i, 260, 28, 6, "wood")
    for k in range(6):
        deco(R, "Toy_%d_%d" % (i, k), 1185 + 42 * k, -2332, 51 + 65 * i, 22, 18, 26 + 5 * ((i + k) % 3), ("red", "blue", "yellow", "pink", "green")[(i * 2 + k) % 5], ("Cube", "Sphere", "Cylinder")[(i + k) % 3])
for i in range(3):
    deco(R, "Beam_%d" % i, 1800, -3750 + 480 * i, 490, 1360, 28, 30, "wood")
for i in range(7):
    box(R, "Slide_Step_%d" % i, 2150 + 72, -2480, 24 * i, 26, 80, 6, "yellow")
for e in (-1, 1):
    deco(R, "Slide_Side_%d" % e, 2150 + 42 * e, -2660, 92, 5, 300, 22, "red", rot=(0, 0, 36))
deco(R, "Slide_Roof", 2150, -2480, 300, 150, 150, 70, "red", "Cone")
for a in (-1, 1):
    for b in (-1, 1):
        deco(R, "Slide_Post_%d%d" % (a, b), 2150 + 54 * a, -2480 + 54 * b, 190, 8, 8, 112, "yellow", "Cylinder")
sign(R, "Sign_Station", "PERFECT FAMILY TOYS", "+x", -3100, 370, 60, (255, 205, 80))
sign(R, "Sign_Tour", "FACTORY TOUR", "-y", 1800, 330, 60, (255, 90, 70))
sign(R, "Sign_Play", "PLAYGROUND", "+y", 1900, 330, 48, (120, 200, 255))

# ---------------------------------------------------------------- maintenance
R = "Maintenance"
for i in range(5):
    deco(R, "VPipe_%d" % i, -366, 560 + 55 * i, 0, 18 + 4 * (i % 2), 18 + 4 * (i % 2), 340, ("steel", "red", "steel", "trim", "steel")[i], "Cylinder")
    deco(R, "Valve_%d" % i, -350, 560 + 55 * i, 105 + 25 * (i % 3), 6, 28, 28, "red", "Sphere")
for i in range(6):
    deco(R, "BigDrain_Bar_%d" % i, -60, 840 + 24 * i, 5, 132, 6, 3, "steel")
for n, x, y, sx, sy in (("N", -60, 990, 190, 12), ("S", -60, 810, 190, 12), ("E", 35, 900, 12, 190), ("W", -155, 900, 12, 190)):
    deco(R, "DrainHazard_" + n, x, y, 0, sx, sy, 1, "hazard")
box(R, "ToolBench", 430, 1140, 0, 220, 70, 88, "wood")
for i in range(5):
    deco(R, "Tool_%d" % i, 350 + 38 * i, 1140, 88, 10, 38, 5, ("steel", "red")[i % 2])
box(R, "Bucket", 330, 620, 0, 34, 34, 36, "yellow", "Cylinder")
deco(R, "Mop", 352, 612, 0, 4, 4, 160, "wood", "Cylinder")
deco(R, "Boiler_Door", -262, 990, 60, 50, 10, 45, "red")
deco(R, "Boiler_Glow", -262, 984, 74, 30, 4, 12, "lamp_red")
for i in range(3):
    deco(R, "Fuse_%d" % i, 225 + 24 * i, 534, 165, 10, 5, 26, "lamp_red" if i == 1 else "black")
sign(R, "Sign_Danger", "DANGER  HIGH VOLTAGE", "-y", 250, 268, 16, (240, 60, 40))

# ---------------------------------------------------------------- workshop
R = "Workshop"
for i in range(8):
    deco(R, "HangingTool_%d" % i, -370 + 60 * i, 476, 150 + 8 * (i % 3), 8, 6, 45, ("steel", "wood")[i % 2])
deco(R, "Blueprint_A", -190, 440, 90, 110, 62, 1, "blue")
deco(R, "Blueprint_B", -60, 445, 90, 80, 55, 1.6, "pearl")
deco(R, "BenchSpring", 45, 440, 90, 34, 34, 28, "gold", "Cylinder")
deco(R, "WindingKey_Stem", -290, 440, 90, 8, 40, 8, "pearl")
deco(R, "WindingKey_Wing", -290, 412, 90, 44, 14, 10, "pearl")
for i in range(4):
    deco(R, "Shelf_Board_%d" % i, -546, 100, 30 + 55 * i, 6, 400, 5, "trim")
    for k in range(5):
        deco(R, "ShelfPart_%d_%d" % (i, k), -544, -50 + 72 * k, 35 + 55 * i, 24, 26, 26, ("cream", "pearl", "gold", "red")[(i + k) % 4], ("Sphere", "Cylinder")[(i + k) % 2])
deco(R, "PF04_Head", -350, -150, 196, 30, 30, 34, "steel", "Sphere")
for e in (-1, 1):
    deco(R, "PF04_Arm_%d" % e, -350 + 38 * e, -150, 80, 12, 12, 100, "steel", "Cylinder")
deco(R, "PF04_Chest", -350, -128, 110, 34, 8, 34, "gold", "Sphere")
box(R, "Stool", -120, 340, 0, 38, 38, 50, "wood", "Cylinder")
for i in range(3):
    deco(R, "Beam_%d" % i, -350 + 350 * i, 50, 318, 22, 860, 22, "wood")
sign(R, "Sign_Warning", "DO NOT WIND WITH SOMEONE INSIDE", "+y", 100, 180, 8.5, (20, 10, 5), 8)
