/* =========================================================
   STONIC PARTICLE HOLOGRAM — live particle avatar
   v2.0 — replaces the static portrait (PR #84)
   - Female bust formed from thousands of additive-blended
     particles (canvas 2D, no WebGL needed).
   - No drawn face: a white-hot luminous core glows where
     the face would be ("luminous mask" effect).
   - Voice-reactive via the shared TTS AnalyserNode exposed
     by ui/static/js/modules/voice_assistant.js as
     window.__stonicVoice = { analyser, dataArray }.
     Falls back gracefully to calm idle shimmer.
   - CORE / FEMALE form toggle (like stonicai.com hero).
   - Live widgets poll existing backend endpoints
     (same-origin, same auth model as the dashboard).
   ========================================================= */
(function () {
  "use strict";

  var stage = document.getElementById("stonic-avatar-stage");
  var canvas = document.getElementById("stonic-hologram");
  if (!stage || !canvas) return;
  var ctx = canvas.getContext("2d");

  var reducedMotion = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------------- Voice level (shared TTS analyser) ---------------- */
  var smoothLevel = 0;
  var speaking = false;
  var speakingFrames = 0;
  var tmpBuf = null;

  function readVoiceLevel() {
    try {
      var v = window.__stonicVoice;
      if (v && v.analyser && v.dataArray) {
        if (!tmpBuf || tmpBuf.length !== v.dataArray.length) {
          tmpBuf = new Uint8Array(v.dataArray.length);
        }
        v.analyser.getByteFrequencyData(tmpBuf);
        var sum = 0;
        for (var i = 0; i < tmpBuf.length; i++) sum += tmpBuf[i];
        return Math.min(1, sum / tmpBuf.length / 255 / 0.55);
      }
    } catch (e) {}
    return 0;
  }

  /* ---------------- Canvas sizing ---------------- */
  var W = 0, H = 0;
  function resize() {
    var r = canvas.getBoundingClientRect();
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    W = Math.max(1, Math.floor(r.width * dpr));
    H = Math.max(1, Math.floor(r.height * dpr));
    canvas.width = W;
    canvas.height = H;
  }
  window.addEventListener("resize", resize);

  /* ---------------- Helpers ---------------- */
  function rnd(a, b) { return a + Math.random() * (b - a); }
  function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

  /* ---------------- Silhouette samplers (normalized 0..1) ----------------
     Bust: head ellipse, neck, shoulders/torso, hair masses flowing
     down both sides. The face ellipse stays EMPTY — the luminous
     core is drawn there instead. */
  var FACE = { cx: 0.5, cy: 0.30, rx: 0.075, ry: 0.095 };

  function inFace(x, y) {
    var dx = (x - FACE.cx) / FACE.rx, dy = (y - FACE.cy) / FACE.ry;
    return dx * dx + dy * dy < 1;
  }

  function sampleHead() {
    for (var i = 0; i < 10; i++) {
      var x = rnd(0.355, 0.645), y = rnd(0.125, 0.475);
      var dx = (x - 0.5) / 0.115, dy = (y - 0.30) / 0.150;
      var d = dx * dx + dy * dy;
      if (d <= 1 && !inFace(x, y) && Math.random() < 1 - d * 0.5)
        return { x: x, y: y, kind: "head" };
    }
    return { x: 0.42, y: 0.24, kind: "head" };
  }

  function sampleNeck() {
    var y = rnd(0.44, 0.545);
    var hw = 0.034 + (y - 0.44) * 0.20; // widens downward
    return { x: 0.5 + rnd(-1, 1) * hw, y: y, kind: "neck" };
  }

  function sampleTorso() {
    for (var i = 0; i < 10; i++) {
      var y = rnd(0.52, 0.93);
      var s = (y - 0.52) / 0.41;
      s = s * s * (3 - 2 * s); // smoothstep
      var hw = 0.085 + 0.265 * s;
      var x = 0.5 + rnd(-1, 1) * hw;
      var edge = Math.abs(x - 0.5) / hw;
      if (Math.random() < 1 - edge * edge * 0.65)
        return { x: x, y: y, kind: "torso" };
    }
    return { x: 0.5, y: 0.7, kind: "torso" };
  }

  // Quadratic bezier point
  function qbez(p0, p1, p2, t) {
    var u = 1 - t;
    return {
      x: u * u * p0.x + 2 * u * t * p1.x + t * t * p2.x,
      y: u * u * p0.y + 2 * u * t * p1.y + t * t * p2.y
    };
  }
  function qbezN(p0, p1, p2, t) { // normal
    var dx = 2 * (1 - t) * (p1.x - p0.x) + 2 * t * (p2.x - p1.x);
    var dy = 2 * (1 - t) * (p1.y - p0.y) + 2 * t * (p2.y - p1.y);
    var l = Math.hypot(dx, dy) || 1;
    return { x: -dy / l, y: dx / l };
  }

  var HAIR_L = { p0: { x: 0.415, y: 0.150 }, p1: { x: 0.300, y: 0.450 }, p2: { x: 0.345, y: 0.905 } };
  var HAIR_R = { p0: { x: 0.585, y: 0.150 }, p1: { x: 0.700, y: 0.450 }, p2: { x: 0.655, y: 0.905 } };

  function sampleHair(side) {
    var C = side < 0 ? HAIR_L : HAIR_R;
    var t = Math.pow(Math.random(), 0.85);
    var pt = qbez(C.p0, C.p1, C.p2, t);
    var n = qbezN(C.p0, C.p1, C.p2, t);
    var w = 0.048 * (0.7 + 0.6 * t); // widens toward tips
    var off = rnd(-1, 1) * w;
    if (Math.random() > 1 - Math.abs(off) / w * 0.5) off *= 0.5;
    return {
      x: pt.x + n.x * off, y: pt.y + n.y * off,
      kind: "hair", side: side, t0: t, off: off,
      curve: C
    };
  }

  function sampleHairBack() {
    for (var i = 0; i < 8; i++) {
      var x = rnd(0.33, 0.67), y = rnd(0.08, 0.36);
      var dx = (x - 0.5) / 0.155, dy = (y - 0.22) / 0.135;
      var d = dx * dx + dy * dy;
      if (d <= 1 && !inFace(x, y) && Math.random() < 1 - d * 0.45)
        return { x: x, y: y, kind: "hairback" };
    }
    return { x: 0.5, y: 0.18, kind: "hairback" };
  }

  /* ---------------- Particle field ---------------- */
  var PALETTES = {
    head:   [[34, 211, 238], [34, 211, 238], [125, 211, 252], [59, 130, 246]],
    neck:   [[34, 211, 238], [59, 130, 246]],
    torso:  [[34, 211, 238], [59, 130, 246], [34, 211, 238], [167, 139, 250]],
    hair:   [[34, 211, 238], [59, 130, 246], [34, 211, 238], [14, 116, 144]],
    hairback:[[59, 130, 246], [34, 211, 238], [30, 64, 175]],
    dust:   [[148, 197, 255], [167, 139, 250]]
  };

  function pick(pal) { return pal[(Math.random() * pal.length) | 0]; }

  var parts = [];
  function addParticle(home, kind) {
    parts.push({
      hx: home.x, hy: home.y,   // home (normalized)
      px: home.x, py: home.y,   // current (normalized, lerps to target)
      kind: kind,
      extra: home,              // hair curve params etc.
      r: rnd(0.9, 2.6),         // device px base radius
      col: pick(PALETTES[kind] || PALETTES.head),
      baseA: rnd(0.35, 0.95),
      ph: rnd(0, Math.PI * 2),  // drift phase
      ph2: rnd(0, Math.PI * 2),
      sp: rnd(0.25, 0.7),       // drift speed
      tw: rnd(0.8, 2.6),        // twinkle speed
      amp: rnd(0.0015, 0.0045)  // drift amplitude (normalized)
    });
  }

  function buildFemale() {
    parts = [];
    var i;
    for (i = 0; i < 700; i++) addParticle(sampleHead(), "head");
    for (i = 0; i < 200; i++) addParticle(sampleNeck(), "neck");
    for (i = 0; i < 800; i++) addParticle(sampleTorso(), "torso");
    for (i = 0; i < 300; i++) addParticle(sampleHairBack(), "hairback");
    for (i = 0; i < 340; i++) addParticle(sampleHair(-1), "hair");
    for (i = 0; i < 340; i++) addParticle(sampleHair(1), "hair");
    // dim hair-back layer
    for (i = 0; i < parts.length; i++)
      if (parts[i].kind === "hairback") parts[i].baseA *= 0.55;
  }

  var dust = [];
  function buildDust() {
    dust = [];
    for (var i = 0; i < 130; i++) {
      dust.push({
        x: Math.random(), y: Math.random(),
        r: rnd(0.5, 1.4),
        vy: rnd(0.00004, 0.00016),
        ph: rnd(0, Math.PI * 2),
        tw: rnd(0.4, 1.2),
        col: pick(PALETTES.dust),
        a: rnd(0.10, 0.35)
      });
    }
  }

  /* ---------------- Soft sprites (pre-rendered glow dots) ---------------- */
  function makeSprite(r, g, b) {
    var c = document.createElement("canvas");
    c.width = c.height = 48;
    var g2 = c.getContext("2d");
    var grad = g2.createRadialGradient(24, 24, 0, 24, 24, 24);
    grad.addColorStop(0, "rgba(255,255,255,0.95)");
    grad.addColorStop(0.25, "rgba(" + r + "," + g + "," + b + ",0.75)");
    grad.addColorStop(0.6, "rgba(" + r + "," + g + "," + b + ",0.22)");
    grad.addColorStop(1, "rgba(" + r + "," + g + "," + b + ",0)");
    g2.fillStyle = grad;
    g2.fillRect(0, 0, 48, 48);
    return c;
  }
  var SPRITES = {
    cyan: makeSprite(34, 211, 238),
    blue: makeSprite(59, 130, 246),
    violet: makeSprite(167, 139, 250),
    white: makeSprite(235, 245, 255)
  };
  function spriteFor(col) {
    if (col[0] === 167) return SPRITES.violet;
    if (col[0] === 59 || col[0] === 30 || col[0] === 14) return SPRITES.blue;
    if (col[0] === 235 || col[0] === 125) return SPRITES.white;
    return SPRITES.cyan;
  }

  /* ---------------- Form modes ---------------- */
  var form = "female"; // 'female' | 'core'
  var CORE_C = { x: 0.5, y: 0.46 };

  function targetFor(p, t, level) {
    var tx, ty;
    if (form === "core") {
      // swirling particle core
      if (p.coreU === undefined) {
        p.coreU = Math.random();
        p.coreTh = rnd(0, Math.PI * 2);
        p.coreR = Math.sqrt(Math.random());
      }
      var th = p.coreTh + t * 0.12 * (1 - p.coreU * 0.6);
      var rr = (p.coreU < 0.28 ? 0.075 : 0.21) * p.coreR;
      tx = CORE_C.x + Math.cos(th) * rr;
      ty = CORE_C.y + Math.sin(th) * rr * 1.15;
    } else if (p.kind === "hair" && p.extra && p.extra.curve) {
      // flowing hair: travel down the strand, wrap around
      var flow = 0.010 * (1 + level * 2.2);
      var s = (p.extra.t0 + t * flow) % 1;
      var pt = qbez(p.extra.curve.p0, p.extra.curve.p1, p.extra.curve.p2, s);
      var n = qbezN(p.extra.curve.p0, p.extra.curve.p1, p.extra.curve.p2, s);
      tx = pt.x + n.x * p.extra.off;
      ty = pt.y + n.y * p.extra.off;
    } else {
      tx = p.hx; ty = p.hy;
    }
    // gentle noise drift
    var a = reducedMotion ? 0 : p.amp;
    tx += Math.sin(t * p.sp + p.ph) * a;
    ty += Math.cos(t * p.sp * 0.8 + p.ph2) * a;
    return { x: tx, y: ty };
  }

  /* ---------------- Face core (luminous mask) ---------------- */
  function drawFaceCore(t, level) {
    var cx = FACE.cx * W, cy = FACE.cy * H;
    var pulse = 1 + 0.08 * Math.sin(t * 2.2) + level * 0.9;
    var rOuter = Math.min(W, H) * 0.105 * pulse;
    var rMid = Math.min(W, H) * 0.062 * pulse;
    var rHot = Math.min(W, H) * 0.030 * (1 + level * 0.7);

    var g = ctx.createRadialGradient(cx, cy, 0, cx, cy, rOuter);
    g.addColorStop(0, "rgba(220,245,255," + (0.55 + level * 0.35).toFixed(3) + ")");
    g.addColorStop(0.35, "rgba(125,211,252," + (0.38 + level * 0.30).toFixed(3) + ")");
    g.addColorStop(0.7, "rgba(34,211,238," + (0.16 + level * 0.20).toFixed(3) + ")");
    g.addColorStop(1, "rgba(34,211,238,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, rOuter, 0, Math.PI * 2); ctx.fill();

    g = ctx.createRadialGradient(cx, cy, 0, cx, cy, rMid);
    g.addColorStop(0, "rgba(255,255,255," + (0.85 + level * 0.15).toFixed(3) + ")");
    g.addColorStop(0.6, "rgba(224,242,254,0.55)");
    g.addColorStop(1, "rgba(224,242,254,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, rMid, 0, Math.PI * 2); ctx.fill();

    g = ctx.createRadialGradient(cx, cy, 0, cx, cy, rHot);
    g.addColorStop(0, "rgba(255,255,255,1)");
    g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, rHot, 0, Math.PI * 2); ctx.fill();
  }

  /* ---------------- Main loop ---------------- */
  var running = true;
  var t0 = performance.now();

  function frame(now) {
    if (!running) return;
    requestAnimationFrame(frame);
    var t = (now - t0) / 1000;

    // voice smoothing (fast attack, slow release)
    var target = readVoiceLevel();
    var rate = target > smoothLevel ? 0.35 : 0.08;
    smoothLevel += (target - smoothLevel) * rate;
    if (smoothLevel < 0.004) smoothLevel = 0;
    var level = smoothLevel;

    stage.style.setProperty("--voice-level", level.toFixed(3));
    var isSpeaking = level > 0.06;
    if (isSpeaking) speakingFrames++; else speakingFrames = 0;
    var shouldSpeak = speakingFrames > 2;
    if (shouldSpeak !== speaking) {
      speaking = shouldSpeak;
      stage.classList.toggle("speaking", speaking);
      var badge = document.getElementById("core-status");
      if (badge) badge.textContent = speaking ? "STONIC_SPEAKING" : "NEURAL_NET_STABLE";
    }

    ctx.clearRect(0, 0, W, H);
    ctx.globalCompositeOperation = "lighter";

    // breathing
    var br = reducedMotion ? 1 : 1 + 0.018 * Math.sin(t * 1.047);
    var bcx = 0.5, bcy = 0.55;

    var bright = 1 + level * 2.0;
    var sizeMul = 1 + level * 0.8;

    // starfield dust (behind)
    var i, d, p, tg, px, py, al, sz, spr;
    for (i = 0; i < dust.length; i++) {
      d = dust[i];
      d.y -= d.vy * (reducedMotion ? 0 : 1);
      if (d.y < -0.02) { d.y = 1.02; d.x = Math.random(); }
      al = d.a * (0.5 + 0.5 * Math.abs(Math.sin(t * d.tw + d.ph)));
      spr = spriteFor(d.col);
      sz = d.r * 5;
      ctx.globalAlpha = Math.min(1, al);
      ctx.drawImage(spr, d.x * W - sz / 2, d.y * H - sz / 2, sz, sz);
    }

    // bust particles
    for (i = 0; i < parts.length; i++) {
      p = parts[i];
      tg = targetFor(p, t, level);
      // ease toward target (gives silky mode morphing)
      p.px += (tg.x - p.px) * 0.08;
      p.py += (tg.y - p.py) * 0.08;
      px = bcx + (p.px - bcx) * br;
      py = bcy + (p.py - bcy) * br;
      al = p.baseA * (0.45 + 0.55 * Math.abs(Math.sin(t * p.tw + p.ph))) * bright;
      if (al > 1) al = 1;
      sz = p.r * 5.2 * sizeMul;
      spr = spriteFor(p.col);
      ctx.globalAlpha = al;
      ctx.drawImage(spr, px * W - sz / 2, py * H - sz / 2, sz, sz);
    }
    ctx.globalAlpha = 1;

    // luminous face core (female form only)
    if (form === "female") drawFaceCore(t, level);
    else {
      // core form: hot center where the orb heart is
      var ccx = CORE_C.x * W, ccy = CORE_C.y * H;
      var cr = Math.min(W, H) * 0.05 * (1 + level * 1.1);
      var g = ctx.createRadialGradient(ccx, ccy, 0, ccx, ccy, cr * 3);
      g.addColorStop(0, "rgba(255,255,255," + (0.7 + level * 0.3).toFixed(3) + ")");
      g.addColorStop(0.4, "rgba(125,211,252,0.4)");
      g.addColorStop(1, "rgba(34,211,238,0)");
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(ccx, ccy, cr * 3, 0, Math.PI * 2); ctx.fill();
    }

    ctx.globalCompositeOperation = "source-over";
  }

  /* ---------------- Form toggle ---------------- */
  function setForm(next) {
    if (next !== "core" && next !== "female") return;
    form = next;
    var btns = stage.querySelectorAll(".avatar-form-toggle button");
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      if (b.getAttribute("data-form") === next) b.classList.add("active");
      else b.classList.remove("active");
    }
  }
  stage.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest(".avatar-form-toggle button") : null;
    if (b) setForm(b.getAttribute("data-form"));
  });

  /* ---------------- Boot ---------------- */
  resize();
  buildFemale();
  buildDust();
  // start particles at their homes (no initial morph)
  for (var i = 0; i < parts.length; i++) {
    var tg0 = targetFor(parts[i], 0, 0);
    parts[i].px = tg0.x; parts[i].py = tg0.y;
  }
  document.addEventListener("visibilitychange", function () {
    running = !document.hidden;
    if (running) requestAnimationFrame(frame);
  });
  // default form from markup
  var activeBtn = stage.querySelector(".avatar-form-toggle button.active");
  if (activeBtn) form = activeBtn.getAttribute("data-form") || "female";
  requestAnimationFrame(frame);

  /* =========================================================
     LIVE WIDGETS (unchanged behavior from avatar.js v1)
     ========================================================= */
  function el(id) { return document.getElementById(id); }

  async function fetchJSON(path) {
    var res = await fetch(path, { credentials: "same-origin" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    return res.json();
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function offlineHTML(msg) {
    return '<div class="widget-offline">' + esc(msg || "waiting for Stonic…") + "</div>";
  }

  async function refreshAudit() {
    var box = el("widget-audit-body");
    if (!box) return;
    try {
      var data = await fetchJSON("/api/autonomy/audit?limit=12");
      var items = data.items || data.audit || data.entries || (Array.isArray(data) ? data : []);
      if (!items.length) { box.innerHTML = offlineHTML("no decisions yet — she is listening"); return; }
      box.innerHTML = items.slice(0, 12).map(function (it) {
        var ts = it.timestamp || it.time || "";
        var t = ts ? new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "";
        var dec = (it.decision || it.verdict || "").toString().toLowerCase();
        var cls = dec.indexOf("act") === 0 ? "audit-decision-act" : "audit-decision-nothing";
        var reason = it.reasoning || it.reason || it.summary || "";
        return '<div class="audit-item"><span class="audit-time">' + esc(t) + '</span>' +
          '<span class="' + cls + '">' + esc(it.decision || it.verdict || "?") + "</span>" +
          (reason ? '<span class="audit-reason">' + esc(String(reason).slice(0, 110)) + "</span>" : "") +
          "</div>";
      }).join("");
    } catch (e) {
      box.innerHTML = offlineHTML();
    }
  }

  var thoughtIdx = 0;
  async function refreshThoughts() {
    var box = el("widget-thoughts-body");
    if (!box) return;
    try {
      var data = await fetchJSON("/api/mindstream/thoughts?limit=8");
      var items = data.thoughts || data.items || (Array.isArray(data) ? data : []);
      if (!items.length) { box.innerHTML = offlineHTML("quiet mind…"); return; }
      var texts = items.map(function (t) {
        return typeof t === "string" ? t : t.thought || t.text || t.content || "";
      }).filter(Boolean);
      if (!texts.length) { box.innerHTML = offlineHTML("quiet mind…"); return; }
      thoughtIdx = thoughtIdx % texts.length;
      box.classList.add("fading");
      setTimeout(function () {
        box.innerHTML = '<span class="thought-prefix">✦</span><span>' + esc(texts[thoughtIdx]) + "</span>";
        box.classList.remove("fading");
        thoughtIdx++;
      }, 380);
    } catch (e) {
      box.innerHTML = offlineHTML();
    }
  }

  async function refreshIdeas() {
    var box = el("widget-ideas-body");
    if (!box) return;
    try {
      var data = await fetchJSON("/api/ideas/morning");
      var items = data.ideas || data.items || (Array.isArray(data) ? data : []);
      if (!items.length) { box.innerHTML = offlineHTML("no dreams yet — check back in the morning"); return; }
      box.innerHTML = items.slice(0, 6).map(function (it) {
        var t = typeof it === "string" ? it : it.idea || it.text || it.title || "";
        return '<div class="idea-item">' + esc(String(t).slice(0, 140)) + "</div>";
      }).join("");
    } catch (e) {
      box.innerHTML = offlineHTML();
    }
  }

  async function refreshStats() {
    var box = el("widget-stats-body");
    if (!box) return;
    try {
      var data = await fetchJSON("/api/autonomy/status");
      var d = data.status || data;
      function num() {
        for (var i = 0; i < arguments.length; i++) {
          var v = d[arguments[i]];
          if (typeof v === "number") return v;
          if (typeof v === "string" && v !== "") return v;
        }
        return "—";
      }
      function uptime() {
        var s = d.uptime_seconds || d.uptimeSeconds || d.uptime;
        if (typeof s === "number") {
          var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
          return h > 0 ? h + "h " + m + "m" : m + "m";
        }
        return s || "—";
      }
      function stat(v, l) {
        return '<div class="hud-stat"><div class="stat-val">' + esc(v) + '</div><div class="stat-label">' + l + "</div></div>";
      }
      box.innerHTML =
        '<div class="hud-stats">' +
        stat(num("decisions_today", "decisionsToday", "decisions"), "DECISIONS") +
        stat(num("actions_today", "actionsToday", "actions"), "ACTIONS") +
        stat(num("thoughts_today", "thoughtsToday", "thoughts"), "THOUGHTS") +
        stat(uptime(), "UPTIME") +
        "</div>";
    } catch (e) {
      box.innerHTML = offlineHTML();
    }
  }

  function refreshAll() {
    refreshAudit();
    refreshIdeas();
    refreshStats();
  }

  if (el("widget-audit-body")) {
    refreshAll();
    refreshThoughts();
    setInterval(refreshAll, 15000);
    setInterval(refreshThoughts, 7000);
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) refreshAll();
    });
  }
})();
