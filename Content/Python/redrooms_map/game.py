"""The rules of the game, with no engine in them.

Each frame the engine says where the player's feet are; step() answers with what to do:
  ["move", id, x, y, z, yaw]   put a moving thing there        ["gone", id]          it was taken
  ["tp", x, y, z, yaw]         put the player there            ["end"]               the game is won
  ["hud", english, arabic]     the line that stays on screen   ["flash", en, ar]     a line shown for a moment
  ["move", lift, ...]          lifts go to the floor you are on, and carry you when you stand on them
  ["viewers", count]           the stream never stopped        ["chat", en, ar]      what the viewers write
The same file runs inside Unreal (redrooms_play.py) and inside the browser page."""
import math

STAND, CROUCH = 172, 80
# night 5 is still a broadcast: the viewers enjoy every death
CHAT = {"dead": [("LOL", "ههههه"), ("again again", "مرة ثانية"), ("clip that", "قصّوا المقطع"), ("he believed the arrow", "صدّق السهم"), ("+100 tip", "بقشيش +100")],
        "task": [("he found it", "لقاها"), ("too easy, close a door", "سهلة، سكّروا باب"), ("dont let him out", "لا تخلّونه يطلع")],
        "run": [("RUN", "اركض"), ("its right behind you", "وراك بالضبط"), ("wrong way wrong way", "غلط غلط"), ("go left. trust me", "رح يسار. صدقني")],
        "idle": [("where is he going", "وين رايح"), ("is he lost", "ضايع؟"), ("release the mother", "طلّعوا الأم"), ("5 nights and still alive", "5 ليالي ولسا حي")]}


class Game:
    def __init__(self, L, god=False):
        self.L, self.P, self.god = L, L.PLAY, god
        P = self.P
        self.rooms = [(n, r["x0"], r["y0"], r["x1"], r["y1"], r["z"] - 30, r["z"] + r["h"]) for n, r in L.ROOMS.items()]
        self.need = {m["id"]: m["n"] for m in P.MISSIONS}
        self.locks = {v["id"]: v for v in P.LOCKS.values()}
        self.lines = {}
        for c in P.CHASES:
            segs, s = [], 0.0
            for a, b in zip(c["pts"], c["pts"][1:]):
                n = math.hypot(b[0] - a[0], b[1] - a[1])
                segs.append((a[0], a[1], b[0], b[1], n, s, a[2]))
                s += n
            self.lines[c["id"]] = segs
        self.hash = None
        self.reset()

    def reset(self):
        self.t, self.cp, self.at, self.last = 0.0, self.P.START, None, None
        self.have, self.done, self.opening, self.far = set(), set(), {}, -1
        self.chase = {c["id"]: dict(on=False, s=0.0, wait=0.0) for c in self.P.CHASES}
        self.hud, self.over, self.armed, self.deaths = None, False, False, 0
        self.seen, self.said, self.talk = None, 0, 5.0
        self.lift = {v["id"]: dict(z=v["lo"], goal=v["lo"], ride=False, wait=0.0) for v in self.P.LIFTS}

    def say(self, out, kind):
        self.said += 1
        out.append(["chat"] + list(CHAT[kind][self.said % len(CHAT[kind])]))

    # ---------------------------------------------------------------- where things are
    def room(self, x, y, z):
        r = self.last
        if r and r[1] <= x < r[3] and r[2] <= y < r[4] and r[5] <= z < r[6]:
            return r[0]
        for r in self.rooms:
            if r[1] <= x < r[3] and r[2] <= y < r[4] and r[5] <= z < r[6]:
                self.last = r
                return r[0]
        return ""

    def along(self, ident, x, y):
        """How far along a chase line the point is (the nearest place on it)."""
        best, out = 1e18, 0.0
        for ax, ay, bx, by, n, s, _ in self.lines[ident]:
            u = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / (n * n))) if n else 0.0
            d = (ax + (bx - ax) * u - x) ** 2 + (ay + (by - ay) * u - y) ** 2
            if d < best:
                best, out = d, s + n * u
        return out

    def spot(self, ident, s):
        segs = self.lines[ident]
        for ax, ay, bx, by, n, s0, kind in segs:
            if s <= s0 + n or (ax, ay, bx, by, n, s0, kind) == segs[-1]:
                u = max(0.0, min(1.0, (s - s0) / n)) if n else 0.0
                return ax + (bx - ax) * u, ay + (by - ay) * u, math.degrees(math.atan2(by - ay, bx - ax)), kind

    def low(self, x, y, z):
        """True where the player has to be on hands and knees: a vent, or under a half-open shutter."""
        if self.hash is None:
            self.hash = {}
            for p in self.L.PIECES:
                if p["solid"] and not p.get("dyn"):
                    a = (p["c"][0] - p["s"][0] / 2, p["c"][1] - p["s"][1] / 2, p["c"][2] - p["s"][2] / 2, p["c"][0] + p["s"][0] / 2, p["c"][1] + p["s"][1] / 2)
                    for i in range(int(a[0] // 400), int(a[3] // 400) + 1):
                        for j in range(int(a[1] // 400), int(a[4] // 400) + 1):
                            self.hash.setdefault((i, j), []).append(a)
        r = self.room(x, y, z + 40)
        if r and self.L.ROOMS[r]["h"] < STAND + 4:
            return True
        return any(a[0] < x + 40 and a[3] > x - 40 and a[1] < y + 40 and a[4] > y - 40 and z + CROUCH + 5 < a[2] < z + STAND + 6 for a in self.hash.get((int(x // 400), int(y // 400)), ()))

    # ---------------------------------------------------------------- one frame
    def step(self, dt, x, y, z, low=False):
        out, P = [], self.P
        if self.over:
            return out
        self.t += dt
        t, top = self.t, z + (CROUCH if low else STAND)
        rm = self.room(x, y, z + 40)
        if rm != self.at:
            self.at = rm
            if rm in P.CHECK:
                self.cp = P.CHECK[rm]
            self.far = max(self.far, P.INDEX.get(rm, -1))
        dead = None
        for it in P.ITEMS:
            if it["id"] in self.have:
                continue
            px, py, pz = it["p"]
            if abs(px - x) > 2500 or abs(py - y) > 2500:
                continue
            if (px - x) ** 2 + (py - y) ** 2 < 110 ** 2 and abs(pz - z) < 150:
                self.take(it, out)
            elif not it["keep"]:
                out.append(["move", it["id"], px, py, pz + 95 + 8 * math.sin(t * 3 + px), (t * 90) % 360])
        for ident in list(self.opening):
            k = self.locks[ident]
            self.opening[ident] = u = min(self.opening[ident] + dt / 1.5, 1.0)
            out.append(["move", ident, k["p"][0], k["p"][1], k["p"][2] + k["h"] * u, 0])
            if u >= 1:
                del self.opening[ident]
        for v in P.LIFTS:
            if abs(v["x0"] - x) > 4000 or abs(v["y0"] - y) > 4000:
                continue
            st = self.lift[v["id"]]
            on = v["x0"] < x < v["x1"] and v["y0"] < y < v["y1"] and st["z"] - 20 <= z < st["z"] + 100
            if on and not st["ride"]:       # stepping on sends it to its other floor
                st.update(ride=True, wait=.7, goal=v["hi"] if st["z"] < (v["lo"] + v["hi"]) / 2 else v["lo"])
            elif not on:                    # empty, it comes to the floor you stand on
                st.update(ride=False, goal=v["lo"] if abs(z + 12 - v["lo"]) < abs(z + 12 - v["hi"]) else v["hi"])
            if st["wait"] > 0:
                st["wait"] -= dt
            elif st["z"] != st["goal"]:
                st["z"] = min(st["z"] + 160 * dt, st["goal"]) if st["goal"] > st["z"] else max(st["z"] - 160 * dt, st["goal"])
            out.append(["move", v["id"], v["p"][0], v["p"][1], v["p"][2] + st["z"] - v["lo"], 0])
        for c in P.CRUSH:
            if abs(c["x0"] - x) > 4000 or abs(c["y0"] - y) > 4000:
                continue
            u = (t + c["phase"]) % 2.6
            b = 250 if u < .9 else 250 * (1 - (u - .9) / .25) if u < 1.15 else 0 if u < 1.6 else 250 * (u - 1.6)
            px, py, _ = P.DYN[c["dyn"]]
            out.append(["move", c["dyn"], px, py, c["z"] + b, 0])
            if c["x0"] - 20 < x < c["x1"] + 20 and c["y0"] - 20 < y < c["y1"] + 20 and c["z"] - 30 < z and top > c["z"] + b:
                dead = "crushed"
        for l in P.LASER:
            if abs(l["x"] - x) > 3000 or abs(l["y"] - y) > 3000:
                continue
            off = l["amp"] * math.sin(t * 6.2832 / l["period"]) if l["amp"] else 0.0
            if l["dyn"]:
                px, py, pz = P.DYN[l["dyn"]]
                out.append(["move", l["dyn"], px + l["d"][0] * off, py + l["d"][1] * off, pz, 0])
            a = (x - l["x"]) * l["d"][0] + (y - l["y"]) * l["d"][1] - off
            if abs(a) < 14 and abs((x - l["x"]) * l["d"][1] - (y - l["y"]) * l["d"][0]) < 170 and z < l["z"] < top:
                dead = "laser"
        for zn in P.ZONES:
            if zn["x0"] < x < zn["x1"] and zn["y0"] < y < zn["y1"] and zn["z"] - 30 < z < zn["z"] + zn["top"]:
                dead = zn["why"]
        for zn in P.DEAD:
            if zn["x0"] < x < zn["x1"] and zn["y0"] < y < zn["y1"] and zn["z"] - 30 < z < zn["z"] + 300:
                dead = "bitten"
        for c in P.CHASES:
            st = self.chase[c["id"]]
            if not rm.startswith(c["prefix"]):
                if st["on"]:
                    st["on"] = False
                    out.append(["move", c["id"], c["pts"][0][0], c["pts"][0][1], c["z"] - 5000, 0])
                continue
            sp = self.along(c["id"], x, y)
            if not st["on"]:
                if sp < 900:
                    continue
                st.update(on=True, s=max(sp - 1700, 0.0), wait=0.0)
            px, py, yaw, kind = self.spot(c["id"], st["s"])
            if st["wait"] > 0:
                st["wait"] -= dt
            else:
                st["s"] = max(st["s"] + (215 if kind == "Vent" else 430) * dt, sp - 2600)
            out.append(["move", c["id"], px, py, c["z"], yaw])
            if st["s"] >= sp - 130:
                dead = "caught"
        if self.armed and P.END["x0"] < x < P.END["x1"] and P.END["y0"] < y < P.END["y1"] and abs(z - P.END["z"]) < 100:
            self.over = True
            out += [["flash"] + list(P.TEXT["end"]), ["hud"] + list(P.TEXT["end"]), ["end"]]
            return out
        if dead and not self.god:
            self.deaths += 1
            out += [["tp"] + list(self.cp), ["flash"] + list(P.TEXT[dead])]
            self.say(out, "dead")
            self.at = None
            for c in P.CHASES:
                st = self.chase[c["id"]]
                if st["on"]:
                    st.update(s=max(self.along(c["id"], self.cp[0], self.cp[1]) - 1500, 0.0), wait=2.5)
        self.talk -= dt
        if self.talk <= 0:
            self.talk = 7.0 + self.said % 5
            self.say(out, "run" if rm.startswith("Esc") else "idle")
        seen = 4100 + 370 * self.deaths + 510 * len(self.done) + 9 * (int(t) % 7)
        if seen != self.seen:
            self.seen = seen
            out.append(["viewers", seen])
        hud = self.mission(rm)
        if hud != self.hud:
            self.hud = hud
            out.append(["hud"] + list(hud))
        return out

    def take(self, it, out):
        P, m = self.P, it["m"]
        self.have.add(it["id"])
        got = sum(1 for i in P.ITEMS if i["m"] == m and i["id"] in self.have)
        if it["keep"]:
            out.append(["move", it["id"], it["p"][0], it["p"][1], it["p"][2] - 30, 0])
        else:
            out.append(["gone", it["id"]])
        if got < self.need[m]:
            out.append(["flash", "%d / %d" % (got, self.need[m]), "%d من %d" % (got, self.need[m])])
            return
        self.done.add(m)
        self.say(out, "task")
        if m in P.LOCKS:
            self.opening[P.LOCKS[m]["id"]] = 0.0
            out.append(["flash"] + list(P.TEXT["open"]))
        if m == P.MISSIONS[-1]["id"]:
            self.armed = True

    def mission(self, rm):
        P = self.P
        if rm.startswith("Esc") and "Room" not in rm:
            return P.TEXT["run"]
        here, pick = P.INDEX.get(rm, self.far), None
        for m in P.MISSIONS:        # the newest unfinished mission at or before the place you are in
            if m["id"] not in self.done and P.INDEX.get(m["room"], 1e9) <= min(here, self.far):
                pick = m
        if pick:
            got = sum(1 for i in P.ITEMS if i["m"] == pick["id"] and i["id"] in self.have)
            return ("%s  %d/%d" % (pick["en"], got, pick["n"]), "%s  %d/%d" % (pick["ar"], got, pick["n"]))
        return P.TEXT["path"]
