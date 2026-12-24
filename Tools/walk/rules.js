// The rules of the game for the browser page: a line-by-line copy of redrooms_map/night.py and game.py.
// The numbers and texts come from map.json, which is written from the Python files; only the logic is repeated here.
// Tools/parity_check.py plays the same inputs through both and fails if they ever answer differently.
export class Rng {
  constructor(seed) { this.s = (seed == null ? Date.now() : Math.trunc(seed)) % 2147483646 + 1; }
  next() { this.s = this.s * 48271 % 2147483647; return this.s / 2147483647; }
  uniform(a, b) { return a + (b - a) * this.next(); }
  choice(seq) { return seq[Math.trunc(this.next() * seq.length)]; }
}

export class Night {
  constructor(D, night = 1, seed = null) {
    this.D = D; this.K = D.night; this.n = night; this.cfg = this.K.NIGHTS[night];
    this.rng = new Rng(seed);
    this.t = 0; this.power = 100; this.crowd = 50; this.needless = 0; this.over = '';
    this.dolls = {};
    for (const d of this.cfg.dolls) this.dolls[d] = {step: 0, timer: this.wait() + 5, here: false, t: 0};
    this.sent = {}; this.chatIn = 6; this.visits = 0;
    this.pollIn = this.cfg.polls ? this.rng.uniform(...this.cfg.polls) : null;
    this.voting = 0; this.blind = 0; this.rush = 0; this.votes = [];
  }
  wait() { const [lo, hi] = this.cfg.every; return this.rng.uniform(lo, hi) * (this.power <= 0 ? .6 : 1); }
  place(doll, step = null) {
    let [name, p, yaw] = this.D.dollsAt[doll][step == null ? this.dolls[doll].step : step];
    if (name === 'WINDOW') p = [466, p[1], 84];
    return [name, p[0], p[1], p[2], yaw];
  }
  say(out, kind) { out.push(['chat', ...this.rng.choice(this.K.CHAT[kind])]); }
  step(dt, moved = false, monitor = false, cam = -1, hide = false, eyes = false) {
    const out = [], K = this.K, T = K.TEXT;
    if (this.over) return out;
    const first = this.t === 0; this.t += dt;
    if (first) for (const d in this.D.dollsAt) out.push(['doll', d, ...(d in this.dolls ? this.place(d) : this.place(d, 0)).slice(1)]);
    const hour = Math.floor(this.t / K.HOUR);
    if (hour >= 6) { this.over = 'won'; return out.concat([['clock', '6 AM'], ['flash', ...T.win], ['win']]); }
    if (this.power > 0) {
      this.power -= dt * (monitor ? .55 : .1);
      if (this.power <= 0) { this.power = 0; out.push(['flash', ...T.dark]); }
    }
    if (this.blind > 0) { this.blind -= dt; if (this.blind <= 0) out.push(['signal', true]); }
    this.rush = Math.max(0, this.rush - dt);
    if (this.voting > 0) {
      this.voting -= dt;
      if (this.voting <= 0) {
        const kind = this.crowd >= K.LOVED ? 'gift' : this.rng.choice(['blind', 'rush', 'drain']);
        this.votes.push(kind);
        this.pollIn = this.rng.uniform(...this.cfg.polls);
        if (kind === 'blind') { this.blind = K.SPELL; out.push(['signal', false]); }
        else if (kind === 'rush') this.rush = K.SPELL;
        else if (kind === 'drain') this.power = this.power > 0 ? Math.max(1, this.power - 12) : 0;
        else { this.power = Math.min(100, this.power + 15); this.crowd -= 35; }
        out.push(['poll', '', '', false], ['flash', ...T[kind]]);
      }
    } else if (this.pollIn != null && hour < 5) {
      this.pollIn -= dt;
      if (this.pollIn <= 0) { this.voting = K.VOTE; out.push(['poll', ...T.poll, true]); this.say(out, 'poll'); }
    }
    monitor = monitor && this.power > 0 && this.blind <= 0;
    const watched = monitor && cam >= 0 && cam < this.D.cams.length ? this.D.cams[cam][0] : '';
    let busy = Object.values(this.dolls).some((s) => s.here);
    const doing = {still: !moved, hide, eyes};
    for (const [d, s] of Object.entries(this.dolls)) {
      if (s.here) {
        s.t += dt;
        if (s.t >= this.cfg.grace && !doing[K.RULE[d]]) return out.concat(this.lose(d, 'caught'));
        if (s.t >= this.cfg.grace + K.HOLD) {
          s.here = false; s.step = this.rng.choice([0, 1]); s.timer = this.wait();
          this.crowd = Math.min(100, this.crowd + 12); this.visits += 1;
          out.push(['doll', d, ...this.place(d).slice(1)], ['cue', K.SIDE[d], false], ['flash', ...T.gone]);
          this.say(out, 'gone');
        }
        continue;
      }
      if (this.place(d)[0] === watched) continue;
      s.timer -= dt * (this.rush > 0 ? 2 : 1);
      if (s.timer > 0) continue;
      if (s.step === 2 && busy) { s.timer = 2; continue; }
      s.step += 1;
      s.timer = this.wait();
      out.push(['doll', d, ...this.place(d).slice(1)]);
      if (s.step === 3) { s.here = true; s.t = 0; busy = true; out.push(['cue', K.SIDE[d], true]); this.say(out, 'here'); }
      else this.say(out, 'move');
    }
    const here = new Set(Object.entries(this.dolls).filter(([, s]) => s.here).map(([d]) => K.RULE[d]));
    if ((hide && !here.has('hide')) || (eyes && !here.has('eyes'))) {
      this.needless += dt;
      if (this.needless > 1.2) {
        if (this.crowd > 0 && this.sent.bored !== Math.floor(this.t / 4)) { this.sent.bored = Math.floor(this.t / 4); out.push(['flash', ...T.bored]); this.say(out, 'bored'); }
        this.crowd -= 14 * dt;
        if (this.crowd <= 0) return out.concat(this.lose('Father', 'cut'));
      }
    } else this.needless = 0;
    this.chatIn -= dt;
    if (this.chatIn <= 0) { this.chatIn = this.rng.uniform(5, 11); this.say(out, 'idle'); }
    const visitor = Object.keys(this.dolls).filter((d) => this.dolls[d].here);
    const hud = visitor.length ? (this.cfg.hint ? T[visitor[0]] : T[K.SIDE[visitor[0]]]) : ['', ''];
    for (const [key, value] of [['clock', (hour || 12) + ' AM'], ['power', Math.trunc(this.power + .99)],
      ['viewers', Math.trunc(this.crowd * 41 + this.visits * 23 + 7 * (Math.trunc(this.t) % 3))], ['hud', hud]]) {
      if (JSON.stringify(this.sent[key]) !== JSON.stringify(value)) { this.sent[key] = value; out.push([key].concat(value)); }
    }
    return out;
  }
  lose(doll, why) {
    this.over = 'lost';
    let [en, ar] = this.K.TEXT[why];
    if (why === 'caught') { en = this.K.NAMES[doll][0] + ' GOT YOU'; ar = this.K.NAMES[doll][1] + ' مسكك'; }
    return [['scare', doll, ...this.K.FACE, en, ar]];
  }
}

const STAND = 172, CROUCH = 80;
export class Game {
  constructor(D, god = false) {
    this.D = D; this.P = D.play; this.god = god;
    const P = this.P;
    this.rooms = D.rooms.map((r) => [r[0], r[1], r[2], r[3], r[4], r[5] - 30, r[5] + r[6]]);
    this.need = {}; for (const m of P.MISSIONS) this.need[m.id] = m.n;
    this.locks = {}; for (const v of Object.values(P.LOCKS)) this.locks[v.id] = v;
    this.lines = {};
    for (const c of P.CHASES) {
      const segs = []; let s = 0;
      for (let i = 0; i + 1 < c.pts.length; i++) {
        const a = c.pts[i], b = c.pts[i + 1], n = Math.hypot(b[0] - a[0], b[1] - a[1]);
        segs.push([a[0], a[1], b[0], b[1], n, s, a[2]]); s += n;
      }
      this.lines[c.id] = segs;
    }
    this.reset();
  }
  reset() {
    this.t = 0; this.cp = this.P.START; this.at = null; this.last = null;
    this.have = new Set(); this.done = new Set(); this.opening = {}; this.far = -1;
    this.chase = {}; for (const c of this.P.CHASES) this.chase[c.id] = {on: false, s: 0, wait: 0};
    this.hud = null; this.over = false; this.armed = false; this.deaths = 0;
    this.seen = null; this.said = 0; this.talk = 5;
    this.lift = {}; for (const v of this.P.LIFTS) this.lift[v.id] = {z: v.lo, goal: v.lo, ride: false, wait: 0};
  }
  say(out, kind) { this.said += 1; const c = this.D.gameChat[kind]; out.push(['chat', ...c[this.said % c.length]]); }
  room(x, y, z) {
    const inside = (r) => r[1] <= x && x < r[3] && r[2] <= y && y < r[4] && r[5] <= z && z < r[6];
    if (this.last && inside(this.last)) return this.last[0];
    for (const r of this.rooms) if (inside(r)) { this.last = r; return r[0]; }
    return '';
  }
  along(id, x, y) {
    let best = 1e18, out = 0;
    for (const [ax, ay, bx, by, n, s] of this.lines[id]) {
      const u = n ? Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / (n * n))) : 0;
      const d = (ax + (bx - ax) * u - x) ** 2 + (ay + (by - ay) * u - y) ** 2;
      if (d < best) { best = d; out = s + n * u; }
    }
    return out;
  }
  spot(id, s) {
    const segs = this.lines[id];
    for (let i = 0; i < segs.length; i++) {
      const [ax, ay, bx, by, n, s0, kind] = segs[i];
      if (s <= s0 + n || i === segs.length - 1) {
        const u = n ? Math.max(0, Math.min(1, (s - s0) / n)) : 0;
        return [ax + (bx - ax) * u, ay + (by - ay) * u, Math.atan2(by - ay, bx - ax) * 180 / Math.PI, kind];
      }
    }
  }
  got(m) { return this.P.ITEMS.filter((i) => i.m === m && this.have.has(i.id)).length; }
  step(dt, x, y, z, low = false) {
    const out = [], P = this.P;
    if (this.over) return out;
    this.t += dt;
    const t = this.t, top = z + (low ? CROUCH : STAND), rm = this.room(x, y, z + 40);
    if (rm !== this.at) {
      this.at = rm;
      if (rm in P.CHECK) this.cp = P.CHECK[rm];
      this.far = Math.max(this.far, rm in P.INDEX ? P.INDEX[rm] : -1);
    }
    let dead = null;
    for (const it of P.ITEMS) {
      if (this.have.has(it.id)) continue;
      const [px, py, pz] = it.p;
      if (Math.abs(px - x) > 2500 || Math.abs(py - y) > 2500) continue;
      if ((px - x) ** 2 + (py - y) ** 2 < 110 ** 2 && Math.abs(pz - z) < 150) this.take(it, out);
      else if (!it.keep) out.push(['move', it.id, px, py, pz + 95 + 8 * Math.sin(t * 3 + px), (t * 90) % 360]);
    }
    for (const id of Object.keys(this.opening)) {
      const k = this.locks[id], u = this.opening[id] = Math.min(this.opening[id] + dt / 1.5, 1);
      out.push(['move', id, k.p[0], k.p[1], k.p[2] + k.h * u, 0]);
      if (u >= 1) delete this.opening[id];
    }
    for (const v of P.LIFTS) {
      if (Math.abs(v.x0 - x) > 4000 || Math.abs(v.y0 - y) > 4000) continue;
      const st = this.lift[v.id];
      const on = v.x0 < x && x < v.x1 && v.y0 < y && y < v.y1 && st.z - 20 <= z && z < st.z + 100;
      if (on && !st.ride) { st.ride = true; st.wait = .7; st.goal = st.z < (v.lo + v.hi) / 2 ? v.hi : v.lo; }
      else if (!on) { st.ride = false; st.goal = Math.abs(z + 12 - v.lo) < Math.abs(z + 12 - v.hi) ? v.lo : v.hi; }
      if (st.wait > 0) st.wait -= dt;
      else if (st.z !== st.goal) st.z = st.goal > st.z ? Math.min(st.z + 160 * dt, st.goal) : Math.max(st.z - 160 * dt, st.goal);
      out.push(['move', v.id, v.p[0], v.p[1], v.p[2] + st.z - v.lo, 0]);
    }
    for (const c of P.CRUSH) {
      if (Math.abs(c.x0 - x) > 4000 || Math.abs(c.y0 - y) > 4000) continue;
      const u = (t + c.phase) % 2.6;
      const b = u < .9 ? 250 : u < 1.15 ? 250 * (1 - (u - .9) / .25) : u < 1.6 ? 0 : 250 * (u - 1.6);
      const [px, py] = P.DYN[c.dyn];
      out.push(['move', c.dyn, px, py, c.z + b, 0]);
      if (c.x0 - 20 < x && x < c.x1 + 20 && c.y0 - 20 < y && y < c.y1 + 20 && c.z - 30 < z && top > c.z + b) dead = 'crushed';
    }
    for (const l of P.LASER) {
      if (Math.abs(l.x - x) > 3000 || Math.abs(l.y - y) > 3000) continue;
      const off = l.amp ? l.amp * Math.sin(t * 6.2832 / l.period) : 0;
      if (l.dyn) { const [px, py, pz] = P.DYN[l.dyn]; out.push(['move', l.dyn, px + l.d[0] * off, py + l.d[1] * off, pz, 0]); }
      const a = (x - l.x) * l.d[0] + (y - l.y) * l.d[1] - off;
      if (Math.abs(a) < 14 && Math.abs((x - l.x) * l.d[1] - (y - l.y) * l.d[0]) < 170 && z < l.z && l.z < top) dead = 'laser';
    }
    for (const zn of P.ZONES) if (zn.x0 < x && x < zn.x1 && zn.y0 < y && y < zn.y1 && zn.z - 30 < z && z < zn.z + zn.top) dead = zn.why;
    for (const zn of P.DEAD) if (zn.x0 < x && x < zn.x1 && zn.y0 < y && y < zn.y1 && zn.z - 30 < z && z < zn.z + 300) dead = 'bitten';
    for (const c of P.CHASES) {
      const st = this.chase[c.id];
      if (!rm.startsWith(c.prefix)) {
        if (st.on) { st.on = false; out.push(['move', c.id, c.pts[0][0], c.pts[0][1], c.z - 5000, 0]); }
        continue;
      }
      const sp = this.along(c.id, x, y);
      if (!st.on) {
        if (sp < 900) continue;
        st.on = true; st.s = Math.max(sp - 1700, 0); st.wait = 0;
      }
      const [px, py, yaw, kind] = this.spot(c.id, st.s);
      if (st.wait > 0) st.wait -= dt;
      else st.s = Math.max(st.s + (kind === 'Vent' ? 215 : 430) * dt, sp - 2600);
      out.push(['move', c.id, px, py, c.z, yaw]);
      if (st.s >= sp - 130) dead = 'caught';
    }
    if (this.armed && P.END.x0 < x && x < P.END.x1 && P.END.y0 < y && y < P.END.y1 && Math.abs(z - P.END.z) < 100) {
      this.over = true;
      out.push(['flash', ...P.TEXT.end], ['hud', ...P.TEXT.end], ['end']);
      return out;
    }
    if (dead && !this.god) {
      this.deaths += 1;
      out.push(['tp', ...this.cp], ['flash', ...P.TEXT[dead]]);
      this.say(out, 'dead');
      this.at = null;
      for (const c of P.CHASES) {
        const st = this.chase[c.id];
        if (st.on) { st.s = Math.max(this.along(c.id, this.cp[0], this.cp[1]) - 1500, 0); st.wait = 2.5; }
      }
    }
    this.talk -= dt;
    if (this.talk <= 0) { this.talk = 7 + this.said % 5; this.say(out, rm.startsWith('Esc') ? 'run' : 'idle'); }
    const seen = 4100 + 370 * this.deaths + 510 * this.done.size + 9 * (Math.trunc(t) % 7);
    if (seen !== this.seen) { this.seen = seen; out.push(['viewers', seen]); }
    const hud = this.mission(rm);
    if (!this.hud || hud[0] !== this.hud[0]) { this.hud = hud; out.push(['hud', ...hud]); }
    return out;
  }
  take(it, out) {
    const P = this.P, m = it.m;
    this.have.add(it.id);
    const got = this.got(m);
    if (it.keep) out.push(['move', it.id, it.p[0], it.p[1], it.p[2] - 30, 0]); else out.push(['gone', it.id]);
    if (got < this.need[m]) { out.push(['flash', got + ' / ' + this.need[m], got + ' من ' + this.need[m]]); return; }
    this.done.add(m);
    this.say(out, 'task');
    if (m in P.LOCKS) { this.opening[P.LOCKS[m].id] = 0; out.push(['flash', ...P.TEXT.open]); }
    if (m === P.MISSIONS[P.MISSIONS.length - 1].id) this.armed = true;
  }
  mission(rm) {
    const P = this.P;
    if (rm.startsWith('Esc') && !rm.includes('Room')) return P.TEXT.run;
    const here = rm in P.INDEX ? P.INDEX[rm] : this.far;
    let pick = null;
    for (const m of P.MISSIONS) if (!this.done.has(m.id) && (m.room in P.INDEX ? P.INDEX[m.room] : 1e9) <= Math.min(here, this.far)) pick = m;
    if (pick) { const tail = '  ' + this.got(pick.id) + '/' + pick.n; return [pick.en + tail, pick.ar + tail]; }
    return P.TEXT.path;
  }
}
