"""Checks the rules of the game without any engine.  python3 Tools/game_check.py"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Content", "Python"))
from redrooms_map import game as G, layout as L  # noqa: E402

P, bad = L.PLAY, []


def check(ok, text):
    print("ok   " if ok else "FAIL ", text)
    if not ok:
        bad.append(text)


def said(out, what):
    return [c for c in out if c[0] == what]


def fresh(x, y, z):
    g = G.Game(L)
    g.step(.016, x, y, z)
    return g


# floors you may not touch
for zn in P.ZONES:
    x, y = (zn["x0"] + zn["x1"]) / 2, (zn["y0"] + zn["y1"]) / 2
    g = fresh(x, y, zn["z"] + zn["top"] + 25)
    alive = not said(g.step(.016, x, y, zn["z"] + zn["top"] + 25), "tp")
    killed = said(g.step(.016, x, y, zn["z"]), "tp")
    check(alive and killed, "a pool kills on its floor and not above it (%s)" % zn["why"])
    break
# lasers: the low one is jumped, the high one is ducked
for l in P.LASER[:2]:
    h = l["z"] - L.ROOMS[G.Game(L).room(l["x"], l["y"], l["z"])]["z"]
    g = fresh(l["x"] - 300 * l["d"][0], l["y"] - 300 * l["d"][1], l["z"] - h)
    stand = said(g.step(.016, l["x"], l["y"], l["z"] - h), "tp")
    g = fresh(l["x"] - 300 * l["d"][0], l["y"] - 300 * l["d"][1], l["z"] - h)
    dodge = said(g.step(.016, l["x"], l["y"], l["z"] - h + (40 if h < 60 else 0), low=h > 60), "tp")
    check(stand and not dodge, "a %s beam kills standing and spares a %s" % ("low" if h < 60 else "high", "jump" if h < 60 else "crouch"))
# crushers: death under a head that is down, a gap wide enough to run through
c = P.CRUSH[0]
x, y = (c["x0"] + c["x1"]) / 2, (c["y0"] + c["y1"]) / 2
g, deaths, safe, best = fresh(x - 600, y - 600, c["z"]), 0, 0.0, 0.0
for i in range(int(2.6 / .02)):
    if said(g.step(.02, x, y, c["z"]), "tp"):
        deaths, safe = deaths + 1, 0.0
        g.step(.02, x - 600, y - 600, c["z"])
    else:
        safe += .02
        best = max(best, safe)
check(deaths and best > .7, "a crusher kills when down and leaves %.1f s to pass" % best)
# every dead end bites
ok = True
for d in P.DEAD:
    g = fresh((d["x0"] + d["x1"]) / 2, (d["y0"] + d["y1"]) / 2, d["z"])
    g.chase = {k: dict(on=False, s=0, wait=99) for k in g.chase}
    ok &= bool(said(g.step(.016, (d["x0"] + d["x1"]) / 2, (d["y0"] + d["y1"]) / 2, d["z"]), "tp"))
check(ok and len(P.DEAD) >= 8, "all %d dead ends kill" % len(P.DEAD))


# the chase: a runner who takes the right turns gets away, one who walks into a dead end does not
def flee(c, speed_hall, speed_vent, detour=None):
    g, line, s, t = G.Game(L), None, 0.0, 0.0
    segs = g.lines[c["id"]]
    total = segs[-1][5] + segs[-1][4]
    wait = 0.0
    while s < total - 50 and t < 400:
        x, y, _, kind = g.spot(c["id"], s)
        out = g.step(.05, x, y, c["z"], kind == "Vent")
        t += .05
        if said(out, "tp"):
            return False, s
        if detour and abs(s - detour) < 20 and wait < 5.0:
            wait += .05        # the time lost going into a dead end and back
            continue
        s += (speed_vent if kind == "Vent" else speed_hall) * .05
    return True, s


for c in P.CHASES:
    away, s = flee(c, 600, 240)
    check(away, "%s: a runner at 6 m/s (2.4 m/s in vents) is never caught" % c["id"])
    slow, s = flee(c, 300, 150)
    check(not slow, "%s: a dawdler is caught after %.0f m" % (c["id"], s / 100))
    lost, s = flee(c, 600, 240, detour=3000)
    check(not lost, "%s: five seconds lost in a dead end means caught" % c["id"])

# lifts: they come to your floor, carry you to the other one, and work both ways
def ride(v, g, z, t=0.0):
    x, y = (v["x0"] + v["x1"]) / 2, (v["y0"] + v["y1"]) / 2
    while t < 30:
        st = g.lift[v["id"]]
        g.step(.05, x, y, z)
        t += .05
        z = st["z"] if st["ride"] else z
        if st["ride"] and st["z"] == st["goal"] and st["wait"] <= 0:
            return z, t
    return z, t


ok, slow = True, 0.0
for v in P.LIFTS:
    g = G.Game(L, god=True)
    x, y = (v["x0"] + v["x1"]) / 2, (v["y0"] + v["y1"]) / 2
    for _ in range(200):                # standing beside it on the upper floor calls it up
        g.step(.05, x + 400, y + 400, v["hi"] - 12)
    called = g.lift[v["id"]]["z"] == v["hi"]
    z, t = ride(v, g, v["hi"])          # ride down
    down = z == v["lo"]
    for _ in range(10):
        g.step(.05, x + 400, y + 400, v["lo"] - 12)
    z, t = ride(v, g, v["lo"])          # and up again
    ok, slow = ok and called and down and z == v["hi"], max(slow, t)
check(ok and len(P.LIFTS) == 8, "%d lifts are called to your floor and carry you both ways (the longest ride takes %.0f s)" % (len(P.LIFTS), slow))
heights = sorted({round(v["hi"] - L.F - 12) for v in P.LIFTS})
check(heights == [P.STOREY, 2 * P.STOREY], "floor 2 is %d cm up and floor 3 is %d cm up" % tuple(heights))
# missions: taking every item opens its door, in order, and the lift ends the game
g = G.Game(L, god=True)
opened, order = [], []
for m in P.MISSIONS:
    for it in [i for i in P.ITEMS if i["m"] == m["id"]]:
        out = g.step(.016, it["p"][0], it["p"][1], it["p"][2])
    for _ in range(120):
        out += g.step(.016, it["p"][0], it["p"][1], it["p"][2])
    order.append(m["id"] in g.done)
    if m["id"] in P.LOCKS:
        k = P.LOCKS[m["id"]]
        opened.append(any(c[0] == "move" and c[1] == k["id"] and c[4] >= k["p"][2] + k["h"] - 1 for c in out))
check(all(order) and all(opened) and len(opened) == 7, "8 missions complete and 7 doors rise")
out = g.step(.016, (P.END["x0"] + P.END["x1"]) / 2, (P.END["y0"] + P.END["y1"]) / 2, P.END["z"])
check(bool(said(out, "end")), "the lift ends the game")
g = G.Game(L)
check(not said(g.step(.016, (P.END["x0"] + P.END["x1"]) / 2, (P.END["y0"] + P.END["y1"]) / 2, P.END["z"]), "end"), "the lift does nothing before its lever is pulled")
# dying sends you back to the last checkpoint
zn = P.ZONES[0]
g = G.Game(L)
g.step(.016, *P.CHECK["Avenue"][:3])
out = g.step(.016, (zn["x0"] + zn["x1"]) / 2, (zn["y0"] + zn["y1"]) / 2, zn["z"])
rm = g.room((zn["x0"] + zn["x1"]) / 2, (zn["y0"] + zn["y1"]) / 2, zn["z"] + 40)
check(said(out, "tp") and tuple(said(out, "tp")[0][1:]) == tuple(P.CHECK[rm]), "death returns you to the door of %s" % rm)
# crouching is asked for in vents and under half-open shutters only
v = L.ROOMS["Esc1_03_Vent"]
check(g.low((v["x0"] + v["x1"]) / 2, (v["y0"] + v["y1"]) / 2, 0) and not g.low(4500, -4000, L.F), "vents ask for a crouch, the lobby does not")
print("ALL PASSED" if not bad else "%d FAILED" % len(bad))
sys.exit(bool(bad))
