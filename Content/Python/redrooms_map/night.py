"""Nights 1 to 4: the player sits at the desk and broadcasts on the site. No engine in here.

Each frame the engine says what the player is doing; step() answers with what to show:
  ["doll", name, x, y, z, yaw]     put the doll there            ["clock", "12 AM"]
  ["power", percent]                ["viewers", count]            ["chat", english, arabic]
  ["cue", side, on]                 a doll is at "left" / "up" / "right"
  ["hud", english, arabic]          the line that stays           ["flash", english, arabic]
  ["scare", name, x, y, z, yaw, english, arabic]                  the night is lost
  ["win"]                           it is 6 AM
  ["poll", english, arabic, open]   the viewers are voting        ["signal", on]   the cameras went off / came back

The three rules. The father comes to the door on the left: do not move. The mother comes to the
window above the screens: hide from the camera. The child comes from the bathroom on the right:
close your eyes. Hiding or shutting your eyes with nobody there loses viewers, and at zero
viewers the site cuts the stream.

From night 2 the viewers vote on what happens to you: cameras off, dolls that hurry, or less
power. Keep many of them watching and they vote you a gift instead."""
import time

SIDE = {"Father": "left", "Mother": "up", "Child": "right"}
RULE = {"Father": "still", "Mother": "hide", "Child": "eyes"}
HOUR = 45.0     # seconds of play for one hour of the night
NIGHTS = {1: dict(dolls=("Father", "Child"), every=(12, 18), grace=6.0, hint=True, polls=None),
          2: dict(dolls=("Father", "Mother", "Child"), every=(10, 15), grace=5.0, hint=True, polls=(55, 75)),
          3: dict(dolls=("Father", "Mother", "Child"), every=(8, 12), grace=4.2, hint=False, polls=(45, 60)),
          4: dict(dolls=("Father", "Mother", "Child"), every=(6, 9.5), grace=3.5, hint=False, polls=(35, 50))}
VOTE = 8.0      # seconds a poll stays open
SPELL = 20.0    # seconds the cameras stay off, or the dolls hurry
LOVED = 75      # with this much of the crowd watching, they vote a gift
HOLD = 4.0      # how long the rule must be kept once the grace is over
TEXT = {"Father": ("LEFT. DO NOT MOVE.", "يسار. اثبت ولا تتحرك."), "Mother": ("ABOVE. HIDE FROM THE CAMERA.", "فوق. اختبي من الكاميرا."),
        "Child": ("RIGHT. CLOSE YOUR EYES.", "يمين. غمّض عيونك."),
        "left": ("LEFT", "يسار"), "up": ("ABOVE", "فوق"), "right": ("RIGHT", "يمين"),
        "gone": ("IT LEFT", "راح"), "dark": ("POWER OUT", "طفت الكهرب"), "cut": ("THE SITE CUT YOUR STREAM", "الموقع قطع بثك"),
        "poll": ("POLL: WHAT DO WE DO TO HIM?", "تصويت: وش نسوي فيه؟"), "blind": ("VOTED: CAMERAS OFF", "صوّتوا: طفّوا كاميراته"),
        "rush": ("VOTED: LET THEM RUN", "صوّتوا: خلّوهم يركضون"), "drain": ("VOTED: CUT HIS POWER", "صوّتوا: اقطعوا كهربه"),
        "gift": ("VOTED: A GIFT. POWER +15", "صوّتوا: هدية. كهرب +15"),
        "caught": ("IT GOT YOU", "مسكك"), "win": ("6 AM", "الساعة 6 الصبح"), "bored": ("VIEWERS ARE LEAVING", "المشاهدين يطلعون")}
CHAT = {"move": [("it moved", "تحرك"), ("did you see that", "شفتوه؟"), ("check the cameras", "شيّك الكاميرات"), ("closer", "قرّب")],
        "here": [("behind you", "وراك"), ("dont breathe", "لا تتنفس"), ("this is it", "الحين"), ("do it do it", "سوّها سوّها")],
        "gone": [("boring", "ممل"), ("lucky", "محظوظ"), ("next time", "المرة الجاية"), ("+50 tip", "بقشيش +50")],
        "idle": [("is this live", "هذا مباشر؟"), ("show the stage", "ورّنا المسرح"), ("first", "أول"), ("where is the mother", "وين الأم")],
        "poll": [("vote vote vote", "صوّتوا صوّتوا"), ("cameras off!!", "طفّوا الكاميرات!!"), ("make them run", "خلّوهم يركضون"), ("be nice to him", "ارحموه")],
        "bored": [("why is he hiding", "ليش متخبي"), ("open your eyes", "افتح عيونك"), ("leaving", "طالع من البث")]}
NAMES = {"Father": ("THE FATHER", "الأب"), "Mother": ("THE MOTHER", "الأم"), "Child": ("THE CHILD", "الطفل")}
FACE = (88, 0, 0, 180)     # where the doll that caught you stands: between the chair and the desk


class Rng:
    """A tiny random source, so the browser copy of these rules gives the very same night for the same seed."""
    def __init__(self, seed=None):
        self.s = (int(time.time() * 1000) if seed is None else int(seed)) % 2147483646 + 1

    def next(self):
        self.s = self.s * 48271 % 2147483647
        return self.s / 2147483647

    def uniform(self, a, b):
        return a + (b - a) * self.next()

    def choice(self, seq):
        return seq[int(self.next() * len(seq))]


class Night:
    def __init__(self, L, night=1, seed=None):
        self.L, self.n, self.cfg = L, night, NIGHTS[night]
        self.rng = Rng(seed)
        self.t, self.power, self.crowd, self.needless, self.over = 0.0, 100.0, 50.0, 0.0, ""
        self.dolls = {d: dict(step=0, timer=self.wait() + 5, here=False, t=0.0) for d in self.cfg["dolls"]}
        self.sent, self.chat_in, self.visits = {}, 6.0, 0
        self.poll_in = self.rng.uniform(*self.cfg["polls"]) if self.cfg["polls"] else None
        self.voting, self.blind, self.rush, self.votes = 0.0, 0.0, 0.0, []

    def wait(self):
        lo, hi = self.cfg["every"]
        return self.rng.uniform(lo, hi) * (.6 if self.power <= 0 else 1)

    def place(self, doll, step=None):
        name, p, yaw = self.L.DOLLS[doll][self.dolls[doll]["step"] if step is None else step]
        if name == "WINDOW":        # she leans into the opening over the screens: only her head shows
            p = (466, p[1], 84)
        return name, p[0], p[1], p[2], yaw

    def say(self, out, kind):
        out.append(["chat"] + list(self.rng.choice(CHAT[kind])))

    def step(self, dt, moved=False, monitor=False, cam=-1, hide=False, eyes=False):
        out = []
        if self.over:
            return out
        first, self.t = self.t == 0.0, self.t + dt
        if first:
            for d in self.L.DOLLS:      # the ones that do not play tonight stay on the stage
                out.append(["doll", d] + list(self.place(d, 0) if d not in self.dolls else self.place(d))[1:])
        hour = int(self.t // HOUR)
        if hour >= 6:
            self.over = "won"
            return out + [["clock", "6 AM"], ["flash"] + list(TEXT["win"]), ["win"]]
        # power: the screens eat it
        if self.power > 0:
            self.power -= dt * (.55 if monitor else .1)
            if self.power <= 0:
                self.power = 0.0
                out.append(["flash"] + list(TEXT["dark"]))
        # the viewers vote
        if self.blind > 0:
            self.blind -= dt
            if self.blind <= 0:
                out.append(["signal", True])
        self.rush = max(0.0, self.rush - dt)
        if self.voting > 0:
            self.voting -= dt
            if self.voting <= 0:
                kind = "gift" if self.crowd >= LOVED else self.rng.choice(("blind", "rush", "drain"))
                self.votes.append(kind)
                self.poll_in = self.rng.uniform(*self.cfg["polls"])
                if kind == "blind":
                    self.blind = SPELL
                    out.append(["signal", False])
                elif kind == "rush":
                    self.rush = SPELL
                elif kind == "drain":
                    self.power = max(1.0, self.power - 12) if self.power > 0 else 0.0
                else:       # a gift costs their goodwill: the next vote is theirs again
                    self.power, self.crowd = min(100.0, self.power + 15), self.crowd - 35
                out += [["poll", "", "", False], ["flash"] + list(TEXT[kind])]
        elif self.poll_in is not None and hour < 5:
            self.poll_in -= dt
            if self.poll_in <= 0:
                self.voting = VOTE
                out.append(["poll"] + list(TEXT["poll"]) + [True])
                self.say(out, "poll")
        monitor = monitor and self.power > 0 and self.blind <= 0
        watched = self.L.CAMERAS[cam]["name"] if monitor and 0 <= cam < len(self.L.CAMERAS) else ""
        busy = any(s["here"] for s in self.dolls.values())
        doing = dict(still=not moved, hide=hide, eyes=eyes)
        for d, s in self.dolls.items():
            if s["here"]:
                s["t"] += dt
                if s["t"] >= self.cfg["grace"] and not doing[RULE[d]]:
                    return out + self.lose(d, "caught")
                if s["t"] >= self.cfg["grace"] + HOLD:
                    s.update(here=False, step=self.rng.choice((0, 1)), timer=self.wait())
                    self.crowd, self.visits = min(100.0, self.crowd + 12), self.visits + 1
                    out += [["doll", d] + list(self.place(d))[1:], ["cue", SIDE[d], False], ["flash"] + list(TEXT["gone"])]
                    self.say(out, "gone")
                continue
            if self.place(d)[0] == watched:
                continue                    # it does not move while you look at it
            s["timer"] -= dt * (2 if self.rush > 0 else 1)
            if s["timer"] > 0:
                continue
            if s["step"] == 2 and busy:     # one visitor at a time
                s["timer"] = 2.0
                continue
            s["step"] += 1
            s["timer"] = self.wait()
            out.append(["doll", d] + list(self.place(d))[1:])
            if s["step"] == 3:
                s.update(here=True, t=0.0)
                busy = True
                out.append(["cue", SIDE[d], True])
                self.say(out, "here")
            else:
                self.say(out, "move")
        # the viewers came to watch you: hide or shut your eyes for nothing and they leave
        here = {RULE[d] for d, s in self.dolls.items() if s["here"]}
        if (hide and "hide" not in here) or (eyes and "eyes" not in here):
            self.needless += dt
            if self.needless > 1.2:
                if self.crowd > 0 and self.sent.get("bored") != int(self.t // 4):
                    self.sent["bored"] = int(self.t // 4)
                    out.append(["flash"] + list(TEXT["bored"]))
                    self.say(out, "bored")
                self.crowd -= 14 * dt
                if self.crowd <= 0:
                    return out + self.lose("Father", "cut")
        else:
            self.needless = 0.0
        self.chat_in -= dt
        if self.chat_in <= 0:
            self.chat_in = self.rng.uniform(5, 11)
            self.say(out, "idle")
        visitor = [d for d, s in self.dolls.items() if s["here"]]
        hud = (TEXT[visitor[0]] if self.cfg["hint"] else TEXT[SIDE[visitor[0]]]) if visitor else ("", "")
        for key, value in (("clock", "%d AM" % (hour or 12)), ("power", int(self.power + .99)),
                           ("viewers", int(self.crowd * 41 + self.visits * 23 + 7 * (int(self.t) % 3))), ("hud", hud)):
            if self.sent.get(key) != value:
                self.sent[key] = value
                out.append([key] + (list(value) if key == "hud" else [value]))
        return out

    def lose(self, doll, why):
        self.over = "lost"
        en, ar = TEXT[why]
        if why == "caught":
            en, ar = "%s GOT YOU" % NAMES[doll][0], "%s مسكك" % NAMES[doll][1]
        return [["scare", doll] + list(FACE) + [en, ar]]
