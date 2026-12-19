/* Panda Playtime - Panda Pop, Honey Pairs and the Playtime sandbox. */

// -------------------------------------------------------------- PANDA POP --
const HOLES = [[-190, -130, 0.8], [0, -130, 0.8], [190, -130, 0.8], [-260, -235, 1], [0, -235, 1], [260, -235, 1]];
const POP_KEYS = { q: 0, w: 1, e: 2, a: 3, s: 4, d: 5, 1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5 };
const pop = {
  init() { S.holes = HOLES.map(() => ({ st: "idle", rise: 0, t: 0, dur: 1, kind: "hungry", want: "apple" })); S.sp = 0.8; S.fed = 0; S.hint = 5; },
  miss(i) { G.lives--; const [x, y, s] = HOLES[i]; floatText(x, y + 100 * s, "Missed!", "#ff6b5e"); if (G.lives <= 0) finish(); },
  update(dt) {
    S.hint = Math.max(0, S.hint - dt); G.mt = 0;
    if (G.phase !== "play") return;
    const lvl = 1 + Math.floor(S.fed / 6); G.level = lvl;
    S.holes.forEach((h, i) => {
      if (h.st === "idle") return;
      h.t += dt;
      if (h.st === "up") { h.rise = Math.min(1, h.rise + dt / 0.16); if (h.t > h.dur) { h.st = "down"; h.t = 0; if (h.kind === "hungry") pop.miss(i); } }
      else if (h.st === "fed" || h.st === "woke") { if (h.t > 0.55) { h.st = "down"; h.t = 0; } }
      else if (h.st === "down") { h.rise -= dt / 0.2; if (h.rise <= 0) { h.rise = 0; h.st = "idle"; } }
    });
    S.sp -= dt;
    if (S.sp <= 0) {
      S.sp = Math.max(0.35, 1 - 0.05 * lvl) * rnd(0.7, 1.2);
      const active = S.holes.filter((h) => h.st !== "idle").length, idle = S.holes.filter((h) => h.st === "idle");
      if (idle.length && active < Math.min(3, 1 + Math.floor(lvl / 2))) {
        Object.assign(choice(idle), { st: "up", t: 0, rise: 0, kind: Math.random() < Math.min(0.3, 0.15 + 0.02 * lvl) ? "sleepy" : "hungry", want: choice(FOODS), dur: Math.max(0.75, 1.7 - 0.07 * lvl) * rnd(0.85, 1.15) });
      }
    }
  },
  hit(i) {
    if (G.phase !== "play") return;
    const h = S.holes[i], [x, y, s] = HOLES[i];
    if (h.st !== "up" || h.rise < 0.3) return;
    if (h.kind === "hungry") {
      const bonus = Math.floor(5 * (1 - h.t / h.dur));
      G.score += 10 + bonus; S.fed++; h.st = "fed"; h.t = 0;
      floatText(x, y + 120 * s, "+" + (10 + bonus), "#ffe27a"); burst(x, y + 50 * s, 14, ["#ffe27a", "#ff8da0", "#9be08f", "#ffffff"], 230);
    } else {
      h.st = "woke"; h.t = 0; G.lives--; floatText(x, y + 120 * s, "Shh! It was napping!", "#ff6b5e"); burst(x, y + 50 * s, 10, ["#9aa0a8", "#c3c8ce"], 200);
      if (G.lives <= 0) finish();
    }
  },
  pointer(x, y) {
    let best = -1, bd = 1e9;
    HOLES.forEach(([hx, hy, s], i) => { const d = Math.hypot(x - hx, y - (hy + 30 * s)); if (d < 80 * s && d < bd) { best = i; bd = d; } });
    if (best >= 0) pop.hit(best);
  },
  key(n) { if (n in POP_KEYS) pop.hit(POP_KEYS[n]); },
  render() {
    const t = G.t;
    HOLES.forEach(([hx, hy, s], i) => {
      const h = S.holes[i];
      ell(hx, hy, 160 * s, 46 * s, "#4a2c14"); ell(hx, hy - 2 * s, 140 * s, 36 * s, "#1a0f08");
      if (h.rise > 0.02) {
        const e = h.rise * h.rise * (3 - 2 * h.rise), fy = hy - 48 * s + e * 98 * s, sf = 0.95 * s;
        let mood, m;
        if (h.st === "fed") { mood = "happy"; m = 0.12 + 0.45 * Math.abs(Math.sin(t * 16)); }
        else if (h.st === "woke") { mood = "hurt"; m = 0.6; }
        else if (h.kind === "sleepy") { mood = "sleep"; m = 0; }
        else { mood = "normal"; m = 0.65 + 0.3 * Math.sin(t * 10); }
        pandaFace(hx, fy, sf, mood, m, [0, 2.5], true);
        if (h.kind === "sleepy" && h.st === "up") { say(hx + 48 * s, fy + 38 * s + 5 * Math.sin(t * 3), "z", 14 * s + 2, "#ffffff"); say(hx + 62 * s, fy + 54 * s + 5 * Math.sin(t * 3 + 1), "Z", 18 * s + 2, "#ffffff"); }
        else if (h.kind === "hungry" && h.st === "up" && h.rise > 0.9) {
          const bx = hx + 62 * s, by = fy + 52 * s;
          dot(bx - 12 * s, by - 28 * s, 8 * s, "#ffffff"); dot(bx - 5 * s, by - 16 * s, 12 * s, "#ffffff"); dot(bx, by, 58 * s, "#ffffff");
          drawItem(h.want, bx, by - 2 * s, 0, 0.55 * s);
        }
      }
      ell3d(hx, hy - 6 * s, 170 * s, 52 * s, "#8b5a33");
      [-62, -30, 34, 66].forEach((dx) => ell(hx + dx * s, hy + 10 * s, 14 * s, 6 * s, "#4cae4f", 30));
    });
    particlesAndTexts(); hud(true, null, "Level " + G.level);
    if (S.hint > 0 && G.phase === "play") say(0, 60, "Click / tap the HUNGRY pandas!  (Q W E / A S D)", 18, "#ffffff");
    if (G.phase === "over") overPanel("PANDAS ARE GRUMPY", "You fed " + S.fed + " pandas", "Score: " + G.score);
  },
};

// ------------------------------------------------------------ HONEY PAIRS --
const CW = 92, CH = 104;
const cardPos = (i) => [((i % 4) - 1.5) * 104, 183 - Math.floor(i / 4) * 112];
const pairs = {
  init() {
    S.cards = shuffle(FOODS.concat(FOODS)).map((kind) => ({ kind, f: 1, target: 1, matched: false, hop: 0 }));
    Object.assign(S, { first: null, pair: null, res: null, moves: 0, time: 0, peek: 1.8, cur: 0, pairs: 0, wint: null });
  },
  pick(i) {
    if (S.peek > 0 || S.res !== null || G.phase !== "play") return;
    const c = S.cards[i]; if (c.matched || c.target === 1) return;
    c.target = 1;
    if (S.first === null) S.first = i; else { S.moves++; S.pair = [S.first, i]; S.res = 0.75; }
  },
  pointer(x, y) { for (let i = 0; i < 12; i++) { const [cx, cy] = cardPos(i); if (Math.abs(x - cx) < CW / 2 && Math.abs(y - cy) < CH / 2) { S.cur = i; pairs.pick(i); return; } } },
  update(dt) {
    G.px = 0;
    if (S.peek > 0) { S.peek -= dt; if (S.peek <= 0) S.cards.forEach((c) => (c.target = 0)); }
    else if (G.phase === "play") S.time += dt;
    S.cards.forEach((c) => { c.f += clamp(c.target - c.f, -dt * 6, dt * 6); c.hop = Math.max(0, c.hop - dt * 2.5); });
    if (S.res !== null) {
      S.res -= dt;
      if (S.res <= 0) {
        const [a, b] = S.pair, ca = S.cards[a], cb = S.cards[b];
        if (ca.kind === cb.kind) {
          ca.matched = cb.matched = true; ca.hop = cb.hop = 1; S.pairs++; G.chew = 0.9;
          [a, b].forEach((idx) => { const [cx, cy] = cardPos(idx); burst(cx, cy, 10, ["#ffe27a", "#ffffff", "#ff8da0"], 200); });
          floatText(0, -150, "Match!", "#ffe27a"); if (S.pairs === 6) S.wint = 0.8;
        } else ca.target = cb.target = 0;
        S.res = null; S.first = null;
      }
    }
    if (S.wint !== null) { S.wint -= dt; if (S.wint <= 0) { S.wint = null; G.score = Math.max(50, 700 - 35 * S.moves - Math.floor(S.time) * 3); finish(); } }
    G.mt = 0;
  },
  render() {
    board(0, 71, 470, 380, "#6b4a2b");
    S.cards.forEach((c, i) => {
      let [cx, cy] = cardPos(i);
      if (c.matched) cy += 7 * Math.sin(c.hop * Math.PI);
      const sx = Math.max(0.04, Math.abs(Math.cos(Math.PI * c.f)));
      if (i === S.cur && G.phase === "play") rrect(cx, cy, CW + 10 + 3 * Math.sin(G.t * 6), CH + 10, 14, "#ffe27a", sx);
      if (c.matched) rrect(cx, cy, CW + 8, CH + 8, 14, "#ffcc33", sx);
      if (c.f > 0.5) { rrect3d(cx, cy, CW, CH, 12, "#fff6dc", sx); drawItem(c.kind, cx, cy, 0, Math.max(0.2, sx) * 1.05); }
      else {
        rrect3d(cx, cy, CW, CH, 12, "#2f7a4f", sx);
        if (sx > 0.3) { const k = sx; dot(cx, cy - 8 * k, 26 * k, "#e9f7ec"); [[-16, 14], [-6, 24], [6, 24], [16, 14]].forEach(([dx, dy]) => dot(cx + dx * k, cy + dy * k - 4 * k, 10 * k, "#e9f7ec")); }
      }
    });
    const [cx] = cardPos(S.cur);
    const mood = G.chew > 0 ? "happy" : "normal", m = G.chew > 0 ? 0.12 + 0.5 * Math.abs(Math.sin(G.t * 16)) : 0;
    ell3d(0, -262, 330, 76, "#3f9a46");
    pandaFace(0, -200 + 4 * Math.sin(G.t * 3), 1.15, mood, m, [clamp(cx / 100, -1, 1) * 3.5, 3], true);
    ell3d(0, -262, 330, 70, "#3f9a46");
    particlesAndTexts(); hud(false, null, `Moves: ${S.moves}     Time: ${Math.floor(S.time)}s`);
    if (S.peek > 0) say(0, 285, "Memorize the cards!", 20, "#ffffff");
    else if (G.phase === "play") say(0, -312, "Click / tap a card (or arrows + SPACE)", 12, "#ffffff");
    if (G.phase === "over") overPanel("ALL MATCHED!", `Done in ${S.moves} moves and ${Math.floor(S.time)} seconds`, "Score: " + G.score);
  },
  key(n) {
    const c = S.cur;
    if (n === "Left") S.cur = Math.floor(c / 4) * 4 + (c % 4 + 3) % 4;
    else if (n === "Right") S.cur = Math.floor(c / 4) * 4 + (c % 4 + 1) % 4;
    else if (n === "Up") S.cur = (c + 8) % 12;
    else if (n === "Down") S.cur = (c + 4) % 12;
    else if (n === "space" || n === "Return") pairs.pick(c);
  },
};

// --------------------------------------------------------------- PLAYTIME --
const TRAY = ["bamboo", "apple", "cookie", "honey", "peach", "berry", "cupcake", "watermelon", "chili", "rock"];
const REACT = { bamboo: ["Crunch!", 9, 5], apple: ["Yum!", 8, 6], cookie: ["Nom nom!", 10, 8], honey: ["So sweet!", 7, 14], peach: ["Juicy!", 8, 8],
  berry: ["Yummy!", 6, 8], cupcake: ["Delicious!", 11, 14], watermelon: ["Refreshing!", 10, 10], chili: ["HOT HOT HOT!", 3, -4], rock: ["Yuck!!", -4, -14] };
const BTNS = [["dance", 335, 130], ["sleep", 335, 70], ["hat", 335, 10], ["ball", 335, -50], ["species", 335, -110]];
const FOOD_COL = { bamboo: ["#63c24c", "#9be08f"], apple: ["#d9261c", "#ff8da0"], cookie: ["#d9a45b", "#f3d9a6"], honey: ["#f2a516", "#ffe29a"], peach: ["#ff9e7a", "#ffe0d3"],
  berry: ["#7b3fa0", "#d9b8ee"], cupcake: ["#ffd1e3", "#e0245e"], watermelon: ["#ff4f68", "#2f8f46"], chili: ["#e8261c", "#ffb3a7"], rock: ["#9aa0a8", "#c3c8ce"] };
const trayPos = (i) => [(i - 4.5) * 64, -285];
const play = {
  init() {
    Object.assign(S, { belly: 60, joy: 50, dbelly: 60, djoy: 50, sleep: false, dance: false, hat: 0, ball: null, pet: 0, hacc: 0, nacc: 0, steam: 0,
      fly: [], hearts: [], notes: [], drag: null, gig: 0, spicy: 0, yuck: 0, burp: 0, bonk: 0, tip: 8, pm: [9999, 9999], px: 0, dy: 0, hx: 0, hy: GY + 192 });
  },
  feed(kind, x, y) { S.sleep = false; S.fly.push({ kind, x, y, x0: x, y0: y, t: 0 }); },
  eat(kind) {
    const [name, hb, jy] = REACT[kind], hx = S.hx, hy = S.hy;
    S.belly = clamp(S.belly + hb, 0, 110); S.joy = clamp(S.joy + jy, 0, 100);
    floatText(hx, hy + 95, name, jy > 0 ? "#ffe27a" : "#ff6b5e");
    if (kind === "chili") { S.spicy = 3; burst(hx, hy - 20, 14, ["#ff8a5e", "#ffd23f"], 200); }
    else if (kind === "rock") { S.yuck = 1; burst(hx, hy - 20, 16, FOOD_COL.rock, 260); }
    else {
      G.chew = 0.9; burst(hx, hy - 25, 14, FOOD_COL[kind].concat(["#ffffff"]), 230);
      if (kind === "honey") for (let i = 0; i < 3; i++) S.hearts.push([hx + rnd(-50, 50), hy + 20, rnd(-20, 20), 1]);
    }
    if (S.belly >= 100 && kind !== "rock" && kind !== "chili") {
      S.burp = 1.2; S.belly = 82; floatText(hx + 30, hy + 60, "BURP!", "#bfe8ff"); burst(hx + 10, hy - 30, 10, ["#bfe8ff", "#ffffff"], 160, -80, [8, 14], [0.6, 1]);
    }
  },
  press(x, y) {
    const hx = S.hx, hy = S.hy;
    for (const [name, bx, by] of BTNS) {
      if (Math.abs(x - bx) < 54 && Math.abs(y - by) < 24) {
        if (name === "dance") { S.dance = !S.dance; S.sleep = false; }
        else if (name === "sleep") { S.sleep = !S.sleep; S.dance = false; }
        else if (name === "hat") { S.hat = (S.hat + 1) % HATS.length; burst(hx, hy + 60, 10, ["#ffe27a", "#ff8da0", "#ffffff"], 180); }
        else if (name === "ball") S.ball = S.ball ? null : [200, 150, -180, 300];
        else if (name === "species") { setSpecies(G.species + 1); burst(hx, hy, 14, ["#ffe27a", "#ffffff", "#ff8da0"], 220); }
        return;
      }
    }
    for (let i = 0; i < TRAY.length; i++) { const [tx, ty] = trayPos(i); if (Math.hypot(x - tx, y - ty) < 32) { S.drag = TRAY[i]; return; } }
    const b = S.ball;
    if (b && Math.hypot(x - b[0], y - b[1]) < 32) { b[3] = 720; b[2] = (b[0] - x) * 8 + rnd(-150, 150); return; }
    if (((x - hx) / 18) ** 2 + ((y - (hy - 8)) / 14) ** 2 < 1) { S.gig = 0.7; S.joy = Math.min(100, S.joy + 3); floatText(hx, hy + 95, "Boop!", "#ffb6c6"); return; }
    const bx = S.px, by = GY + 88 + S.dy;
    if (((x - bx) / 72) ** 2 + ((y - by) / 66) ** 2 < 1) {
      S.gig = 1.3; S.sleep = false; S.joy = Math.min(100, S.joy + 6); floatText(hx, hy + 95, "Hehehe!", "#ffe27a");
      for (let i = 0; i < 3; i++) S.hearts.push([bx + rnd(-50, 50), by + 20, rnd(-20, 20), 1]);
    }
  },
  release(x, y) {
    const kind = S.drag; if (!kind) return; S.drag = null;
    const hx = S.hx, hy = S.hy;
    if (((x - hx) / 95) ** 2 + ((y - (hy - 20)) / 90) ** 2 < 1) play.feed(kind, x, y);
    else if (y > -250) { burst(x, y, 6, FOOD_COL[kind], 120, 500); floatText(x, y + 20, "Oops!", "#ffffff"); }
  },
  update(dt) {
    const t = G.t, mx = G.mx, my = G.my;
    ["gig", "spicy", "yuck", "burp", "bonk", "tip"].forEach((k) => (S[k] = Math.max(0, S[k] - dt)));
    const dance = S.dance && !S.sleep;
    S.px = dance ? 12 * Math.sin(t * 2.5) : 0; S.dy = dance ? 8 * Math.abs(Math.sin(t * 5)) : 0;
    const hx = S.px, hy = GY + 192 + S.dy; S.hx = hx; S.hy = hy; G.px = S.px;
    S.belly = Math.max(0, S.belly - (S.sleep ? 0.4 : 1) * dt);
    S.joy = clamp(S.joy + (S.sleep ? 0.8 : -0.7) * dt, 0, 100);
    S.dbelly += (S.belly - S.dbelly) * Math.min(1, dt * 8); S.djoy += (S.joy - S.djoy) * Math.min(1, dt * 8);
    const [pmx, pmy] = S.pm;
    const speed = pmx < 9000 && mx < 9000 ? Math.hypot(mx - pmx, my - pmy) / Math.max(dt, 1e-3) : 0;
    S.pm = [mx, my];
    const over = ((mx - hx) / 85) ** 2 + ((my - hy) / 72) ** 2 < 1 && !S.drag;
    S.pet += ((over ? clamp(speed / 350, 0, 1) : 0) - S.pet) * Math.min(1, dt * 7);
    if (S.pet > 0.2) {
      S.joy = Math.min(100, S.joy + 16 * dt * S.pet); S.hacc += dt * S.pet * 5;
      while (S.hacc >= 1) { S.hacc -= 1; S.hearts.push([mx + rnd(-25, 25), my + 15, rnd(-25, 25), 1]); }
    }
    [S.hearts, S.notes].forEach((L) => { for (let i = L.length - 1; i >= 0; i--) { const h = L[i]; h[1] += 60 * dt; h[0] += h[2] * dt; h[3] -= dt * 0.7; if (h[3] <= 0) L.splice(i, 1); } });
    if (dance) { S.nacc += dt * 3; while (S.nacc >= 1) { S.nacc -= 1; S.notes.push([hx + choice([-1, 1]) * rnd(90, 150), hy + rnd(-60, 80), rnd(-20, 20), 1]); } }
    if (S.spicy > 0) { S.steam += dt * 16; while (S.steam >= 1) { S.steam -= 1; [-1, 1].forEach((sg) => burst(hx + sg * 70, hy + 55, 1, ["#ffffff", "#ffd9d4"], 60, -120, [8, 14], [0.4, 0.8])); } }
    S.fly = S.fly.filter((f) => {
      f.t += dt; const k = clamp(f.t / 0.28, 0, 1), e = k * k * (3 - 2 * k);
      f.x = f.x0 + (hx - f.x0) * e; f.y = f.y0 + ((hy - 34) - f.y0) * e + 40 * Math.sin(k * Math.PI);
      if (k >= 1) { play.eat(f.kind); return false; }
      return true;
    });
    const b = S.ball;
    if (b) {
      b[3] -= 1300 * dt; b[0] += b[2] * dt; b[1] += b[3] * dt; b[2] *= 1 - 0.15 * dt;
      if (b[1] < -232 && b[3] < 0) { b[1] = -232; b[3] = -b[3] * 0.8; if (b[3] < 90) b[3] = 0; }
      if (Math.abs(b[0]) > 360) { b[0] = Math.sign(b[0]) * 360; b[2] = -b[2] * 0.9; }
      if (S.bonk <= 0 && ((b[0] - hx) / 100) ** 2 + ((b[1] - hy) / 88) ** 2 < 1 && b[3] < 0) {
        b[3] = Math.abs(b[3]) * 0.9 + 250; b[2] += (b[0] - hx) * 3 + rnd(-80, 80); S.bonk = 0.3; S.gig = 0.5; S.joy = Math.min(100, S.joy + 3); floatText(hx, hy + 100, "Bonk!", "#ffe27a");
      }
    }
    G.mt = (S.drag && Math.hypot(mx - hx, my - hy) < 150) || S.burp > 0 || S.spicy > 0 ? 1 : 0;
  },
  render() {
    const t = G.t, hx = S.hx, hy = S.hy, mx = G.mx, my = G.my, dance = S.dance && !S.sleep;
    let mood = "normal", m = G.mouth;
    if (S.yuck > 0) { mood = "hurt"; m = 0.6; } else if (S.spicy > 0) { mood = "spicy"; m = 0.85; } else if (S.sleep) { mood = "sleep"; m = 0; }
    else if (S.gig > 0) { mood = "happy"; m = 0.45 + 0.3 * Math.abs(Math.sin(t * 18)); } else if (G.chew > 0) { mood = "happy"; m = 0.12 + 0.5 * Math.abs(Math.sin(t * 16)); }
    else if (S.burp > 0) m = 0.8; else if (S.pet > 0.25) { mood = "happy"; m = 0; } else if (S.belly < 25) mood = "sad";
    const look = S.sleep || mx > 9000 ? [0, 0] : [clamp((mx - hx) / 120, -1, 1) * 3.5, clamp((my - hy) / 120, -1, 1) * 3];
    const arms = dance ? [0.5 + 0.5 * Math.sin(t * 6), 0.5 + 0.5 * Math.sin(t * 6 + Math.PI)] : S.gig > 0 ? [0.35, 0.35] : S.sleep ? [0, 0] : [G.mouth, G.mouth];
    let lean = S.pet > 0.1 ? 8 * S.pet * (mx > hx ? 1 : -1) : 0; if (S.gig > 0) lean += Math.sin(t * 30) * 3;
    panda(S.px, S.dy, 0.86 + 0.24 * Math.min(S.belly, 100) / 100, dance ? 1 : 0, dance ? t * 8 : 0, lean, m, arms, mood, look, true, HATS[S.hat]);
    if (S.sleep) [[60, 16], [82, 20], [106, 24]].forEach(([dx, sz], i) => say(hx + dx, hy + 50 + i * 16 + 6 * Math.sin(t * 2 + i), "Z", sz, "#ffffff"));
    S.hearts.forEach((h) => heart(h[0], h[1], 1.1 + 0.3 * h[3], "#ff5a8a"));
    S.notes.forEach((n) => note(n[0], n[1], mix("#ffffff", "#ffe27a", 1 - n[3])));
    const b = S.ball;
    if (b) { ell(b[0], -240, 36 * clamp(1 - (b[1] + 232) / 400, 0.4, 1), 9, TH.sh2); ell3d(b[0], b[1], 40, 40, "#ff5a5a"); ell(b[0], b[1], 40, 12, "#ffffff", t * 90); dot(b[0], b[1], 12, "#ffd23f"); }
    S.fly.forEach((f) => drawItem(f.kind, f.x, f.y, 0, 1 - 0.4 * clamp(f.t / 0.28, 0, 1)));
    particlesAndTexts();
    board(0, -285, 700, 72, "#6b4a2b");
    TRAY.forEach((kind, i) => {
      const [tx, ty] = trayPos(i), hov = Math.hypot(mx - tx, my - ty) < 32 && !S.drag;
      dot(tx, ty, 54, hov ? "#8a6a45" : "#7a5a3a"); drawItem(kind, tx, ty - 2, 0, 0.78 + (hov ? 0.14 : 0));
      say(tx + 20, ty - 34, i < 9 ? i + 1 : 0, 8, "#f5e6a8", "center", false);
    });
    if (S.drag) drawItem(S.drag, mx, my, 0, 1.15);
    else if (S.pet > 0.2) { const wob = Math.sin(t * 20) * 6; dot(mx + wob, my + 4, 30, "#ffffff"); [-12, -4, 4, 12].forEach((dx) => dot(mx + wob + dx, my + 22, 12, "#ffffff")); }
    const labels = { dance: S.dance ? "Stop" : "Dance", sleep: S.sleep ? "Wake" : "Sleep", hat: "Hat", ball: S.ball ? "Ball off" : "Ball", species: SPECIES[G.species].short };
    BTNS.forEach(([name, bx, by]) => {
      const on = (name === "dance" && S.dance) || (name === "sleep" && S.sleep) || (name === "ball" && S.ball), hov = Math.abs(mx - bx) < 54 && Math.abs(my - by) < 24;
      rrect3d(bx, by, 108, 46, 14, on ? "#ffb703" : hov ? "#4aa86f" : "#2f7a52"); say(bx, by - 9, labels[name], 15, "#ffffff");
    });
    bar(-430, 284, 270, 30, S.dbelly / 100, "#ff4040", "#4cd964", "BELLY"); bar(160, 284, 270, 30, S.djoy / 100, "#7a8aa0", "#ff5a8a", "JOY");
    if (S.tip > 0) ["Stroke the panda's head", "Click its belly to tickle", "Drag snacks to its mouth", "Press 1-0 to feed fast, H = hat"].forEach((s, i) => say(-370, 150 - i * 24, s, 12, "#ffffff", "left"));
    if (S.belly < 25 && !S.sleep) say(0, 262, "The panda is hungry!", 15, "#ffd0c8");
  },
  key(n) {
    if (/^[0-9]$/.test(n)) { const i = n === "0" ? 9 : +n - 1; if (i < TRAY.length) { const [tx, ty] = trayPos(i); play.feed(TRAY[i], tx, ty); } }
    else if (n === "h") S.hat = (S.hat + 1) % HATS.length;
  },
};
