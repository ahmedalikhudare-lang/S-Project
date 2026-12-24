"""Checks the desk nights without any engine.  python3 Tools/night_check.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Content", "Python"))
from redrooms_map import layout as L, night as N  # noqa: E402

bad = []


def check(ok, text):
    print("ok   " if ok else "FAIL ", text)
    if not ok:
        bad.append(text)


def play(n, seed, policy, limit=400.0):
    """policy(state, cues) -> dict of what the player does this frame. Returns (result, seconds, night)."""
    g, cues, t, st = N.Night(L, n, seed), set(), 0.0, dict(since={}, t=0.0)
    while t < limit:
        st["t"] = t
        out = g.step(.1, **policy(st, cues))
        t += .1
        for c in out:
            if c[0] == "cue":
                (cues.add if c[2] else cues.discard)(c[1])
                st["since"][c[1]] = t
            if c[0] in ("win", "scare"):
                return c[0], t, g, c
    return "time", t, g, None


def good(delay):
    def policy(st, cues):
        late = lambda side: side in cues and st["t"] - st["since"][side] >= delay      # noqa: E731
        return dict(moved=not cues and int(st["t"] * 10) % 30 == 0, hide=late("up"), eyes=late("right"))
    return policy


for n in N.NIGHTS:
    wins = [play(n, seed, good(1.5))[0] for seed in range(30)]
    check(wins.count("win") == 30, "night %d: a player who answers within 1.5 s wins 30 nights of 30" % n)
slow = [play(4, seed, good(4.5))[0] for seed in range(30)]
check(slow.count("scare") >= 20, "night 4: answering after 4.5 s loses (%d of 30)" % slow.count("scare"))
ok1 = [play(1, seed, good(4.5))[0] for seed in range(30)]
check(ok1.count("win") == 30, "night 1 forgives a 4.5 s answer")
for n in N.NIGHTS:
    res = [play(n, seed, lambda st, cues: dict(moved=True)) for seed in range(20)]
    check(all(r[0] == "scare" for r in res), "night %d: a player who ignores the rules is caught (after %.0f s on average)" % (n, sum(r[1] for r in res) / 20))
res = [play(n, 3, lambda st, cues: dict(hide=True, eyes=True)) for n in N.NIGHTS]
check(all(r[0] == "scare" and "STREAM" in r[3][6] and r[1] < 12 for r in res), "hiding with eyes shut all night gets the stream cut in %.0f s" % res[0][1])
r = play(1, 1, good(1.5))
check(abs(r[1] - 6 * N.HOUR) < 1, "a night lasts %.1f minutes" % (r[1] / 60))
visits = [play(n, 5, good(1.5))[2].visits for n in N.NIGHTS]
check(visits == sorted(visits) and visits[0] >= 3, "visits grow with the nights: %s" % visits)
# a doll does not move while its camera is on the screen, and the screen eats the power
g = N.Night(L, 2, 1)
for _ in range(600):
    g.step(.1, monitor=True, cam=0)
check(all(s["step"] == 0 for s in g.dolls.values()), "nobody leaves the stage while CAM 1 is watched")
check(40 < g.power < 75, "a minute of cameras costs %d%% of the power" % (100 - g.power))
for _ in range(1500):
    g.step(.1, monitor=True, cam=0)
check(g.power == 0 and (g.over or any(s["step"] for s in g.dolls.values())), "when the power is gone the cameras stop holding them")
# the viewers vote from night 2, and a big crowd votes a gift
votes = {n: play(n, 2, good(1.5))[2].votes for n in N.NIGHTS}
check(not votes[1] and all(3 <= len(votes[n]) <= 7 for n in (2, 3, 4)), "polls a night: %s" % {n: len(v) for n, v in votes.items()})
kinds = {k for seed in range(30) for k in play(3, seed, good(1.5))[2].votes}
check(kinds == {"blind", "rush", "drain", "gift"}, "every kind of vote happens: %s" % sorted(kinds))
g = N.Night(L, 2, 1)
g.crowd, g.poll_in, g.power = 90.0, .05, 50.0
for _ in range(90):
    g.step(.1)
check(g.votes == ["gift"] and g.power > 62, "a crowd of 90 votes a gift of power")
g = N.Night(L, 2, 1)
g.poll_in = .05
while not g.votes:
    g.step(.1)
g.votes, g.blind = [], N.SPELL
moved = False
for _ in range(190):
    g.step(.1, monitor=True, cam=0)
    moved = moved or any(s["step"] for s in g.dolls.values())
check(moved, "with the cameras voted off, watching no longer holds the dolls")
# only one doll is ever at the desk
worst = 0
for seed in range(20):
    g = N.Night(L, 4, seed)
    for i in range(2700):
        g.step(.1, hide=any(s["here"] for d, s in g.dolls.items() if d == "Mother"), eyes=any(s["here"] for d, s in g.dolls.items() if d == "Child"))
        worst = max(worst, sum(s["here"] for s in g.dolls.values()))
check(worst == 1, "never two dolls at the desk at once")
for d in L.DOLLS:
    g = N.Night(L, 2, 0)
    name, x, y, z, yaw = g.place(d, 3)
    r = L.ROOMS["Studio"]
    check(r["x0"] - 120 < x < r["x1"] + 120 and r["y0"] - 120 < y < r["y1"] + 120, "%s comes to the %s of the desk (%s)" % (d, N.SIDE[d], name))
print("ALL PASSED" if not bad else "%d FAILED" % len(bad))
sys.exit(bool(bad))
