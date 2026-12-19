/* Panda Playtime - main loop, input (keyboard / mouse / touch), saved scores and page UI. */
SCENES = { menu, catch: catchGame, hop, simon, pop, pairs, race, play };

// ------------------------------------------------------------ saved data --
const SAVE_KEY = "pandaPlaytime.v1";
const SAVED = { player: "Panda Pro", species: 0, scores: {} };
function loadSave() {
  try {
    const d = JSON.parse(localStorage.getItem(SAVE_KEY) || "{}");
    if (typeof d.player === "string") SAVED.player = d.player.slice(0, 16);
    if (Number.isInteger(d.species)) G.species = ((d.species % SPECIES.length) + SPECIES.length) % SPECIES.length;
    if (d.scores && typeof d.scores === "object") GAMES.forEach((g) => {
      const rows = Array.isArray(d.scores[g.id]) ? d.scores[g.id].filter((r) => r && typeof r.score === "number") : [];
      if (g.id !== "play") { SAVED.scores[g.id] = rows.slice(0, 10); BEST[g.id] = rows.reduce((m, r) => Math.max(m, r.score), 0); }
    });
  } catch (e) { /* no storage available - the game still works, scores just aren't kept */ }
}
function persist() { try { localStorage.setItem(SAVE_KEY, JSON.stringify({ player: SAVED.player, species: G.species, scores: SAVED.scores })); } catch (e) {} }
function recordScore(game, score) {
  if (game === "play" || score <= 0) return;
  const rows = (SAVED.scores[game] = SAVED.scores[game] || []);
  rows.push({ name: SAVED.player, score: Math.floor(score), date: new Date().toISOString().slice(0, 10) });
  rows.sort((a, b) => b.score - a.score); rows.length = Math.min(rows.length, 10);
  BEST[game] = Math.max(BEST[game], Math.floor(score));
  persist(); renderScoresUI();
}

// ----------------------------------------------------------- page widgets --
const $ = (id) => document.getElementById(id);
let activeTab = "catch";
function uiSpecies() {
  document.querySelectorAll("#species button").forEach((b) => b.classList.toggle("active", +b.dataset.sp === G.species));
  persist();
}
function renderScoresUI() {
  const body = $("rows"); if (!body) return;
  const rows = SAVED.scores[activeTab] || [];
  body.innerHTML = rows.length ? rows.map((e, i) => `<tr><td>${i + 1}</td><td>${esc(e.name)}</td><td>${e.score}</td><td>${esc(e.date)}</td></tr>`).join("")
    : '<tr><td colspan="4" class="muted">No scores yet - go set one!</td></tr>';
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === activeTab));
}
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function buildUI() {
  const sp = $("species"); if (!sp) return;
  SPECIES.forEach((s, i) => { const b = document.createElement("button"); b.textContent = s.name; b.dataset.sp = i; b.onclick = () => setSpecies(i); sp.appendChild(b); });
  const tabs = $("tabs");
  GAMES.filter((g) => g.id !== "play").forEach((g) => { const b = document.createElement("button"); b.textContent = g.name; b.dataset.tab = g.id; b.onclick = () => { activeTab = g.id; renderScoresUI(); }; tabs.appendChild(b); });
  const nm = $("name"); nm.value = SAVED.player;
  nm.addEventListener("input", () => { SAVED.player = nm.value.trim().slice(0, 16) || "Panda Pro"; persist(); });
  $("btnMenu").onclick = () => onKey("Escape");
  $("btnFull").onclick = () => { const e = $("stage"); (document.fullscreenElement ? document.exitFullscreen() : e.requestFullscreen && e.requestFullscreen()); };
  $("btnReset").onclick = () => { if (confirm("Clear all saved high scores?")) { SAVED.scores = {}; GAMES.forEach((g) => (BEST[g.id] = 0)); persist(); renderScoresUI(); } };
  document.querySelectorAll(".vk").forEach((b) => {
    const k = b.dataset.key;
    b.addEventListener("pointerdown", (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); virtualKey(k, true); });
    ["pointerup", "pointercancel"].forEach((ev) => b.addEventListener(ev, () => virtualKey(k, false)));
  });
  uiSpecies(); renderScoresUI();
}

// ------------------------------------------------------------------ input --
const KEYMAP = { ArrowLeft: "Left", ArrowRight: "Right", ArrowUp: "Up", ArrowDown: "Down", " ": "space", Enter: "Return", Escape: "Escape" };
const down = new Set();
function onKey(n) {
  if (n === "Escape") { if (G.scene !== "menu") go("menu"); return; }
  if (G.scene === "menu") { menu.key(n); return; }
  if (G.phase === "over") { if (n === "space" || n === "Return") go(G.scene); return; }
  const sc = SCENES[G.scene]; if (sc.key) sc.key(n);
}
function virtualKey(n, isDown) { if (isDown) { if (!down.has(n)) { down.add(n); onKey(n); } } else down.delete(n); }
function worldPos(e) {
  const r = cv.getBoundingClientRect();
  return [(e.clientX - r.left) / r.width * W - W / 2, H / 2 - (e.clientY - r.top) / r.height * H];
}
function onPress(x, y) {
  if (G.scene === "menu") { menu.press(x, y); return; }
  if (G.scene === "play") { play.press(x, y); return; }
  if (G.phase === "over") { go(G.scene); return; }
  const sc = SCENES[G.scene];
  if (sc.pointer) sc.pointer(x, y); else if (sc.press) sc.press(x, y);
}

// ------------------------------------------------------------- main loop --
let cv, dpr = 1, lastT = 0;
function step(dt) {
  G.t += dt;
  keys.l = down.has("Left") || down.has("a"); keys.r = down.has("Right") || down.has("d"); keys.b = down.has("Down") || down.has("s");
  G.chew = Math.max(0, G.chew - dt); G.hurt = Math.max(0, G.hurt - dt); G.banner[1] = Math.max(0, G.banner[1] - dt);
  updateParticles(dt);
  SCENES[G.scene].update(dt);
  G.mouth += (G.mt - G.mouth) * Math.min(1, dt * 12);
}
function draw() {
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ox = 450; oy = 325;
  if (G.scene !== "race") ctx.drawImage(BGS[G.theme], 0, 0, W, H);
  SCENES[G.scene].render();
  renderBanner();
}
function frame(now) {
  const dt = Math.min(0.05, (now - lastT) / 1000 || 0.016); lastT = now;
  try { step(dt); draw(); } catch (err) { console.error(err); }
  requestAnimationFrame(frame);
}
function start() {
  cv = $("game");
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = W * dpr; cv.height = H * dpr;
  ctx = cv.getContext("2d");
  loadSave(); buildBackgrounds(); setTheme(0);
  go("menu"); buildUI();
  window.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    let n = KEYMAP[e.key] || e.key; if (n.length === 1) n = n.toLowerCase();
    if (["Left", "Right", "Up", "Down", "space"].includes(n) && (!e.target || e.target.tagName !== "INPUT")) e.preventDefault();
    if (e.target && e.target.tagName === "INPUT") return;
    if (e.repeat) return;
    if (!down.has(n)) { down.add(n); onKey(n); }
  });
  window.addEventListener("keyup", (e) => { let n = KEYMAP[e.key] || e.key; if (n.length === 1) n = n.toLowerCase(); down.delete(n); });
  window.addEventListener("blur", () => down.clear());
  cv.addEventListener("pointerdown", (e) => { e.preventDefault(); try { cv.setPointerCapture(e.pointerId); } catch (_) {} const [x, y] = worldPos(e); G.mx = x; G.my = y; G.down = true; onPress(x, y); });
  cv.addEventListener("pointermove", (e) => { const [x, y] = worldPos(e); G.mx = x; G.my = y; });
  const up = (e) => { const [x, y] = worldPos(e); G.down = false; if (G.scene === "play") play.release(x, y); };
  cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
  cv.addEventListener("pointerleave", () => { if (!G.down) { G.mx = 9999; G.my = 9999; } });
  requestAnimationFrame(frame);
}
if (typeof document !== "undefined" && document.getElementById && !window.__PANDA_TEST__) window.addEventListener("DOMContentLoaded", start);
