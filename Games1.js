/* Panda Playtime - scene management, HUD helpers, menu, Munch Catch, Rock Hop, Munch Memory. */
const RACE = { level: 1 };
let SCENES = {};   // filled in main.js

function finish() {
  if (G.phase !== "over") recordScore(G.scene, G.score);
  G.phase = "over";
  BEST[G.scene] = Math.max(BEST[G.scene], G.score);
}
function go(scene) {
  if (scene === "race" && G.scene !== "race") RACE.level = 1;
  if (scene !== "race") setTheme(0);
  G.banner = ["", 0, ""];
  Object.assign(G, { scene, phase: "play", score: 0, level: 1, lives: 3, chew: 0, hurt: 0, parts: [], texts: [], foods: [],
    px: 0, vx: 0, mt: 0, hunger: 55, dh: 55, spawn: 0.6, lean: 0 });
  S = {};
  SCENES[scene].init();
}
function setSpecies(i) { G.species = ((i % SPECIES.length) + SPECIES.length) % SPECIES.length; if (typeof uiSpecies === "function") uiSpecies(); }

function checkTheme() {   // every 5th level (5, 10, 15...) the scenery changes
  const idx = Math.floor(G.level / 5) % THEMES.length;
  if (idx !== G.theme) {
    setTheme(idx);
    G.banner = [`LEVEL ${G.level}  -  ${THEMES[idx].name}`, 3.2, ""];
    burst(0, 120, 40, ["#ffe27a", "#ffffff", "#8fd8ff", "#ff8da0"], 420, 520, [6, 12], [0.8, 1.5]);
  }
}
function renderBanner() {
  const b = G.banner;
  if (b[1] > 0) { rrect3d(0, 205, 560, 74, 18, "#183a28"); say(0, 207, b[0], 24, "#ffe27a"); say(0, 183, b[2] || "A new world unlocked!", 13, "#c9f5cf"); }
}
function lookAtFood(hx, hy) {
  let best = null;
  G.foods.forEach((f) => { if (f.kind !== "rock" && f.y > hy && (!best || f.y < best.y)) best = f; });
  return best ? [clamp((best.x - hx) / 100, -1, 1) * 3.5, 3] : [0, 0];
}
function pandaIdle(dy = 0, mood = "normal", m = null, look = [0, 0], raise = null, x = 0, hunger = 70) {
  panda(x, dy, 0.86 + 0.24 * hunger / 100, 0, 0, 0, m === null ? G.mouth : m, raise === null ? G.mouth : raise, mood, look);
}
function hud(hearts = false, center = null, sub = null) {
  say(-430, 287, "Score: " + G.score, 20, "#ffffff", "left");
  say(430, 287, "Best: " + Math.max(BEST[G.scene], G.score), 20, "#ffe27a", "right");
  if (sub) say(-430, 262, sub, 15, "#c9f5cf", "left");
  if (hearts) for (let i = 0; i < 3; i++) heart(-34 + i * 34, 298, 1.3, i < G.lives ? "#ff4a5e" : "#4a5560");
  if (center) say(0, 275, center, 18, "#ffffff");
}
function panel(lines) {
  const x = -280, y = 62, w = 560, h = 235;
  rect(x - 5, y - 5, w + 10, h + 10, "#f5e6a8"); rect(x, y, w, h, "#183a28"); rect(x + 8, y + 8, w - 16, h - 16, "#1f4a33");
  lines.forEach(([yy, s, size, col]) => say(0, yy, s, size, col));
}
function overPanel(title, l1, l2) {
  const blink = Math.floor(G.t * 2) % 2 === 0;
  panel([[238, title, 36, "#ff8a7a"], [200, l1, 16, "#ffffff"], [165, l2, 22, "#ffe27a"],
    [112, blink ? "SPACE / tap: play again" : "", 19, "#ffffff"], [84, "ESC: back to menu", 14, "#c9f5cf"]]);
}

// ------------------------------------------------------------------- MENU --
const tileX = (i) => (i - 3) * 112;
const menu = {
  init() { S.tsc = GAMES.map(() => 1); },
  update(dt) {
    G.mt = Math.sin(G.t * 2.2) > 0.55 ? 1 : 0;
    S.tsc.forEach((v, i) => (S.tsc[i] += ((i === G.sel ? 1.08 : 1) - v) * Math.min(1, dt * 14)));
  },
  render() {
    pandaIdle(-22);
    say(0, 280, "PANDA PLAYTIME", 34, "#ffe27a");
    say(0, 246, "Pick a game:  arrows + SPACE,  number keys,  or click / tap", 13, "#ffffff");
    GAMES.forEach((g, i) => {
      const x = tileX(i), y = 148, sc = S.tsc[i], sel = i === G.sel;
      if (sel) rrect(x, y, 114 * sc, 188 * sc, 20, "#ffe27a");
      rrect3d(x, y, 104 * sc, 176 * sc, 16, sel ? "#2f7a52" : "#2c6a46");
      dot(x, y + 32 * sc, 66 * sc, sel ? "#bfe8c9" : "#8fcfa4");
      drawItem(g.icon, x, y + 30 * sc, 0, 1.05 * sc);
      dot(x - 36, y + 68, 20, "#ffe27a"); say(x - 36, y + 62, i + 1, 11, "#183a28", "center", false);
      say(x, y - 28, g.name, 10, "#ffffff"); say(x, y - 66, g.desc, 8, "#d6f5dc");
      say(x, y - 82, g.id === "play" ? "Free play" : "Best: " + BEST[g.id], 9, "#ffe27a");
    });
    rrect3d(0, -300, 380, 34, 12, "#2c6a46");
    say(0, -309, `<   ${SPECIES[G.species].name}   >`, 15, "#ffffff");
    say(0, -272, "Choose your panda: UP / DOWN or click the arrows", 10, "#ffffff");
  },
  key(n) {
    if (n === "Up") setSpecies(G.species + 1);
    else if (n === "Down") setSpecies(G.species - 1);
    else if (n === "Left") G.sel = (G.sel - 1 + GAMES.length) % GAMES.length;
    else if (n === "Right") G.sel = (G.sel + 1) % GAMES.length;
    else if (n === "space" || n === "Return") go(GAMES[G.sel].id);
    else if (/^[1-9]$/.test(n) && +n <= GAMES.length) { G.sel = +n - 1; go(GAMES[G.sel].id); }
  },
  press(x, y) {
    if (y > -320 && y < -282 && Math.abs(x) < 190) { setSpecies(G.species + (x > 0 ? 1 : -1)); return; }
    GAMES.forEach((g, i) => { if (Math.abs(x - tileX(i)) < 52 && y > 60 && y < 236) { G.sel = i; go(g.id); } });
  },
};

// ------------------------------------------------------------ MUNCH CATCH --
const VAL = { bamboo: [10, 10], apple: [7, 15], cookie: [14, 20] };
const headPos = () => [G.px + G.lean, GY + 192];
function catchEat(f) {
  const [hx, hy] = headPos();
  if (f.kind === "rock") {
    G.hunger -= ROCK_PENALTY; G.hurt = 1.1; G.chew = 0;
    floatText(hx, hy + 90, "Yuck! -" + ROCK_PENALTY, "#ff6b5e"); burst(f.x, f.y, 18, ["#9aa0a8", "#c3c8ce", "#6f757d"], 300);
  } else {
    const [hb, sc] = VAL[f.kind];
    G.hunger = Math.min(100, G.hunger + hb); G.score += sc; G.chew = 0.7;
    floatText(hx, hy + 90, "+" + sc, "#ffe27a"); burst(f.x, f.y, 16, ["#ffe27a", "#ff8da0", "#9be08f", "#ffffff"], 240);
  }
  if (G.hunger >= 100) {
    G.level++; G.score += 50; G.hunger = 65;
    floatText(hx, hy + 130, "FULL BELLY! LEVEL " + G.level, "#8fffa0");
    burst(hx, hy, 40, ["#ffe27a", "#ff8da0", "#9be08f", "#8fd8ff"], 420, 520, [6, 12], [0.6, 1.3]);
  }
}
const SPEED = 540;
const catchGame = {
  init() {},
  update(dt) {
    checkTheme();
    const d = G.phase !== "play" ? 0 : (keys.r ? 1 : 0) - (keys.l ? 1 : 0);
    const lim = 3400 * dt;
    G.vx += clamp(d * SPEED - G.vx, -lim, lim);
    G.px += G.vx * dt;
    if (Math.abs(G.px) > 370) { G.px = Math.sign(G.px) * 370; G.vx = 0; }
    G.walk += Math.abs(G.vx) * dt * 0.045; G.lean = G.vx / SPEED * 14;
    G.dh += (G.hunger - G.dh) * Math.min(1, dt * 8);
    const [hx, hy] = headPos();
    G.mt = G.foods.some((f) => f.kind !== "rock" && Math.abs(f.x - hx) < 120 && f.y > hy && f.y < hy + 300) ? 1 : 0;
    if (G.phase !== "play") return;
    const lvl = G.level;
    G.hunger -= (2.2 + 0.35 * lvl) * dt;
    G.spawn -= dt;
    if (G.spawn <= 0) {
      G.spawn = Math.max(0.42, 1.05 - 0.07 * (lvl - 1)) * rnd(0.7, 1.2);
      const kind = Math.random() < Math.min(0.32, 0.14 + 0.03 * lvl) ? "rock" : wchoice(["bamboo", "apple", "cookie"], [5, 3, 2]);
      G.foods.push({ kind, x0: rnd(-380, 380), x: 0, y: TOP + 40, vy: Math.min(420, (150 + 22 * lvl) * rnd(0.9, 1.2)), ph: rnd(6.28), fq: rnd(1.5, 3), amp: Math.min(30, (lvl - 1) * 8) });
    }
    G.foods = G.foods.filter((f) => {
      f.y -= f.vy * dt; f.x = f.x0 + Math.sin(G.t * f.fq + f.ph) * f.amp;
      if (((f.x - hx) / 68) ** 2 + ((f.y - hy) / 60) ** 2 < 1) { catchEat(f); return false; }
      if (f.y < GY + 14) { burst(f.x, GY, 7, ["#8bd17c", "#6fb765", "#b7e6a8"], 120, 300, [4, 8], [0.3, 0.6]); return false; }
      return true;
    });
    if (G.hunger <= 0) { G.hunger = 0; G.foods = []; finish(); }
  },
  render() {
    G.foods.forEach((f) => { const k = clamp(1 - (f.y - GY) / (TOP - GY), 0, 1); ell(f.x, GY - 8, 26 + 40 * k, 7 + 10 * k, TH.sh2); });
    const hunger = G.hunger, [hx, hy] = headPos(), hurt = G.hurt > 0, chewing = G.chew > 0;
    const mood = hurt ? "hurt" : chewing ? "happy" : hunger < 28 ? "sad" : "normal";
    const m = hurt ? 0.6 : chewing ? 0.12 + 0.5 * Math.abs(Math.sin(G.t * 16)) : G.mouth;
    panda(G.px, 0, 0.86 + 0.24 * hunger / 100, Math.min(1, Math.abs(G.vx) / SPEED), G.walk, G.lean, m, G.mouth, mood, lookAtFood(hx, hy), hunger > 35);
    G.foods.forEach((f) => drawItem(f.kind, f.x, f.y, 22 * Math.sin(G.t * 2.3 + f.ph)));
    particlesAndTexts();
    bar(-175, 284, 350, 30, G.dh / 100, "#ff4040", "#4cd964", "BELLY");
    say(-430, 287, "Score: " + G.score, 20, "#ffffff", "left"); say(430, 287, "Best: " + Math.max(BEST.catch, G.score), 20, "#ffe27a", "right");
    say(-430, 262, "Level " + G.level, 15, "#c9f5cf", "left");
    if (G.phase === "over") overPanel("GAME OVER", "The panda is too hungry...", "Score: " + G.score);
  },
};

// --------------------------------------------------------------- ROCK HOP --
const HX = -250;
const hop = {
  init() {
    Object.assign(S, { vy: 0, py: 0, air: false, obs: [], gi: [], sp: 1.2, speed: 380, dist: 0, inv: 0, walk: 0, bonus: 0, hint: 4,
      tufts: Array.from({ length: 36 }, () => [rnd(-460, 460), rnd(BOT + 10, HZ - 8)]) });
  },
  jump() {
    if (G.phase === "play" && !S.air) { S.air = true; S.vy = 820; burst(HX, GY, 8, ["#8bd17c", "#b7e6a8"], 140, 300, [4, 7], [0.3, 0.5]); }
  },
  update(dt) {
    checkTheme();
    S.hint = Math.max(0, S.hint - dt); G.px = HX;
    if (S.air) {
      S.py += S.vy * dt; S.vy -= 2300 * dt;
      if (S.py <= 0) { S.py = 0; S.vy = 0; S.air = false; burst(HX, GY, 6, ["#8bd17c", "#b7e6a8"], 120, 300, [4, 7], [0.3, 0.5]); }
    }
    G.mt = 0;
    if (G.phase !== "play") return;
    S.inv = Math.max(0, S.inv - dt);
    const lvl = 1 + Math.floor(S.dist / 1800); G.level = lvl;
    const sp = (S.speed = Math.min(760, 380 + 40 * (lvl - 1)));
    S.dist += sp * dt; if (!S.air) S.walk += sp * dt * 0.02;
    G.score = Math.floor(S.dist / 25) + S.bonus;
    S.tufts.forEach((tf) => {
      const depth = (HZ - tf[1]) / (HZ - BOT); tf[0] -= sp * dt * (0.3 + 0.9 * depth);
      if (tf[0] < -470) { tf[0] = 470 + rnd(40); tf[1] = rnd(BOT + 10, HZ - 8); }
    });
    S.sp -= dt;
    if (S.sp <= 0) {
      S.sp = Math.max(0.9, rnd(0.95, 1.7) - 0.05 * (lvl - 1));
      const r = Math.random(), x0 = 520;
      S.obs.push({ x: x0, ph: rnd(6) });
      if (r > 0.6) S.obs.push({ x: x0 + 78, ph: rnd(6) });
      if (r > 0.45) { const cx = x0 + (r > 0.6 ? 39 : 0), kind = choice(FOODS); for (let i = 0; i < 3; i++) S.gi.push({ kind, x: cx + (i - 1) * 52, y: GY + 205 + 30 * Math.sin(Math.PI * i / 2), ph: i }); }
    }
    for (const o of S.obs.slice()) {
      o.x -= sp * dt;
      if (Math.random() < dt * 9) burst(o.x + 24, GY + 4, 1, ["#8bd17c", "#b7e6a8", "#7fbf70"], 60, 200, [3, 6], [0.25, 0.5]);
      if (o.x < -520) S.obs.splice(S.obs.indexOf(o), 1);
      else if (S.inv <= 0 && Math.abs(o.x - HX) < 42 && S.py < 40) {
        S.obs.splice(S.obs.indexOf(o), 1); G.lives--; S.inv = 1.5; G.hurt = 0.7;
        floatText(HX, GY + 270, "Ouch!", "#ff6b5e"); burst(o.x, GY + 24, 16, ["#9aa0a8", "#c3c8ce", "#6f757d"], 260);
        if (G.lives <= 0) { finish(); return; }
      }
    }
    S.gi = S.gi.filter((g) => {
      g.x -= sp * dt;
      if (g.x < -520) return false;
      if (Math.hypot(g.x - HX, g.y - (GY + S.py + 130)) < 62) {
        S.bonus += 10; G.chew = 0.5; floatText(HX + 30, GY + S.py + 270, "+10", "#ffe27a");
        burst(g.x, g.y, 12, ["#ffe27a", "#ff8da0", "#9be08f", "#ffffff"], 220); return false;
      }
      return true;
    });
    G.mt = S.gi.some((g) => Math.abs(g.x - HX) < 170) ? 1 : 0;
  },
  render() {
    S.tufts.forEach((tf) => {
      const s = 0.4 + 0.9 * (HZ - tf[1]) / (HZ - BOT);
      ell(tf[0], tf[1], 20 * s, 6 * s, TH.tuft1); ell(tf[0] + 5 * s, tf[1] + 3 * s, 10 * s, 6 * s, TH.tuft2, 40); ell(tf[0] - 5 * s, tf[1] + 3 * s, 10 * s, 6 * s, TH.tuft2, 140);
    });
    S.obs.forEach((o) => ell(o.x, GY - 6, 56, 13, TH.sh2));
    if (!(S.inv > 0 && Math.floor(G.t * 16) % 2 === 0)) {
      const mood = G.hurt > 0 ? "hurt" : G.chew > 0 ? "happy" : "normal";
      panda(HX, S.py, 1, S.air ? 0 : 1, S.walk, 8, G.chew > 0 ? 0.6 : G.mouth, S.air ? 0.9 : 0.25, mood, [3, 1]);
    } else ell(HX, GY - 6, 200, 38, TH.sh1);
    S.obs.forEach((o) => drawItem("rock", o.x, GY + 24, 14 * Math.sin(G.t * 9 + o.ph)));
    S.gi.forEach((g) => drawItem(g.kind, g.x, g.y + 4 * Math.sin(G.t * 5 + g.ph), 0, 0.85));
    particlesAndTexts();
    hud(true, null, "Level " + G.level);
    if (S.hint > 0 && G.phase === "play") say(0, 60, "SPACE / UP / tap  =  JUMP!", 22, "#ffffff");
    if (G.phase === "over") overPanel("OUCH!", "The rocks got you...", "Score: " + G.score);
  },
  key(n) { if (n === "space" || n === "Up" || n === "w") hop.jump(); },
  press() { if (G.phase === "play") hop.jump(); },
};

// ----------------------------------------------------------- MUNCH MEMORY --
const PAD_COL = ["#4cb860", "#d9a45b", "#e04a3c", "#f4b400"], PAD_ITEM = ["bamboo", "cookie", "apple", "honey"];
const PAD_X = [-210, -70, 70, 210], PAD_Y = 120, PAD_LABEL = ["<-  1", "UP  2", "DOWN  3", "->  4"];
const simon = {
  init() { Object.assign(S, { seq: [rint(0, 3)], ph: "intro", tm: 0, i: 0, idx: 0, lit: -1, flash: -1, flashT: 0, round: 1, lx: 0 }); },
  update(dt) {
    G.px = 0; S.tm += dt; S.flashT -= dt;
    const spd = Math.max(0.55, 1 - 0.04 * (S.round - 1));
    if (G.phase !== "play") { S.lit = -1; G.mt = 0; return; }
    if (S.ph === "intro") { if (S.tm > 0.9) { S.ph = "show"; S.i = 0; S.tm = 0; } }
    else if (S.ph === "show") {
      const on = 0.5 * spd, off = 0.22 * spd;
      if (S.tm < on) S.lit = S.seq[S.i];
      else if (S.tm < on + off) S.lit = -1;
      else { S.i++; S.tm = 0; S.lit = -1; if (S.i >= S.seq.length) { S.ph = "input"; S.idx = 0; } }
    } else if (S.ph === "input") S.lit = S.flashT > 0 ? S.flash : -1;
    else if (S.ph === "cheer") { S.lit = -1; if (S.tm > 1) { S.ph = "show"; S.i = 0; S.tm = 0; } }
    const tx = S.lit >= 0 ? PAD_X[S.lit] : 0;
    S.lx += (clamp(tx / 100, -1, 1) * 3.5 - S.lx) * Math.min(1, dt * 10);
    G.mt = S.lit >= 0 && S.ph === "show" ? 1 : 0;
  },
  press(i) {
    if (S.ph !== "input" || G.phase !== "play") return;
    S.flash = i; S.flashT = 0.28;
    if (i === S.seq[S.idx]) {
      S.idx++; burst(PAD_X[i], PAD_Y, 8, [PAD_COL[i], "#ffffff"], 180);
      if (S.idx === S.seq.length) {
        G.score += 10 * S.seq.length; G.chew = 1; floatText(0, 40, "Yum! +" + 10 * S.seq.length, "#ffe27a");
        S.seq.push(rint(0, 3)); S.round++; G.level = S.round; S.ph = "cheer"; S.tm = 0;
      }
    } else { floatText(PAD_X[i], PAD_Y + 60, "Oops!", "#ff6b5e"); finish(); }
  },
  render() {
    board(0, 118, 640, 170);
    for (let i = 0; i < 4; i++) {
      const x = PAD_X[i], y = PAD_Y, lit = S.lit === i, col = PAD_COL[i];
      if (lit) [[190, 0.25], [165, 0.4], [145, 0.55]].forEach(([rr, kk]) => ell(x, y - 2, rr, rr * 0.5, mix("#8b5a33", col, kk)));
      ell(x, y - 8, 150, 74, mix(col, "#000000", 0.55));
      ell3d(x, y, 140, 70, lit ? mix(col, "#ffffff", 0.4) : mix(col, "#000000", 0.12));
      drawItem(PAD_ITEM[i], x, y + (lit ? 14 + 10 * Math.abs(Math.sin(G.t * 14)) : 8), 0, 1.2);
      say(x, 20, PAD_LABEL[i], 12, "#ffffff");
    }
    const mood = G.chew > 0 ? "happy" : G.phase === "over" ? "sad" : "normal";
    const m = G.chew > 0 ? 0.12 + 0.5 * Math.abs(Math.sin(G.t * 16)) : G.mouth;
    panda(0, -34, 1, 0, 0, 0, m, G.mouth, mood, [S.lx, 3]);
    particlesAndTexts(); hud(false, null, "Round " + S.round);
    if (G.phase === "play") say(0, 220, { intro: "Get ready...", show: "Watch!", input: "Your turn!", cheer: "Great!" }[S.ph], 24, "#ffffff");
    else overPanel("WRONG SNACK!", "You reached round " + S.round, "Score: " + G.score);
  },
  key(n) { const pad = { Left: 0, Up: 1, Down: 2, Right: 3, 1: 0, 2: 1, 3: 2, 4: 3 }[n]; if (pad !== undefined) simon.press(pad); },
  pointer(x, y) { for (let i = 0; i < 4; i++) if (Math.abs(x - PAD_X[i]) < 72 && Math.abs(y - PAD_Y) < 45) simon.press(i); },
};
