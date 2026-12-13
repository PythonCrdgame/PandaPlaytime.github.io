// Panda Playtime - Control Room.  Talks to the Python game over its local HTTP API:
//   GET  /api/state    live game state (polled 4x per second)
//   GET  /api/scores   persistent high-score tables
//   GET  /api/info     game / species / food lists
//   POST /api/command  {cmd, value}  -> queued and executed by the Python game
"use strict";

const $ = (id) => document.getElementById(id);
const EMOJI = {bamboo:"🎋", apple:"🍎", cookie:"🍪", honey:"🍯", peach:"🍑", berry:"🫐",
               cupcake:"🧁", watermelon:"🍉", chili:"🌶️", rock:"🪨"};
const SPECIES_COL = [   // mirrors the colours used by the Python game
  {body:"#f6f6f6", head:"#f9f9f9", limb:"#2a2a30", ear:"#2a2a30", earIn:"#5b606a", patch:"#2a2a30", nose:"#222", muzzle:"#eee", line:"#fff", red:false},
  {body:"#efdcb5", head:"#f3e4c2", limb:"#6b4426", ear:"#6b4426", earIn:"#b08a62", patch:"#6b4426", nose:"#3a2414", muzzle:"#fbf1da", line:"#fff4dc", red:false},
  {body:"#c9561f", head:"#d4602a", limb:"#2b1b14", ear:"#c9561f", earIn:"#fff", patch:"#3a2016", nose:"#1a1a1a", muzzle:"#fff", line:"#2b1b14", red:true},
];

let info = null, state = null, scores = {}, failures = 0, activeTab = null, happyUntil = 0, lastScore = 0, lastPhase = "";

async function api(path, opts) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 1500);
  try {
    const r = await fetch(path, Object.assign({signal: ctl.signal, cache: "no-store"}, opts));
    return await r.json();
  } finally { clearTimeout(timer); }
}

function send(cmd, value) {
  return api("/api/command", {method: "POST", headers: {"Content-Type": "application/json"},
                              body: JSON.stringify({cmd, value})}).catch(() => {});
}

// ---------------------------------------------------------------- UI setup --
async function init() {
  while (!info) {
    try { info = await api("/api/info"); } catch (e) { await new Promise(r => setTimeout(r, 1000)); }
  }
  $("games").innerHTML = "";
  info.games.forEach((g) => {
    const b = document.createElement("button");
    b.className = "game"; b.dataset.game = g.id;
    b.innerHTML = `${g.name}<small>${g.desc}</small>`;
    b.onclick = () => send("start", g.id);
    $("games").appendChild(b);
  });
  $("species").innerHTML = "";
  info.species.forEach((name, i) => {
    const b = document.createElement("button");
    b.textContent = name; b.dataset.sp = i;
    b.onclick = () => send("species", i);
    $("species").appendChild(b);
  });
  $("foods").innerHTML = "";
  info.foods.forEach((f) => {
    const b = document.createElement("button");
    b.textContent = EMOJI[f] || f; b.title = f;
    b.onclick = () => send("feed", f);
    $("foods").appendChild(b);
  });
  document.querySelectorAll("[data-cmd]").forEach((b) => b.onclick = () => send(b.dataset.cmd));
  $("btnMenu").onclick = () => send("menu");
  $("btnRestart").onclick = () => send("restart");
  $("nameForm").onsubmit = (e) => { e.preventDefault(); send("name", $("name").value.trim()); };
  $("tabs").innerHTML = "";
  info.games.filter(g => g.id !== "play").forEach((g, i) => {
    const b = document.createElement("button");
    b.textContent = g.name; b.dataset.tab = g.id;
    b.onclick = () => { activeTab = g.id; renderScores(); };
    $("tabs").appendChild(b);
    if (i === 0 && !activeTab) activeTab = g.id;
  });
  loadScores();
  setInterval(poll, 250);
  setInterval(loadScores, 4000);
  requestAnimationFrame(animate);
}

// ------------------------------------------------------------------ polling --
async function poll() {
  try {
    const s = await api("/api/state");
    failures = 0;
    onState(s);
  } catch (e) {
    if (++failures >= 3) { $("conn").className = "badge off"; $("conn").textContent = "offline"; $("offline").hidden = false; }
  }
}

function onState(s) {
  state = s;
  $("conn").className = "badge on"; $("conn").textContent = "connected"; $("offline").hidden = true;
  if (s.score > lastScore) happyUntil = performance.now() + 1100;
  lastScore = s.score;
  if (s.phase === "over" && lastPhase !== "over") { loadScores(); if (s.scene in scores) activeTab = s.scene; }
  lastPhase = s.phase;

  const g = info.games.find(x => x.id === s.scene);
  $("sceneName").textContent = g ? g.name : "Main menu";
  $("phase").textContent = s.phase === "over" ? "game over" : (s.scene === "menu" ? "menu" : "playing");
  $("score").textContent = s.score;
  const extra = [];
  extra.push(s.species_name + " · " + s.theme);
  if (["hop", "pop"].includes(s.scene)) extra.push("lives " + s.lives);
  if (["catch", "hop"].includes(s.scene)) extra.push("level " + s.level);
  if (s.scene === "simon") extra.push("round " + s.round);
  if (s.scene === "pop") extra.push("fed " + s.fed);
  if (s.scene === "pairs") extra.push(`${s.pairs}/6 pairs · ${s.moves} moves · ${s.time}s`);
  $("extra").textContent = extra.join("  ·  ");

  const showBelly = s.belly !== undefined, showJoy = s.joy !== undefined;
  $("bellyBox").hidden = !showBelly; $("joyBox").hidden = !showJoy;
  if (showBelly) $("belly").style.width = Math.max(0, Math.min(100, s.belly)) + "%";
  if (showJoy) $("joy").style.width = Math.max(0, Math.min(100, s.joy)) + "%";

  document.querySelectorAll("#games button").forEach(b => b.classList.toggle("active", b.dataset.game === s.scene));
  document.querySelectorAll("#species button").forEach(b => b.classList.toggle("active", +b.dataset.sp === s.species));
  document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("active", b.dataset.tab === activeTab));
  if (document.activeElement !== $("name")) $("name").value = s.player;
  document.querySelector("[data-cmd=dance]").classList.toggle("active", !!s.dance);
  document.querySelector("[data-cmd=sleep]").classList.toggle("active", !!s.sleep);
  document.querySelector("[data-cmd=ball]").classList.toggle("active", !!s.ball);

  $("race").hidden = !s.race;
  if (s.race) renderRace(s.race);
}

// -------------------------------------------------------------------- race --
function renderRace(r) {
  $("raceInfo").textContent = `Lap ${r.lap}/${r.laps} · place ${r.place}/4 · ${r.time}s · speed ${Math.round(r.speed * 100)}%` +
                              (r.item ? ` · item: ${r.item}` : "");
  $("bars").innerHTML = r.racers.slice().sort((a, b) => b.progress - a.progress).map(x =>
    `<div class="bar"><b style="color:${x.col}">${x.me ? "★ " : ""}${x.name}</b>
     <span class="t"><i style="width:${(x.progress * 100).toFixed(1)}%;background:${x.col}"></i></span></div>`).join("");
  const c = $("map"), ctx = c.getContext("2d");
  ctx.clearRect(0, 0, c.width, c.height);
  const pts = r.map.map(p => [c.width / 2 + p[0] * 1.9, c.height / 2 - p[1] * 1.9]);
  ctx.lineJoin = ctx.lineCap = "round";
  const trace = () => { ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); };
  ctx.strokeStyle = "#fff"; ctx.lineWidth = 15; trace(); ctx.stroke();
  ctx.strokeStyle = "#4a4f5c"; ctx.lineWidth = 11; trace(); ctx.stroke();
  ctx.fillStyle = "#fff"; ctx.fillRect(pts[0][0] - 5, pts[0][1] - 5, 10, 10);
  r.racers.forEach(x => {
    const p = pts[Math.min(pts.length - 1, Math.floor(x.lap * pts.length))];
    ctx.beginPath(); ctx.arc(p[0], p[1], x.me ? 9 : 7, 0, 7); ctx.fillStyle = "#fff"; ctx.fill();
    ctx.beginPath(); ctx.arc(p[0], p[1], x.me ? 6.5 : 4.5, 0, 7); ctx.fillStyle = x.col; ctx.fill();
  });
}

// ------------------------------------------------------------------ scores --
async function loadScores() {
  try { scores = await api("/api/scores"); renderScores(); } catch (e) { /* offline */ }
}
function renderScores() {
  const rows = (scores[activeTab] || []);
  $("rows").innerHTML = rows.length ? rows.map((e, i) =>
    `<tr><td>${i + 1}</td><td>${esc(e.name)}</td><td>${e.score}</td><td>${esc(e.date)}</td></tr>`).join("")
    : `<tr><td colspan="4" class="muted">No scores yet - go set one!</td></tr>`;
  document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("active", b.dataset.tab === activeTab));
}
function esc(s) { return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

// ------------------------------------------------------- live panda canvas --
function shade(hex, k) {   // k<0 darker, k>0 lighter
  const n = parseInt(hex.slice(1).length === 3 ? hex.slice(1).replace(/./g, "$&$&") : hex.slice(1), 16);
  const f = (v) => Math.round(k < 0 ? v * (1 + k) : v + (255 - v) * k);
  return `rgb(${f(n >> 16)},${f((n >> 8) & 255)},${f(n & 255)})`;
}
function ball(ctx, x, y, w, h, col, rot = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
  const g = ctx.createRadialGradient(-w * .2, -h * .25, 2, 0, 0, Math.max(w, h) * .6);
  g.addColorStop(0, shade(col, .55)); g.addColorStop(.5, col); g.addColorStop(1, shade(col, -.3));
  ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(0, 0, w / 2, h / 2, 0, 0, 7); ctx.fill(); ctx.restore();
}
function moodOf(s, now) {
  if (!s) return "normal";
  if (s.phase === "over") return "sad";
  if (s.sleep) return "sleep";
  if (s.spicy) return "spicy";
  if (s.belly !== undefined && s.belly < 25) return "sad";
  if (now < happyUntil || (s.joy !== undefined && s.joy > 75)) return "happy";
  return "normal";
}
function drawPanda(ctx, s, t) {
  const sp = SPECIES_COL[s ? s.species : 0] || SPECIES_COL[0];
  const mood = moodOf(s, performance.now());
  const dance = s && s.dance;
  const bob = Math.sin(t * (dance ? 9 : 3)) * (dance ? 9 : 3);
  const cx = 150 + (dance ? Math.sin(t * 3) * 14 : 0), by = 262;
  ctx.clearRect(0, 0, 300, 300);
  ctx.fillStyle = "#0006"; ctx.beginPath(); ctx.ellipse(cx, by + 4, 90, 14, 0, 0, 7); ctx.fill();
  if (sp.red) for (let i = 0; i < 8; i++) {                        // ringed tail
    const u = i / 7;
    ball(ctx, cx + 62 + u * 48, by - 30 - u * 100 + bob * .5 + 40 * u * u, 46 - 14 * u, 42 - 12 * u,
         i === 7 ? "#2b1b14" : (i % 2 ? "#7a3014" : "#d9662c"));
  }
  const fat = s && s.belly !== undefined ? 0.9 + 0.2 * Math.min(1, s.belly / 100) : 1;
  ball(ctx, cx, by - 62 + bob * .6, 128 * fat, 118, sp.body);                         // body
  [-1, 1].forEach((sg, i) => ball(ctx, cx + sg * 48 * fat, by - 22, 62, 50, sp.limb, -sg * .45));   // legs
  [-1, 1].forEach((sg, i) => {                                                      // arms
    const up = dance ? 0.5 + 0.5 * Math.sin(t * 9 + i * Math.PI) : 0;
    ball(ctx, cx + sg * 68 * fat, by - 80 + bob - up * 26, 38, 82, sp.limb, sg * (0.25 - up * .9));
  });
  const hx = cx, hy = by - 158 + bob;
  if (sp.red) [-1, 1].forEach(sg => {
    ctx.fillStyle = sp.ear; ctx.beginPath(); ctx.moveTo(hx + sg * 18, hy - 22); ctx.lineTo(hx + sg * 54, hy - 28); ctx.lineTo(hx + sg * 44, hy - 66); ctx.fill();
    ctx.fillStyle = sp.earIn; ctx.beginPath(); ctx.moveTo(hx + sg * 27, hy - 26); ctx.lineTo(hx + sg * 47, hy - 28); ctx.lineTo(hx + sg * 43, hy - 52); ctx.fill();
  }); else [-1, 1].forEach(sg => { ball(ctx, hx + sg * 50, hy - 42, 36, 36, sp.ear); ball(ctx, hx + sg * 50, hy - 42, 16, 16, sp.earIn); });
  ball(ctx, hx, hy, 118, 98, sp.head);                                              // head
  if (sp.red) [-1, 1].forEach(sg => ball(ctx, hx + sg * 36, hy + 12, 44, 34, "#fff", -sg * .4));
  else [-1, 1].forEach(sg => ball(ctx, hx + sg * 26, hy - 2, 36, 26, sp.patch, -sg * .66));
  [-1, 1].forEach(sg => {                                                           // eyes
    const ex = hx + sg * 24, ey = hy - 2;
    ctx.strokeStyle = sp.line; ctx.lineWidth = 3; ctx.lineCap = "round";
    if (mood === "happy") { ctx.beginPath(); ctx.arc(ex, ey + 2, 6, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); }
    else if (mood === "sleep") { ctx.beginPath(); ctx.arc(ex, ey - 2, 6, Math.PI * .1, Math.PI * .9); ctx.stroke(); }
    else {
      ctx.fillStyle = sp.red ? "#1a1a1a" : "#fff"; ctx.beginPath(); ctx.arc(ex, ey, sp.red ? 6 : 7, 0, 7); ctx.fill();
      ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(ex + 1, ey + 1, 4, 0, 7); ctx.fill();
      ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(ex + 3, ey - 1, 1.6, 0, 7); ctx.fill();
      if (mood === "sad" && Math.floor(t * 2) % 2) { ctx.fillStyle = "#8fd8ff"; ctx.beginPath(); ctx.ellipse(ex + sg * 4, ey + 14, 3, 5, 0, 0, 7); ctx.fill(); }
    }
  });
  ball(ctx, hx, hy + 24, sp.red ? 40 : 52, 32, mood === "spicy" ? "#ffb3a7" : sp.muzzle);   // muzzle
  ball(ctx, hx, hy + 14, 22, 15, sp.nose);
  ctx.strokeStyle = "#333"; ctx.lineWidth = 2.5;
  if (mood === "spicy" || (s && s.burp)) { ctx.fillStyle = "#4a0f1c"; ctx.beginPath(); ctx.ellipse(hx, hy + 36, 11, 12, 0, 0, 7); ctx.fill(); }
  else { const dir = mood === "sad" ? -1 : 1; [-1, 1].forEach(sg => { ctx.beginPath(); ctx.moveTo(hx, hy + 26);
        ctx.quadraticCurveTo(hx + sg * 8, hy + 26 + dir * 9, hx + sg * 15, hy + 24); ctx.stroke(); }); }
  if (mood !== "sad") [-1, 1].forEach(sg => { ctx.fillStyle = mood === "spicy" ? "#ff4a3d" : "#ffb6c6";
        ctx.beginPath(); ctx.ellipse(hx + sg * 40, hy + 20, 11, 7, 0, 0, 7); ctx.fill(); });
  hat(ctx, s && s.hat, hx, hy);
  if (mood === "sleep") { ctx.fillStyle = "#fff"; ctx.font = "bold 22px sans-serif"; ctx.fillText("Z", hx + 62, hy - 40 + Math.sin(t * 2) * 4); ctx.fillText("z", hx + 80, hy - 62); }
}
function hat(ctx, h, x, y) {
  if (!h || h === "none") return;
  ctx.save(); ctx.translate(x, y);
  if (h === "party") { ctx.fillStyle = "#ff5fa2"; ctx.beginPath(); ctx.moveTo(-14, -44); ctx.lineTo(20, -44); ctx.lineTo(10, -98); ctx.fill();
    ctx.fillStyle = "#ffe27a"; ctx.beginPath(); ctx.arc(10, -98, 7, 0, 7); ctx.fill(); }
  if (h === "crown") { ctx.fillStyle = "#ffcc33"; ctx.beginPath(); ctx.moveTo(-28, -44); ctx.lineTo(-28, -68); ctx.lineTo(-14, -54); ctx.lineTo(0, -76);
    ctx.lineTo(14, -54); ctx.lineTo(28, -68); ctx.lineTo(28, -44); ctx.fill(); ctx.fillStyle = "#e0245e"; ctx.beginPath(); ctx.arc(0, -52, 5, 0, 7); ctx.fill(); }
  if (h === "bow") { ctx.fillStyle = "#ff3b6b"; ctx.beginPath(); ctx.moveTo(34, -46); ctx.lineTo(58, -58); ctx.lineTo(58, -34); ctx.closePath();
    ctx.moveTo(34, -46); ctx.lineTo(10, -58); ctx.lineTo(10, -34); ctx.closePath(); ctx.fill(); }
  if (h === "glasses") { ctx.fillStyle = "#10203a"; ctx.strokeStyle = "#fff"; ctx.lineWidth = 3;
    [-24, 24].forEach(ex => { ctx.beginPath(); ctx.arc(ex, -2, 15, 0, 7); ctx.fill(); ctx.stroke(); });
    ctx.beginPath(); ctx.moveTo(-9, -2); ctx.lineTo(9, -2); ctx.stroke(); }
  if (h === "flower") { for (let i = 0; i < 6; i++) { ctx.fillStyle = "#ff8fc1"; ctx.beginPath();
      ctx.arc(-40 + Math.cos(i) * 9, -50 + Math.sin(i) * 9, 6, 0, 7); ctx.fill(); }
    ctx.fillStyle = "#ffd23f"; ctx.beginPath(); ctx.arc(-40, -50, 6, 0, 7); ctx.fill(); }
  ctx.restore();
}
function animate(ms) {
  drawPanda($("panda").getContext("2d"), state, ms / 1000);
  requestAnimationFrame(animate);
}

init();
