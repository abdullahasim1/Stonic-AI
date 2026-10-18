/* =========================================================
   STONIC AVATAR — audio-reactive glow + live widgets
   v1.0
   - Glow reads the shared TTS AnalyserNode exposed by
     ui/static/js/modules/voice_assistant.js as
     window.__stonicVoice = { analyser, dataArray }.
     Falls back gracefully to idle glow when unavailable.
   - Widgets poll existing backend endpoints (same-origin,
     same auth model as the rest of the dashboard).
   ========================================================= */
(function () {
  "use strict";

  var stage = document.getElementById("stonic-avatar-stage");
  if (!stage) return;

  /* ---------------- Voice-reactive glow ---------------- */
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

  function glowLoop() {
    var target = readVoiceLevel();
    // smooth attack/release so the glow feels organic
    var rate = target > smoothLevel ? 0.35 : 0.08;
    smoothLevel += (target - smoothLevel) * rate;
    if (smoothLevel < 0.004) smoothLevel = 0;

    stage.style.setProperty("--voice-level", smoothLevel.toFixed(3));

    var isSpeaking = smoothLevel > 0.06;
    if (isSpeaking) {
      speakingFrames++;
    } else {
      speakingFrames = 0;
    }
    var shouldSpeak = speakingFrames > 2;
    if (shouldSpeak !== speaking) {
      speaking = shouldSpeak;
      stage.classList.toggle("speaking", speaking);
      var badge = document.getElementById("core-status");
      if (badge) badge.textContent = speaking ? "STONIC_SPEAKING" : "NEURAL_NET_STABLE";
    }
    requestAnimationFrame(glowLoop);
  }
  requestAnimationFrame(glowLoop);

  /* ---------------- Blink ---------------- */
  var frame = document.querySelector(".avatar-frame");
  function scheduleBlink() {
    setTimeout(function () {
      if (frame) {
        frame.classList.remove("blinking");
        void frame.offsetWidth; // restart animation
        frame.classList.add("blinking");
        setTimeout(function () { frame.classList.remove("blinking"); }, 220);
      }
      scheduleBlink();
    }, 3200 + Math.random() * 3800);
  }
  scheduleBlink();

  /* ---------------- Sparkles canvas ---------------- */
  (function sparkles() {
    var cv = document.getElementById("avatar-sparkles");
    if (!cv) return;
    var ctx = cv.getContext("2d");
    var W, H, parts = [];
    function resize() {
      var r = stage.getBoundingClientRect();
      W = cv.width = Math.max(1, Math.floor(r.width));
      H = cv.height = Math.max(1, Math.floor(r.height));
    }
    window.addEventListener("resize", resize);
    resize();
    for (var i = 0; i < 34; i++) {
      parts.push({
        x: Math.random(), y: Math.random(),
        r: 0.6 + Math.random() * 1.8,
        vy: 0.0004 + Math.random() * 0.0012,
        vx: (Math.random() - 0.5) * 0.0006,
        ph: Math.random() * Math.PI * 2,
        hue: Math.random() > 0.4 ? "34,211,238" : "167,139,250",
      });
    }
    (function draw(t) {
      ctx.clearRect(0, 0, W, H);
      for (var i = 0; i < parts.length; i++) {
        var p = parts[i];
        p.y -= p.vy;
        p.x += p.vx;
        if (p.y < -0.02) { p.y = 1.02; p.x = Math.random(); }
        var tw = 0.35 + 0.65 * Math.abs(Math.sin(t * 0.001 + p.ph));
        var boost = 1 + smoothLevel * 1.6;
        ctx.beginPath();
        ctx.arc(p.x * W, p.y * H, p.r * boost, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(" + p.hue + "," + (tw * 0.8).toFixed(2) + ")";
        ctx.shadowBlur = 8 * boost;
        ctx.shadowColor = "rgba(" + p.hue + ",0.8)";
        ctx.fill();
      }
      requestAnimationFrame(draw);
    })(0);
  })();

  /* ---------------- Live widgets ---------------- */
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

  /* --- Autonomy audit feed --- */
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

  /* --- Mindstream thoughts ticker --- */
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

  /* --- Morning ideas --- */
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

  /* --- Stats HUD --- */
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

  // boot: only if widgets exist on this page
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
