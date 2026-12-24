"""Plays the same inputs through the Python rules and their browser copy (Tools/walk/rules.js) and compares every answer.

python3 Tools/parity_check.py <exported folder>     (the folder export_walk.py wrote; needs node)"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Content", "Python"))
from redrooms_map import game as G, layout as L, night as N  # noqa: E402

out, cases = sys.argv[1], []
# desk nights: one player who obeys and one who fidgets, hides and stares at cameras for no reason
for n in N.NIGHTS:
    for seed in (1, 2, 3):
        for kind in ("obey", "fidget"):
            g, cues, frames, answers = N.Night(L, n, seed), set(), [], []
            for i in range(2800):
                if kind == "obey":
                    f = [.1, i % 40 == 0 and not cues, i % 90 < 30, (i // 90) % 8 - 1, "up" in cues, "right" in cues]
                else:
                    f = [.1 if i % 3 else .033, i % 7 == 0, i % 50 < 35, (i // 50) % 7, (i * seed) % 130 > 121, (i * seed) % 170 > 160]
                a = g.step(*f)
                for c in a:
                    if c[0] == "cue":
                        (cues.add if c[2] else cues.discard)(c[1])
                frames.append(f)
                answers.append(a)
            cases.append(dict(kind="night", n=n, seed=seed, frames=frames, answers=answers))
# the factory: along the planned path (without the jumps, so the traps kill), then straight through every trap
pts = [(x, y) for x, y in L.PLAY.TOUR]
probe = G.Game(L)
for god in (False, True):
    g, frames, answers = G.Game(L, god), [], []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) // 35))
        for k in range(n):
            x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
            rm = next((r for r in probe.rooms if r[1] <= x < r[3] and r[2] <= y < r[4]), None)
            f = [.05, x, y, (rm[5] + 30) if rm else 450, bool(rm and rm[6] - rm[5] < 210)]
            frames.append(f)
            answers.append(g.step(*f))
    cases.append(dict(kind="game", god=god, frames=frames, answers=answers))
with tempfile.TemporaryDirectory() as tmp:
    with open(os.path.join(tmp, "cases.json"), "w") as f:
        json.dump(cases, f)
    with open(os.path.join(tmp, "run.mjs"), "w") as f:
        f.write("""import fs from 'fs';
const {Night, Game} = await import('file://' + process.argv[2] + '/rules.js');
const D = JSON.parse(fs.readFileSync(process.argv[2] + '/map.json')), cases = JSON.parse(fs.readFileSync(process.argv[3]));
const same = (a, b) => typeof a === 'number' && typeof b === 'number' ? Math.abs(a - b) < 1e-6 : Array.isArray(a) ? Array.isArray(b) && a.length === b.length && a.every((v, i) => same(v, b[i])) : a === b;
let bad = 0;
for (const c of cases) {
  const g = c.kind === 'night' ? new Night(D, c.n, c.seed) : new Game(D, c.god);
  let n = 0, cmds = 0;
  for (let i = 0; i < c.frames.length; i++) {
    const a = g.step(...c.frames[i]);
    cmds += a.length;
    if (!same(a, c.answers[i])) { if (!n) console.log('FAIL  first difference at frame', i, JSON.stringify(a).slice(0, 300), 'instead of', JSON.stringify(c.answers[i]).slice(0, 300)); n++; }
  }
  bad += n > 0;
  console.log(n ? 'FAIL ' : 'ok   ', c.kind === 'night' ? `night ${c.n} seed ${c.seed}` : `factory path${c.god ? ' (deaths off)' : ''}`, `${c.frames.length} frames, ${cmds} commands, ends ${g.over || 'unfinished'}${c.kind === 'game' ? ', deaths ' + g.deaths + ', missions ' + g.done.size : ''}`);
}
console.log(bad ? bad + ' FAILED' : 'ALL PASSED');
process.exit(bad ? 1 : 0);
""")
    sys.exit(subprocess.call(["node", os.path.join(tmp, "run.mjs"), os.path.abspath(out), os.path.join(tmp, "cases.json")]))
