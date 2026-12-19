/* Panda Playtime - Panda Racer: Mario-Kart style pseudo-3D road with bends and hills. */
const ROADW = 650, SEG = 240, CAMH = 1000, CAMD = 0.84, DRAWN = 48, PZ = CAMH * CAMD, MAXV = 12000, HOR = 20, PANDA_W = 190;
const PLAYER_Y = HOR - (CAMD / PZ) * CAMH * (H / 2);
const LANES = [-0.75, -0.25, 0.25, 0.75];
const TR = {};
const ORD = ["1st", "2nd", "3rd", "4th"];
const BOT_POOL = [
  { name: "Zippy", col: "#3da5ff", base: 1.0, burst: true, nap: false, skill: 0.8 },
  { name: "Steady", col: "#e04a3c", base: 1.03, burst: false, nap: false, skill: 0.92 },
  { name: "Lazy Lin", col: "#b57edc", base: 0.92, burst: false, nap: true, skill: 0.85 },
  { name: "King Kai", col: "#ff8a3d", base: 1.08, burst: false, nap: false, skill: 0.95 },
  { name: "Bella", col: "#ff5fa2", base: 1.0, burst: false, nap: false, skill: 0.88 },
];
const OBJ_W = { rock: 150, log: 290, mud: 330, boulder: 230 }, OBJ_BW = { rock: 52, log: 72, mud: 76, boulder: 62 };
const OBJ_HW = { rock: 0.12, log: 0.22, mud: 0.26, boulder: 0.2, box: 0.16, pad: 0.26 }, CLEAR = { rock: 28, log: 34, boulder: 46 };

function buildTrack() {
  const data = [], st = { y: 0 };
  const easeIn = (a, b, p) => a + (b - a) * p * p, easeIO = (a, b, p) => a + (b - a) * (-Math.cos(p * Math.PI) / 2 + 0.5);
  const road = (enter, hold, leave, curve, hy) => {
    const sy = st.y, ey = sy + hy * SEG, total = enter + hold + leave; let n_ = 0;
    for (let n = 0; n < enter; n++) { n_++; data.push([easeIn(0, curve, n / enter), easeIO(sy, ey, n_ / total)]); }
    for (let n = 0; n < hold; n++) { n_++; data.push([curve, easeIO(sy, ey, n_ / total)]); }
    for (let n = 0; n < leave; n++) { n_++; data.push([easeIO(curve, 0, n / leave), easeIO(sy, ey, n_ / total)]); }
    st.y = ey;
  };
  road(10, 26, 10, 0, 0);
  while (data.length < 520) {
    const r = Math.random(), sg = Math.random() < 0.72 ? 1 : -1;
    if (r < 0.28) road(rint(8, 14), rint(18, 44), 8, 0, 0);
    else if (r < 0.64) road(rint(14, 24), rint(24, 60), rint(14, 24), choice([2, 3, 4, 5, 6]) * sg, 0);
    else if (r < 0.8) { const c = choice([3, 4, 5]) * sg; road(14, 20, 14, c, 0); road(14, 20, 14, -c, 0); }
    else road(20, 36, 20, choice([0, 0, 2, -2]), choice([8, 14, -8, -14]));
  }
  road(25, 8, 25, 0, -st.y / SEG);
  const n = data.length, segs = []; let prev = 0;
  data.forEach(([c, y]) => { segs.push({ curve: c, y1: prev, y2: y, decor: null }); prev = y; });
  for (let i = 0; i < n; i += 6) segs[i].decor = [choice([-1, 1]), 1.35 + Math.random() * 0.7];
  const net = data.reduce((a, d) => a + d[0], 0), sign = net >= 0 ? 1 : -1, f = TAU / Math.max(Math.abs(net), 1);
  let hd = 0, x = 0, y = 0; const raw = [[0, 0]];
  data.forEach(([c]) => { hd -= c * f * sign; x += Math.cos(hd); y += Math.sin(hd); raw.push([x, y]); });
  const [ex, ey] = raw[raw.length - 1], pts = raw.map(([px, py], i) => [px - ex * i / n, py - ey * i / n]);
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const sc = Math.min(130 / Math.max(Math.max(...xs) - Math.min(...xs), 1), 92 / Math.max(Math.max(...ys) - Math.min(...ys), 1));
  const cx = (Math.max(...xs) + Math.min(...xs)) / 2, cy = (Math.max(...ys) + Math.min(...ys)) / 2;
  const mp = pts.filter((_, i) => i % 6 === 0).map(([px, py]) => [(px - cx) * sc, (py - cy) * sc]);
  return [segs, n, mp];
}
function genObjects(total) {
  const objs = Array.from({ length: total + DRAWN + 6 }, () => []);
  let j = 26;
  while (j < total - 14) {
    const h = j / total, kinds = [["rock", 5], ["mud", 3 * (1 - 0.6 * h) + 0.3]];
    if (h > 0.2) kinds.push(["log", 1 + 3.5 * h]);
    if (h > 0.45) kinds.push(["boulder", 4 * (h - 0.35)]);
    const r = Math.random(), cnt = h < 0.22 || r < 0.5 ? 1 : h < 0.55 || r < 0.85 ? 2 : 3;
    shuffle(LANES.slice()).slice(0, cnt).forEach((lx) => objs[j].push({ kind: wchoice(kinds.map((k) => k[0]), kinds.map((k) => k[1])), x: lx + rnd(-0.08, 0.08), z: (j + Math.random() * 0.8) * SEG, gone: false }));
    j += Math.max(16, Math.floor((46 - 24 * h) * rnd(0.8, 1.3)));
  }
  const clear = (jj) => { for (let q = jj - 3; q <= jj + 3; q++) if (objs[q].some((o) => o.kind !== "box" && o.kind !== "pad")) return false; return true; };
  for (let jb = 52; jb < total - 20; jb += rint(55, 85)) if (clear(jb)) sample(LANES, choice([2, 3])).forEach((lx) => objs[jb].push({ kind: "box", x: lx, z: (jb + 0.4) * SEG, gone: false }));
  for (let jp = 85; jp < total - 20; jp += rint(90, 140)) if (clear(jp)) objs[jp].push({ kind: "pad", x: choice(LANES), z: (jp + 0.4) * SEG, gone: false });
  return objs;
}
const rankKey = (r) => (r.fin !== null ? 1e9 - r.fin : r.d);

const race = {
  init() {
    const lvl = RACE.level; G.level = lvl;
    const idx = rint(0, THEMES.length - 1), th = THEMES[idx];
    setTheme(idx); S.sky = skyFor(idx);
    const laps = rint(1, 3), [segs, n, mp] = buildTrack();
    Object.assign(TR, { segs, N: n, lap: n * SEG, map: mp });
    const total = laps * n, objs = genObjects(total);
    const pool = BOT_POOL.filter((b) => lvl >= 3 || b.name !== "King Kai"), picks = sample(pool, 3), lanes = shuffle(LANES.slice());
    const base = () => ({ d: -160, v: 0, py: 0, vy: 0, air: false, boost: 0, spin: 0, slow: 0, fin: null, walk: 0 });
    const P = Object.assign(base(), { name: "YOU", col: "#ffcc33", sp: SPECIES[G.species], x: lanes.pop(), item: null, steer: 0 });
    const bots = picks.map((b) => { const lx = lanes.pop(); return Object.assign(base(), b, { sp: choice(SPECIES), x: lx, tx: lx, home: lx, bt: 0, napt: 0, walk: rnd(6) }); });
    const [padRoad, laneCol] = th.road, [g0, g1] = th.ground;
    Object.assign(S, { ph: "count", cd: 3.4, time: 0, P, bots, objs, laps, total: total * SEG, endt: null, stand: [], hint: 0, place: 1, lap: 1, head: 0, haze: th.sky[1],
      pal: { grass: [mix(g0, g1, 0.3), mix(g0, g1, 0.52)], road: padRoad, lane: laneCol }, decor: th.far[0] });
    G.banner = [`RACE ${lvl}  -  ${laps} LAP${laps === 1 ? "" : "S"}`, 3.4, `Steer with LEFT / RIGHT  -  ${th.name}`];
  },
  jump() { const P = S.P; if (S.ph === "go" && P.fin === null && !P.air) { P.air = true; P.vy = 600; } },
  use() {
    const P = S.P;
    if (S.ph !== "go" || P.fin !== null || !P.item) return;
    if (P.item === "boost") { P.boost = 1.7; floatText(0, PLAYER_Y + 150, "BOOST!", "#ffe27a"); }
    else { const z = P.d - 700, j = Math.floor(z / SEG); if (j >= 0 && j < S.objs.length) S.objs[j].push({ kind: "rock", x: P.x, z, gone: false }); floatText(0, PLAYER_Y + 150, "Rock dropped!", "#c3c8ce"); }
    P.item = null;
  },
  fx(r, n, cols, spd = 240) { if (r === S.P) burst(0, PLAYER_Y + 60, n, cols, spd, 520, [4, 9]); else if (r.sx !== undefined) burst(r.sx, r.sy + 40, n, cols, spd, 520, [3, 7]); },
  collide(r, d0, d1) {
    const j0 = Math.max(0, Math.floor((d0 - 140) / SEG)), j1 = Math.min(S.objs.length - 1, Math.floor((d1 + 140) / SEG));
    for (let j = j0; j <= j1; j++) for (const ob of S.objs[j]) {
      if (ob.gone || !(d0 - 110 <= ob.z && ob.z <= d1 + 110) || Math.abs(ob.x - r.x) > OBJ_HW[ob.kind] + 0.12) continue;
      const k = ob.kind;
      if (k === "box") {
        ob.gone = true;
        if (r === S.P) { if (!r.item) { r.item = choice(["boost", "boost", "rock"]); floatText(0, PLAYER_Y + 150, "Item!", "#ffffff"); } race.fx(r, 10, ["#ffcc33", "#ffffff"]); }
        else if (Math.random() < 0.5) r.boost = 1.3;
      } else if (k === "pad") r.boost = Math.max(r.boost, 1.2);
      else if (k === "mud") r.slow = 0.15;
      else if (r.py < CLEAR[k] && r.spin <= 0) {
        r.v *= 0.35; r.spin = 0.9; ob.gone = true; race.fx(r, 16, ["#9aa0a8", "#c3c8ce", "#8b5a2b"], 280);
        if (r === S.P) floatText(0, PLAYER_Y + 150, "Ouch!", "#ff6b5e");
      }
    }
  },
  laneFree(x, z0, z1) {
    for (let j = Math.max(0, Math.floor(z0 / SEG)); j < Math.min(S.objs.length, Math.floor(z1 / SEG) + 1); j++)
      for (const ob of S.objs[j]) if (!ob.gone && ob.kind !== "box" && ob.kind !== "pad" && ob.z >= z0 && ob.z <= z1 && Math.abs(ob.x - x) < OBJ_HW[ob.kind] + 0.2) return false;
    return true;
  },
  botUpdate(b, dt) {
    const P = S.P, base = MAXV * (0.78 + 0.015 * RACE.level) * b.base;
    let tgt = base * (1 + clamp((P.d - b.d) / (TR.lap * 0.25), -1, 1) * 0.14);
    if (b.burst) { if (b.bt > 0) { b.bt -= dt; tgt *= 1.3; } else if (Math.random() < dt * 0.3) b.bt = 0.8; }
    if (b.nap) { if (b.napt > 0) { b.napt -= dt; tgt = 0; } else if (Math.random() < dt * 0.12) b.napt = 0.9; }
    if (Math.random() < dt * 0.08 && b.boost <= 0) b.boost = 1.3;
    if (b.boost > 0) { b.boost -= dt; tgt = Math.max(tgt, MAXV * 1.2); }
    b.spin = Math.max(0, b.spin - dt); if (b.spin > 0) tgt *= 0.3;
    if (b.slow > 0) { b.slow -= dt; tgt = Math.min(tgt, MAXV * 0.55); }
    if (b.fin !== null) tgt = 0;
    b.v += clamp(tgt - b.v, -MAXV * 0.6 * dt, MAXV * 0.35 * dt);
    const d0 = b.d; b.d += b.v * dt; b.walk += b.v * dt / SEG * 0.55;
    if (b.air) { b.py += b.vy * dt; b.vy -= 2200 * dt; if (b.py <= 0) { b.py = 0; b.vy = 0; b.air = false; } }
    if (b.fin !== null) return;
    const look = clamp(b.v * 0.5, 2000, 6000); let ahead = null;
    for (let jj = Math.max(0, Math.floor(b.d / SEG)); jj < Math.min(S.objs.length, Math.floor((b.d + look) / SEG) + 1); jj++)
      for (const ob of S.objs[jj]) {
        if (ob.gone || ob.kind === "box" || ob.kind === "pad" || ob.z < b.d) continue;
        if (Math.abs(ob.x - b.x) < OBJ_HW[ob.kind] + 0.2 && (!ahead || ob.z < ahead.z)) ahead = ob;
      }
    b.tx = b.home;
    if (ahead) {
      if (ahead.react === undefined) ahead.react = Math.random() < b.skill;
      if (ahead.react) { let best = null; LANES.forEach((lx) => { if (race.laneFree(lx, b.d, ahead.z + 600) && (best === null || Math.abs(lx - b.x) < Math.abs(best - b.x))) best = lx; }); if (best !== null) b.tx = best; }
      if (ahead.kind !== "mud" && !b.air && ahead.z - b.d < b.v * 0.28 && Math.abs(ahead.x - b.x) < OBJ_HW[ahead.kind] + 0.15 && Math.random() < 0.6) { b.air = true; b.vy = 600; }
    }
    b.x += clamp(b.tx - b.x, -1.6 * dt, 1.6 * dt);
    race.collide(b, d0, b.d);
    if (b.d >= S.total) b.fin = S.time;
  },
  update(dt) {
    G.px = 0; G.mt = 0;
    const P = S.P, racers = [P].concat(S.bots);
    if (S.ph === "count") { S.cd -= dt; racers.forEach((r) => (r.walk += dt * 2)); if (S.cd <= 0) { S.ph = "go"; S.hint = 4; } return; }
    S.hint = Math.max(0, S.hint - dt);
    if (G.phase !== "play") return;
    S.time += dt;
    const { segs, N } = TR, seg = segs[((Math.floor(P.d / SEG) % N) + N) % N], fin = P.fin !== null, spct = clamp(P.v / MAXV, 0, 1.4);
    const steer = fin ? 0 : (keys.r ? 1 : 0) - (keys.l ? 1 : 0);
    P.steer += (steer - P.steer) * Math.min(1, dt * 10);
    let dxs = dt * 2 * Math.max(0.25, Math.min(spct, 1)); if (P.spin > 0) dxs *= 0.4;
    P.x += steer * dxs; P.x -= dxs * Math.min(spct, 1) * seg.curve * 0.3;
    S.head += seg.curve * Math.min(spct, 1) * dt * 0.12;
    P.boost = Math.max(0, P.boost - dt); P.spin = Math.max(0, P.spin - dt); P.slow = Math.max(0, P.slow - dt);
    let maxv = MAXV * (P.boost > 0 ? 1.35 : 1);
    const brake = keys.b && !fin;
    if (fin) { P.v -= MAXV * 0.5 * dt; P.x += clamp(0 - P.x, -dt, dt); }
    else if (brake) P.v -= MAXV * 0.9 * dt;
    else P.v += (P.boost > 0 ? MAXV : MAXV / 4) * dt;
    if (Math.abs(P.x) > 1.02) { maxv = Math.min(maxv, MAXV * 0.4); if (Math.floor(G.t * 20) % 2 === 0) burst(rnd(-200, 200), PLAYER_Y + 10, 1, ["#8bd17c", "#6fb765"], 120, 300, [4, 8], [0.3, 0.5]); }
    if (P.slow > 0) maxv = Math.min(maxv, MAXV * 0.55);
    if (P.spin > 0) maxv = Math.min(maxv, MAXV * 0.4);
    if (P.v > maxv) P.v = Math.max(maxv, P.v - MAXV * 0.8 * dt);
    P.v = Math.max(0, P.v); P.x = clamp(P.x, -2.2, 2.2);
    const d0 = P.d; P.d += P.v * dt; P.walk += P.v * dt / SEG * 0.55;
    if (P.air) { P.py += P.vy * dt; P.vy -= 2200 * dt; if (P.py <= 0) { P.py = 0; P.vy = 0; P.air = false; } }
    if (!fin) race.collide(P, d0, P.d);
    S.bots.forEach((b) => race.botUpdate(b, dt));
    S.bots.forEach((b) => {
      const dz = b.d - P.d;
      if (Math.abs(dz) < 170 && Math.abs(b.x - P.x) < 0.24) {
        const sgn = P.x >= b.x ? 1 : -1; P.x += sgn * 0.7 * dt; b.x -= sgn * 0.7 * dt;
        if (dz > 0) P.v = Math.min(P.v, b.v * 0.97 + 300); else b.v = Math.min(b.v, P.v * 0.97 + 300);
      }
    });
    const lap = Math.min(S.laps, Math.max(0, Math.floor(P.d / TR.lap)) + 1);
    if (lap !== S.lap && !fin) { S.lap = lap; floatText(0, 150, lap === S.laps ? "FINAL LAP!" : `LAP ${lap} / ${S.laps}`, "#ffe27a"); }
    racers.forEach((r) => { if (r.fin === null && r.d >= S.total) { r.fin = S.time; if (r === P) { S.ph = "done"; S.endt = 2.2; } } });
    S.place = 1 + S.bots.filter((r) => rankKey(r) > rankKey(P)).length;
    if (S.endt !== null) { S.endt -= dt; if (S.endt <= 0) { S.endt = null; race.end(); } }
  },
  end() {
    const order = [S.P].concat(S.bots).sort((a, b) => rankKey(b) - rankKey(a));
    S.stand = order.map((r) => [r.name, r.fin]);
    const place = order.indexOf(S.P) + 1; S.place = place;
    G.score = [500, 300, 150, 50][place - 1] + 50 * S.laps;
    if (place === 1) RACE.level++;
    finish();
  },
  key(n) { if (n === "space" || n === "Up" || n === "w") race.jump(); else if (n === "x" || n === "z" || n === "Return") race.use(); },
  press() { race.jump(); },
  render() {
    const P = S.P, { segs, N } = TR, objs = S.objs, pal = S.pal, hw2 = W / 2, hh2 = H / 2, t = G.t;
    const mod = (a, n) => ((a % n) + n) % n;
    const camz = P.d - PZ, j0 = Math.floor(camz / SEG), pct = camz / SEG - j0, jp = Math.floor(P.d / SEG), pp = P.d / SEG - jp;
    const sg_ = segs[mod(jp, N)], camy = CAMH + sg_.y1 + (sg_.y2 - sg_.y1) * pp, camx = P.x * ROADW;
    // backdrop (sky + mountains) slides sideways as the road bends
    ctx.drawImage(S.sky, (W - 1200) / 2 + 140 * Math.sin(S.head), 0);
    let x = 0, dx = -(segs[mod(j0, N)].curve * pct);
    const pts = new Array(DRAWN).fill(null);
    for (let n = 0; n < DRAWN; n++) {
      const j = j0 + n, seg = segs[mod(j, N)], z1 = j * SEG - camz;
      if (z1 > 45) {
        const sc1 = CAMD / z1, sc2 = CAMD / (z1 + SEG);
        pts[n] = [sc1 * (x - camx) * hw2, HOR + sc1 * (seg.y1 - camy) * hh2, sc1 * ROADW * hw2, sc1, sc2 * (x + dx - camx) * hw2, HOR + sc2 * (seg.y2 - camy) * hh2, sc2 * ROADW * hw2, sc2];
      }
      x += dx; dx += seg.curve;
    }
    const bySeg = {}; S.bots.forEach((b) => (bySeg[Math.floor(b.d / SEG)] = (bySeg[Math.floor(b.d / SEG)] || []).concat(b)));
    const fogc = (col, f) => mix(col, S.haze, Math.round(clamp(f, 0, 1) * 8) / 8 * 0.85);
    rect(-hw2 - 10, -hh2 - 10, W + 20, HOR + hh2 + 10, fogc(pal.grass[0], 0.9));
    const totalJ = S.laps * N;
    const at = (p, pc, xf) => { const sc = p[3] + (p[7] - p[3]) * pc; return [p[0] + (p[4] - p[0]) * pc + sc * xf * ROADW * hw2, p[1] + (p[5] - p[1]) * pc, sc]; };
    for (let n = DRAWN - 1; n >= 0; n--) {
      const p = pts[n]; if (!p) continue;
      const [x1, y1, w1, sc1, x2, y2, w2] = p;
      if (y1 < -700 || y2 <= y1 + 0.3) continue;
      const j = j0 + n, fog = (n / DRAWN) ** 2, alt = mod(Math.floor(j / 3), 2);
      rect(-hw2 - 10, y1, W + 20, y2 - y1 + 1, fogc(pal.grass[alt], fog));
      const r1 = w1 / 8, r2 = w2 / 8, rc = fogc(alt === 0 ? "#d83a3a" : "#ffffff", fog), yb = y1 - 1.5;
      poly([[x1 - w1 - r1, yb], [x1 - w1, yb], [x2 - w2, y2], [x2 - w2 - r2, y2]], rc);
      poly([[x1 + w1, yb], [x1 + w1 + r1, yb], [x2 + w2 + r2, y2], [x2 + w2, y2]], rc);
      poly([[x1 - w1, yb], [x1 + w1, yb], [x2 + w2, y2], [x2 - w2, y2]], fogc(pal.road[alt], fog));
      if (alt === 0 && n < 26) { const lc = fogc(pal.lane, fog); [-0.5, 0, 0.5].forEach((lx) => { const a1 = w1 * 0.014, a2 = w2 * 0.014; poly([[x1 + lx * w1 - a1, y1], [x1 + lx * w1 + a1, y1], [x2 + lx * w2 + a2, y2], [x2 + lx * w2 - a2, y2]], lc); }); }
      if (mod(j, N) === 0 && j >= 0 && j <= totalJ) drawFlagGate(x1, y1, w1, sc1, x2, y2, w2);
      const seg = segs[mod(j, N)];
      if (seg.decor && sc1 > 0) drawDecor(S.decor, x1 + seg.decor[0] * w1 * (1.3 + seg.decor[1] * 0.4), y1, sc1, seg.decor[0]);
      if (j >= 0 && j < objs.length) for (const ob of objs[j]) {
        if (ob.gone) continue;
        const [sx, sy, sc] = at(p, clamp((ob.z - j * SEG) / SEG, 0, 1), ob.x), kd = ob.kind;
        if (kd === "box") {
          const size = sc * hw2 * 190, bob = 5 * Math.sin(t * 4 + ob.z);
          if (size > 5) { rrect3d(sx, sy + size * 0.75 + bob, size, size, size * 0.2, "#ffcc33"); if (size > 14) say(sx, sy + size * 0.75 - size * 0.28 + bob, "?", size * 0.6, "#ffffff"); }
        } else if (kd === "pad") { const wpx = sc * hw2 * 330; ell(sx, sy + 1, wpx, wpx * 0.28, "#ffcc33"); poly([[sx - wpx * 0.18, sy + wpx * 0.02], [sx + wpx * 0.18, sy + wpx * 0.02], [sx, sy + wpx * 0.12]], "#8a5a00"); }
        else drawObstacle(kd, sx, sy, sc * hw2 * OBJ_W[kd] / OBJ_BW[kd], (t * 200) % 360);
      }
      (bySeg[j] || []).forEach((b) => {
        const [sx, sy, sc] = at(p, clamp((b.d - j * SEG) / SEG, 0, 1), b.x); b.sx = sx; b.sy = sy;
        const k = sc * hw2 * PANDA_W / 140; if (k < 0.05) return;
        if (b.spin > 0 && Math.floor(t * 6) % 2 === 1 && k > 0.2) panda(sx, 0, 1, 0, 0, 0, 0.6, 0, "hurt", [0, 0], true, null, k, sy, b.sp);
        else if (k < 0.2) pandaLod(sx, sy + b.py * k, k, b.sp, b.col);
        else pandaBack(sx, sy + b.py * k, k, b.sp, b.col, Math.min(1, b.v / (MAXV * 0.8)), b.walk, 0, Math.sin(b.walk));
        if (k > 0.2) say(sx, sy + b.py * k + 262 * k, b.name, 10, b.col);
      });
    }
    // the player, always at the bottom of the screen
    const kP = (CAMD / PZ) * hw2 * PANDA_W / 140, jit = Math.abs(P.x) > 1.02 && P.v > 800 ? rnd(-3, 3) : 0;
    if (P.spin > 0 && Math.floor(t * 6) % 2 === 1) panda(0, 0, 1, 0, 0, 0, 0.6, 0, "hurt", [0, 0], true, null, kP, PLAYER_Y, P.sp);
    else pandaBack(0, PLAYER_Y + jit + P.py * kP, kP, P.sp, P.col, Math.min(1, P.v / (MAXV * 0.8)), P.walk, P.steer * 10, Math.sin(P.walk));
    if (P.boost > 0) for (let i = 0; i < 7; i++) { const a = i / 7 * TAU + t * 8; line([[Math.cos(a) * 160, 40 + Math.sin(a) * 90], [Math.cos(a) * 330, 40 + Math.sin(a) * 190]], "#ffe27a", 3); }
    particlesAndTexts();
    race.hud();
  },
  hud() {
    const P = S.P, lap = Math.min(S.laps, Math.max(0, Math.floor(P.d / TR.lap)) + 1);
    say(0, 287, `LAP ${lap} / ${S.laps}`, 22, "#ffffff"); say(0, 262, S.time.toFixed(1) + "s", 15, "#ffe27a");
    say(-430, 287, "Race " + RACE.level, 20, "#ffffff", "left"); say(-420, -318, ORD[S.place - 1], 54, "#ffe27a", "left");
    rrect3d(-385, 245, 66, 66, 12, "#183a28");
    if (P.item) drawItem(P.item === "boost" ? "honey" : "rock", -385, 244, 0, P.item === "boost" ? 1 : 0.8); else say(-385, 233, "-", 26, "#5f8a6f");
    say(-385, 205, "X = use", 10, "#c9f5cf");
    bar(230, -318, 200, 26, P.v / (MAXV * 1.35), "#ff7a4a", "#4cd964", "SPEED");
    const mp = TR.map, cx = 350, cy = 190; rrect3d(cx, cy, 168, 126, 14, "#183a28");
    const pts = mp.map(([a, b]) => [cx + a, cy + b]); line(pts.concat([pts[0]]), "#ffffff", 8); line(pts.concat([pts[0]]), "#4a4f5c", 5); dot(pts[0][0], pts[0][1], 7, "#ffffff");
    S.bots.concat([P]).forEach((r) => { const idx = Math.floor(clamp((Math.max(0, r.d) % TR.lap) / TR.lap * mp.length, 0, mp.length - 1)); dot(pts[idx][0], pts[idx][1], r === P ? 13 : 10, "#ffffff"); dot(pts[idx][0], pts[idx][1], r === P ? 9 : 6.5, r.col); });
    if (S.ph === "count") { say(0, 110, S.cd > 0.4 ? Math.floor(S.cd) + 1 : "GO!", 90, "#ffe27a"); say(0, 70, "LEFT / RIGHT steer   SPACE jump   X use item   DOWN brake", 14, "#ffffff"); }
    else if (S.ph === "go" && S.time < 1.2) say(0, 110, "GO!", 90, "#ffe27a");
    else if (S.hint > 0) say(0, 70, "Dodge rocks and mud, grab ? boxes and yellow boost pads!", 14, "#ffffff");
    if (G.phase === "over") {
      const lines = [[268, ORD[S.place - 1] + " PLACE" + (S.place === 1 ? "!" : ""), 30, S.place === 1 ? "#ffe27a" : "#ffffff"]];
      S.stand.forEach(([name, ft], i) => lines.push([234 - i * 21, `${i + 1}.  ${name}    ${ft !== null ? ft.toFixed(1) + "s" : "..."}`, 14, name === "YOU" ? "#ffe27a" : "#d6f5dc"]));
      const blink = Math.floor(G.t * 2) % 2 === 0;
      lines.push([140, "Score: " + G.score, 20, "#ffe27a"], [110, blink ? (S.place === 1 ? "SPACE / tap: next race (harder!)" : "SPACE / tap: race again") : "", 17, "#ffffff"], [84, "ESC: back to menu", 13, "#c9f5cf"]);
      panel(lines);
    }
  },
};
function drawObstacle(kind, sx, sy, kk, rot = 0) {
  if (kk < 0.03) return;
  if (kind === "rock") drawItem("rock", sx, sy + 21 * kk, 0, kk);
  else if (kind === "boulder") drawItem("rock", sx, sy + 28 * kk, rot, kk * 1.2);
  else if (kind === "log") { ell3d(sx, sy + 13 * kk, 72 * kk, 26 * kk, "#8b5a2b"); ell(sx - 31 * kk, sy + 13 * kk, 12 * kk, 25 * kk, "#d9b080"); ell(sx + 31 * kk, sy + 13 * kk, 12 * kk, 25 * kk, "#d9b080"); }
  else { ell(sx, sy, 76 * kk, 24 * kk, "#4a3320"); ell(sx, sy + kk, 60 * kk, 17 * kk, "#6b4a2e"); dot(sx - 10 * kk, sy + 3 * kk, 5 * kk, "#8a6a48"); dot(sx + 14 * kk, sy, 4 * kk, "#8a6a48"); }
}
function drawDecor(kind, bx, by, sc, side) {
  const hgt = sc * 1500 * (H / 2), wd = Math.max(2, sc * 70 * (W / 2));
  if (hgt < 6) return;
  if (kind === "pine") {
    line([[bx, by], [bx, by + hgt * 0.2]], "#5a3b1e", wd);
    poly([[bx - hgt * 0.22, by + hgt * 0.16], [bx + hgt * 0.22, by + hgt * 0.16], [bx, by + hgt * 0.6]], "#2f6a52");
    poly([[bx - hgt * 0.17, by + hgt * 0.42], [bx + hgt * 0.17, by + hgt * 0.42], [bx, by + hgt * 0.92]], "#3f8a6a");
    poly([[bx - hgt * 0.05, by + hgt * 0.74], [bx + hgt * 0.05, by + hgt * 0.74], [bx, by + hgt * 0.92]], "#ffffff");
  } else {
    line([[bx, by], [bx, by + hgt]], "#4fb04a", wd);
    [0.33, 0.66].forEach((f) => line([[bx - wd * 0.7, by + hgt * f], [bx + wd * 0.7, by + hgt * f]], "#2e7d32", Math.max(1, wd * 0.3)));
    ell(bx - side * hgt * 0.1, by + hgt * 0.96, hgt * 0.34, hgt * 0.09, "#3ea63f", 25); ell(bx + side * hgt * 0.1, by + hgt * 0.8, hgt * 0.3, hgt * 0.08, "#4cb849", -25);
  }
}
function drawFlagGate(x1, y1, w1, sc1, x2, y2, w2) {
  for (let i = 0; i < 8; i++) {
    const xa = -1 + i * 0.25, xb = xa + 0.25, ym = (y1 + y2) / 2, xm = (x1 + x2) / 2, wm = (w1 + w2) / 2;
    poly([[x1 + xa * w1, y1], [x1 + xb * w1, y1], [xm + xb * wm, ym], [xm + xa * wm, ym]], i % 2 === 0 ? "#111111" : "#ffffff");
    poly([[xm + xa * wm, ym], [xm + xb * wm, ym], [x2 + xb * w2, y2], [x2 + xa * w2, y2]], i % 2 === 0 ? "#ffffff" : "#111111");
  }
  const ph = sc1 * 2300 * (H / 2), pw = Math.max(3, w1 * 0.05);
  [-1, 1].forEach((sgn) => { const px = x1 + sgn * w1 * 1.18; poly([[px - pw, y1], [px + pw, y1], [px + pw, y1 + ph], [px - pw, y1 + ph]], "#d8dde6"); });
  const bh = ph * 0.16;
  for (let i = 0; i < 14; i++) {
    const xa = x1 - w1 * 1.18 + 2.36 * w1 * i / 14, xb = x1 - w1 * 1.18 + 2.36 * w1 * (i + 1) / 14;
    poly([[xa, y1 + ph - bh], [xb, y1 + ph - bh], [xb, y1 + ph], [xa, y1 + ph]], i % 2 === 0 ? "#111111" : "#ffffff");
  }
}
