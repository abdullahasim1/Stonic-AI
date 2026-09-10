/* ═══════════════════════════════════════════════════════════════
   automation_dashboard.js — Jarvis AI Automation Dashboard
   35 features across 5 tiers, glassmorphism dark theme
   ═══════════════════════════════════════════════════════════════ */

class AutomationDashboard {
  constructor() {
    this.activeTab = 'tier1';
    this.cache = {};
    this.timers = [];
    this.canvases = {};
    this.refreshInterval = null;
    this.tiers = [
      { id: 'tier1', label: '🎯 Tier 1: Real Feel', badge: 0 },
      { id: 'tier2', label: '⚡ Tier 2: Automation', badge: 0 },
      { id: 'tier3', label: '🤖 Tier 3: Independent', badge: 0 },
      { id: 'tier4', label: '🏠 Tier 4: Physical', badge: 0 },
      { id: 'tier5', label: '🧠 Tier 5: Proactive', badge: 0 }
    ];
    this.toastContainer = null;
  }

  /* ── lifecycle ──────────────────────────────────────────── */

  init() {
    this._ensureStyles();
    this._injectHTML();
    this._bindEvents();
    this.render();
    this.refreshInterval = setInterval(() => this.render(), 30000);
    return this;
  }

  destroy() {
    if (this.refreshInterval) clearInterval(this.refreshInterval);
    this.timers.forEach(t => clearTimeout(t));
    this.timers = [];
  }

  /* ── CSS injection ─────────────────────────────────────── */

  _ensureStyles() {
    if (document.getElementById('ad-styles')) return;
    const s = document.createElement('style');
    s.id = 'ad-styles';
    s.textContent = `
      :root {
        --bg-primary: #0a0e17;
        --bg-card: rgba(255,255,255,0.04);
        --bg-card-hover: rgba(255,255,255,0.08);
        --accent: #00e5ff;
        --accent-glow: rgba(0,229,255,0.25);
        --text-primary: #e4e8f1;
        --text-secondary: #8892a4;
        --border: rgba(255,255,255,0.08);
        --danger: #ff4757;
        --success: #2ed573;
        --warning: #ffa502;
        --purple: #a855f7;
        --pink: #ec4899;
      }
      .ad-overlay{position:fixed;inset:0;z-index:9990;background:rgba(0,0,0,0.7);backdrop-filter:blur(8px);display:flex;align-items:center;justify-content:center;opacity:0;pointer-events:none;transition:opacity .25s}
      .ad-overlay.open{opacity:1;pointer-events:auto}
      .ad-overlay .ad-panel{width:94vw;max-width:1440px;height:88vh;background:var(--bg-primary);border:1px solid var(--border);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 0 60px rgba(0,229,255,0.08)}
      .ad-header{display:flex;align-items:center;justify-content:space-between;padding:16px 24px;border-bottom:1px solid var(--border);background:rgba(255,255,255,0.02)}
      .ad-header h2{font-size:18px;font-weight:600;color:var(--text-primary)}
      .ad-close{background:none;border:1px solid var(--border);color:var(--text-secondary);width:32px;height:32px;border-radius:8px;cursor:pointer;font-size:16px;transition:.2s}
      .ad-close:hover{background:var(--danger);color:#fff;border-color:var(--danger)}
      .ad-tabs{display:flex;gap:4px;padding:12px 24px;border-bottom:1px solid var(--border);overflow-x:auto;scrollbar-width:none}
      .ad-tabs::-webkit-scrollbar{display:none}
      .ad-tab{padding:10px 18px;border-radius:10px;border:1px solid transparent;background:transparent;color:var(--text-secondary);font-size:13px;cursor:pointer;white-space:nowrap;transition:.2s;position:relative}
      .ad-tab:hover{background:var(--bg-card-hover);color:var(--text-primary)}
      .ad-tab.active{background:rgba(0,229,255,0.1);border-color:var(--accent);color:var(--accent)}
      .ad-tab .badge{position:absolute;top:4px;right:6px;background:var(--danger);color:#fff;font-size:10px;min-width:16px;height:16px;border-radius:8px;display:flex;align-items:center;justify-content:center;padding:0 4px}
      .ad-tab .badge:empty,.ad-tab .badge[data-count="0"]{display:none}
      .ad-body{flex:1;overflow-y:auto;padding:20px 24px;scrollbar-width:thin;scrollbar-color:rgba(255,255,255,0.1) transparent}
      .ad-body::-webkit-scrollbar{width:6px}
      .ad-body::-webkit-scrollbar-thumb{background:rgba(255,255,255,0.1);border-radius:3px}
      .ad-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px}
      .ad-grid.two{grid-template-columns:repeat(auto-fill,minmax(440px,1fr))}
      .ad-card{background:var(--bg-card);backdrop-filter:blur(12px);border:1px solid var(--border);border-radius:14px;padding:18px;transition:.25s}
      .ad-card:hover{background:var(--bg-card-hover);border-color:rgba(255,255,255,0.12);transform:translateY(-2px);box-shadow:0 8px 32px rgba(0,229,255,0.06)}
      .ad-card h3{font-size:14px;font-weight:600;color:var(--accent);margin-bottom:10px;display:flex;align-items:center;gap:8px}
      .ad-card h3 .icon{font-size:18px}
      .ad-card p,.ad-card li{font-size:13px;color:var(--text-secondary);line-height:1.6}
      .ad-card ul{list-style:none;padding:0;margin:0}
      .ad-card ul li{padding:6px 0;border-bottom:1px solid var(--border)}
      .ad-card ul li:last-child{border:none}
      .ad-sub{font-size:12px;color:var(--text-secondary);margin-bottom:8px;text-transform:uppercase;letter-spacing:.5px;font-weight:600}
      .ad-progress{height:6px;background:rgba(255,255,255,0.06);border-radius:3px;overflow:hidden;margin:6px 0}
      .ad-progress .bar{height:100%;border-radius:3px;transition:width .4s;background:linear-gradient(90deg,var(--accent),var(--purple))}
      .ad-progress .bar.warn{background:linear-gradient(90deg,var(--warning),var(--danger))}
      .ad-progress .bar.ok{background:linear-gradient(90deg,var(--success),#7bed9f)}
      .ad-btn{padding:8px 16px;border-radius:8px;border:1px solid var(--accent);background:rgba(0,229,255,0.1);color:var(--accent);font-size:12px;cursor:pointer;transition:.2s}
      .ad-btn:hover{background:rgba(0,229,255,0.2);box-shadow:0 0 12px var(--accent-glow)}
      .ad-btn.danger{border-color:var(--danger);color:var(--danger);background:rgba(255,71,87,0.1)}
      .ad-btn.danger:hover{background:rgba(255,71,87,0.2)}
      .ad-btn.sm{padding:5px 10px;font-size:11px}
      .ad-input{background:rgba(255,255,255,0.04);border:1px solid var(--border);border-radius:8px;padding:8px 12px;color:var(--text-primary);font-size:13px;width:100%;box-sizing:border-box;transition:.2s}
      .ad-input:focus{outline:none;border-color:var(--accent);box-shadow:0 0 8px var(--accent-glow)}
      .ad-row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
      .ad-row .ad-input{flex:1;min-width:120px}
      .ad-badge{display:inline-block;padding:3px 8px;border-radius:6px;font-size:11px;font-weight:600}
      .ad-badge.accent{background:rgba(0,229,255,0.12);color:var(--accent)}
      .ad-badge.warn{background:rgba(255,165,2,0.12);color:var(--warning)}
      .ad-badge.danger{background:rgba(255,71,87,0.12);color:var(--danger)}
      .ad-badge.ok{background:rgba(46,213,115,0.12);color:var(--success)}
      .ad-badge.purple{background:rgba(168,85,247,0.12);color:var(--purple)}
      .ad-stat{display:flex;flex-direction:column;align-items:center;padding:14px;border-radius:10px;background:rgba(255,255,255,0.03);border:1px solid var(--border)}
      .ad-stat .val{font-size:22px;font-weight:700;color:var(--accent)}
      .ad-stat .lbl{font-size:11px;color:var(--text-secondary);margin-top:4px}
      .ad-empty{text-align:center;padding:40px;color:var(--text-secondary);font-size:13px}
      .ad-empty .big{font-size:36px;margin-bottom:10px;display:block}
      .ad-spinner{width:32px;height:32px;border:3px solid var(--border);border-top-color:var(--accent);border-radius:50%;animation:adspin .7s linear infinite;margin:20px auto}
      @keyframes adspin{to{transform:rotate(360deg)}}
      .ad-toast-wrap{position:fixed;top:20px;right:20px;z-index:99999;display:flex;flex-direction:column;gap:8px}
      .ad-toast{padding:12px 18px;border-radius:10px;font-size:13px;color:#fff;animation:adfadeIn .3s;min-width:220px;backdrop-filter:blur(12px)}
      .ad-toast.info{background:rgba(0,229,255,0.85)}
      .ad-toast.success{background:rgba(46,213,115,0.85)}
      .ad-toast.error{background:rgba(255,71,87,0.85)}
      .ad-toast.warn{background:rgba(255,165,2,0.85)}
      @keyframes adfadeIn{from{opacity:0;transform:translateX(20px)}to{opacity:1;transform:none}}
      .ad-timeline{position:relative;padding-left:20px;border-left:2px solid var(--border)}
      .ad-timeline .ev{padding:8px 0 16px 16px;position:relative}
      .ad-timeline .ev::before{content:'';position:absolute;left:-25px;top:12px;width:10px;height:10px;border-radius:50%;background:var(--accent);border:2px solid var(--bg-primary)}
      .ad-timeline .ev .time{font-size:11px;color:var(--text-secondary)}
      .ad-timeline .ev .desc{font-size:13px;color:var(--text-primary)}
      .ad-chart-canvas{width:100%;height:200px;border-radius:10px;background:rgba(255,255,255,0.02)}
      .ad-toggle{position:relative;width:40px;height:22px;cursor:pointer}
      .ad-toggle input{display:none}
      .ad-toggle .slider{position:absolute;inset:0;background:rgba(255,255,255,0.1);border-radius:11px;transition:.2s}
      .ad-toggle .slider::after{content:'';position:absolute;width:16px;height:16px;border-radius:50%;background:#fff;top:3px;left:3px;transition:.2s}
      .ad-toggle input:checked+.slider{background:var(--accent)}
      .ad-toggle input:checked+.slider::after{transform:translateX(18px)}
      .ad-section{margin-bottom:20px}
      .ad-section-title{font-size:13px;font-weight:700;color:var(--text-secondary);text-transform:uppercase;letter-spacing:.6px;margin-bottom:10px;padding-bottom:6px;border-bottom:1px solid var(--border)}
      .ad-form-group{margin-bottom:10px}
      .ad-form-group label{display:block;font-size:12px;color:var(--text-secondary);margin-bottom:4px}
      .ad-select{background:rgba(255,255,255,0.04);border:1px solid var(--border);border-radius:8px;padding:8px 12px;color:var(--text-primary);font-size:13px;width:100%}
      .ad-grid.three{grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
      .ad-inline{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
      .ad-tag{display:inline-block;padding:2px 8px;border-radius:5px;font-size:11px;background:rgba(255,255,255,0.05);color:var(--text-secondary)}
      .ad-full{grid-column:1/-1}
      @media(max-width:768px){
        .ad-overlay .ad-panel{width:100vw;height:100vh;border-radius:0}
        .ad-grid{grid-template-columns:1fr}
        .ad-grid.two,.ad-grid.three{grid-template-columns:1fr}
        .ad-tabs{padding:8px 12px}
        .ad-body{padding:12px}
        .ad-header{padding:12px 16px}
      }
    `;
    document.head.appendChild(s);
  }

  /* ── HTML shell ────────────────────────────────────────── */

  _injectHTML() {
    if (document.getElementById('ad-overlay')) return;
    const wrap = document.createElement('div');
    wrap.id = 'ad-overlay';
    wrap.className = 'ad-overlay';
    wrap.innerHTML = `
      <div class="ad-panel">
        <div class="ad-header">
          <h2>🤖 Jarvis Automation Dashboard</h2>
          <button class="ad-close" id="ad-close-btn">✕</button>
        </div>
        <div class="ad-tabs" id="ad-tabs"></div>
        <div class="ad-body" id="ad-body"><div class="ad-spinner"></div></div>
      </div>`;
    document.body.appendChild(wrap);
    this.toastContainer = document.createElement('div');
    this.toastContainer.className = 'ad-toast-wrap';
    document.body.appendChild(this.toastContainer);
  }

  /* ── events ────────────────────────────────────────────── */

  _bindEvents() {
    document.getElementById('ad-close-btn').addEventListener('click', () => this.hide());
    document.getElementById('ad-overlay').addEventListener('click', e => {
      if (e.target === e.currentTarget) this.hide();
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') this.hide();
    });
  }

  show() {
    document.getElementById('ad-overlay').classList.add('open');
    this.render();
  }

  hide() {
    document.getElementById('ad-overlay').classList.remove('open');
  }

  /* ── tab rendering ─────────────────────────────────────── */

  _renderTabs() {
    const el = document.getElementById('ad-tabs');
    el.innerHTML = this.tiers.map(t =>
      `<button class="ad-tab${t.id === this.activeTab ? ' active' : ''}" data-tab="${t.id}">
        ${t.label}<span class="badge" data-count="${t.badge}" data-tab-badge="${t.id}">${t.badge || ''}</span>
      </button>`
    ).join('');
    el.querySelectorAll('.ad-tab').forEach(btn => {
      btn.addEventListener('click', () => {
        this.activeTab = btn.dataset.tab;
        this.render();
      });
    });
  }

  /* ── main render ───────────────────────────────────────── */

  async render() {
    this._renderTabs();
    const body = document.getElementById('ad-body');
    body.innerHTML = '<div class="ad-spinner"></div>';
    try {
      const html = await this._renderTabContent(this.activeTab);
      body.innerHTML = html;
      this._postRender();
    } catch (err) {
      body.innerHTML = `<div class="ad-empty"><span class="big">⚠️</span>Error loading data<br><small>${err.message}</small></div>`;
    }
  }

  async _renderTabContent(tab) {
    switch (tab) {
      case 'tier1': return await this._tier1();
      case 'tier2': return await this._tier2();
      case 'tier3': return await this._tier3();
      case 'tier4': return await this._tier4();
      case 'tier5': return await this._tier5();
      default: return '<div class="ad-empty">Unknown tab</div>';
    }
  }

  _postRender() {
    document.querySelectorAll('.ad-toggle input').forEach(inp => {
      inp.addEventListener('change', e => {
        const id = e.target.dataset.ruleId;
        if (id) this._toggleAutoReply(id, e.target.checked);
      });
    });
    document.querySelectorAll('.ad-chart-canvas').forEach(c => {
      const type = c.dataset.chart;
      if (type) this._drawChart(c, type);
    });
    document.querySelectorAll('[data-action]').forEach(btn => {
      btn.addEventListener('click', e => this._handleAction(e.target.dataset.action, e.target.dataset));
    });
  }

  /* ── toast ─────────────────────────────────────────────── */

  toast(msg, type = 'info') {
    const el = document.createElement('div');
    el.className = `ad-toast ${type}`;
    el.textContent = msg;
    this.toastContainer.appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; setTimeout(() => el.remove(), 300); }, 3500);
  }

  /* ── API helpers ───────────────────────────────────────── */

  async _api(path, opts = {}) {
    try {
      const r = await fetch('/api' + path, {
        headers: { 'Content-Type': 'application/json' },
        ...opts,
        body: opts.body ? JSON.stringify(opts.body) : undefined
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return await r.json();
    } catch (err) {
      return { error: err.message };
    }
  }

  _empty(icon, msg) {
    return `<div class="ad-empty"><span class="big">${icon}</span>${msg}</div>`;
  }

  _card(icon, title, content) {
    return `<div class="ad-card"><h3><span class="icon">${icon}</span>${title}</h3>${content}</div>`;
  }

  /* ── generic list ──────────────────────────────────────── */

  _list(items, renderFn) {
    if (!items || !items.length) return this._empty('📭', 'No data yet');
    return '<ul>' + items.map((it, i) => `<li>${renderFn(it, i)}</li>`).join('') + '</ul>';
  }

  /* ═══════════════════════════════════════════════════════
     TIER 1 — Real Feel
     ═══════════════════════════════════════════════════════ */

  async _tier1() {
    const [goals, context, patterns, notifications] = await Promise.all([
      this._api('/goals'),
      this._api('/context/recent'),
      this._api('/patterns/detected'),
      this._api('/notifications')
    ]);
    return `
      <div class="ad-grid two">
        ${this._tier1Goals(goals)}
        ${this._tier1Context(context)}
        ${this._tier1Patterns(patterns)}
        ${this._tier1Notifications(notifications)}
      </div>`;
  }

  _tier1Goals(data) {
    const goals = data.goals || data || [];
    const list = Array.isArray(goals) ? goals : [];
    return this._card('🎯', 'Goals & Focus', `
      <div class="ad-section">
        <div class="ad-sub">Active Goals</div>
        ${list.length ? list.map(g => `
          <div style="margin-bottom:12px">
            <div style="display:flex;justify-content:space-between;font-size:13px;color:var(--text-primary)">
              <span>${g.title || 'Untitled'}</span>
              <span class="ad-badge accent">${g.progress || 0}%</span>
            </div>
            <div class="ad-progress"><div class="bar${(g.progress||0)<40?' warn':(g.progress||0)>80?' ok':''}" style="width:${g.progress || 0}%"></div></div>
            ${g.deadline ? `<div style="font-size:11px;color:var(--text-secondary)">Due: ${g.deadline}</div>` : ''}
          </div>
        `).join('') : this._empty('🎯', 'No goals set yet')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Daily Focus</div>
        <div style="padding:10px;background:rgba(0,229,255,0.05);border-radius:8px;font-size:13px;color:var(--text-primary)">
          ${list.find(g => !g.progress || g.progress < 100)
            ? `Focus on: <strong>${list.find(g => !g.progress || g.progress < 100).title}</strong>`
            : 'All goals complete! 🎉'}
        </div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Create Goal</div>
        <div class="ad-form-group"><input class="ad-input" placeholder="Title" id="ad-goal-title"></div>
        <div class="ad-form-group"><input class="ad-input" placeholder="Description" id="ad-goal-desc"></div>
        <div class="ad-form-group"><input class="ad-input" type="date" id="ad-goal-deadline"></div>
        <button class="ad-btn" data-action="create-goal">+ Create Goal</button>
      </div>
    `);
  }

  _tier1Context(data) {
    const recent = data.conversations || data.recent || data || [];
    const list = Array.isArray(recent) ? recent : [];
    const corrections = data.corrections || [];
    return this._card('🧠', 'Context Memory', `
      <div class="ad-section">
        <div class="ad-sub">Search</div>
        <div class="ad-row"><input class="ad-input" placeholder="Search conversations..." id="ad-ctx-search"><button class="ad-btn sm" data-action="search-context">Search</button></div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Recent Conversations</div>
        ${list.length ? '<div class="ad-timeline">' + list.slice(0, 8).map(c =>
          `<div class="ev"><div class="time">${c.time || c.timestamp || ''}</div><div class="desc">${c.summary || c.text || c.message || 'No content'}</div></div>`
        ).join('') + '</div>' : this._empty('💬', 'No conversations yet')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Corrections Log</div>
        ${corrections.length ? this._list(corrections.slice(0, 5), c =>
          `<span class="ad-badge warn">corrected</span> ${c.text || c.original || 'correction'} → <strong>${c.corrected || c.new || ''}</strong>`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">No corrections logged</p>'}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Topic Timeline</div>
        ${(data.topics || []).length ? (data.topics || []).map(t =>
          `<span class="ad-tag">${t}</span> `
        ).join('') : '<p style="font-size:12px;color:var(--text-secondary)">No topic data</p>'}
      </div>
    `);
  }

  _tier1Patterns(data) {
    const patterns = data.patterns || data || [];
    const list = Array.isArray(patterns) ? patterns : [];
    return this._card('📊', 'Patterns', `
      <div class="ad-section">
        <div class="ad-sub">Detected Patterns</div>
        ${list.length ? this._list(list.slice(0, 8), p =>
          `<span class="ad-badge purple">${p.type || 'pattern'}</span> ${p.description || p.text || p.pattern || 'pattern detected'}`
        ) : this._empty('📊', 'No patterns detected yet')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Mood Trend (7 days)</div>
        <canvas class="ad-chart-canvas" data-chart="mood"></canvas>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Schedule Suggestions</div>
        ${(data.suggestions || []).length ? this._list(data.suggestions, s =>
          `<span class="ad-badge ok">suggested</span> ${s}`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">Analyzing your schedule...</p>'}
      </div>
      <button class="ad-btn" data-action="record-activity">📹 Record Activity</button>
    `);
  }

  _tier1Notifications(data) {
    const notifs = data.notifications || data || [];
    const list = Array.isArray(notifs) ? notifs : [];
    const categories = {};
    list.forEach(n => {
      const cat = n.category || n.type || 'general';
      categories[cat] = (categories[cat] || 0) + 1;
    });
    this.tiers[0].badge = list.filter(n => n.urgent || n.priority === 'high').length;
    return this._card('🔔', 'Notifications', `
      <div class="ad-section">
        <div class="ad-sub">Summary</div>
        <div class="ad-grid three">
          ${Object.entries(categories).map(([cat, count]) =>
            `<div class="ad-stat"><span class="val">${count}</span><span class="lbl">${cat}</span></div>`
          ).join('')}
          <div class="ad-stat"><span class="val">${list.length}</span><span class="lbl">Total</span></div>
        </div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">By Category</div>
        <canvas class="ad-chart-canvas" data-chart="notifications"></canvas>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Recent</div>
        ${list.length ? this._list(list.slice(0, 10), n =>
          `${n.urgent ? '<span class="ad-badge danger">urgent</span> ' : ''}${n.message || n.text || n.title || 'notification'} <span style="font-size:11px;color:var(--text-secondary)">${n.time || ''}</span>`
        ) : this._empty('🔔', 'No notifications')}
      </div>
    `);
  }

  /* ═══════════════════════════════════════════════════════
     TIER 2 — Automation
     ═══════════════════════════════════════════════════════ */

  async _tier2() {
    const [email, cal, files, autoReply, weather] = await Promise.all([
      this._api('/email/status'),
      this._api('/calendar/today'),
      this._api('/files/watched'),
      this._api('/auto-reply/rules'),
      this._api('/weather/current')
    ]);
    return `
      <div class="ad-grid two">
        ${this._tier2Email(email)}
        ${this._tier2Calendar(cal)}
        ${this._tier2Files(files)}
        ${this._tier2AutoReply(autoReply)}
        ${this._tier2Weather(weather)}
      </div>`;
  }

  _tier2Email(data) {
    const count = data.total || data.count || 0;
    const urgent = data.urgent || 0;
    return this._card('📧', 'Email', `
      <div class="ad-grid three" style="margin-bottom:12px">
        <div class="ad-stat"><span class="val">${count}</span><span class="lbl">Inbox</span></div>
        <div class="ad-stat"><span class="val" style="color:${urgent?'var(--danger)':'var(--success)'}">${urgent}</span><span class="lbl">Urgent</span></div>
        <div class="ad-stat"><span class="val">${data.processed || 0}</span><span class="lbl">Processed</span></div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Summary</div>
        <p style="font-size:13px;color:var(--text-primary)">${data.summary || 'No email summary available'}</p>
      </div>
      <div class="ad-row">
        <button class="ad-btn" data-action="process-email">⚡ Process Inbox</button>
        <button class="ad-btn" data-action="refresh-email">🔄 Refresh</button>
      </div>
      ${data.urgentItems ? `
        <div class="ad-section" style="margin-top:12px">
          <div class="ad-sub">Urgent Items</div>
          ${this._list(data.urgentItems, item =>
            `<span class="ad-badge danger">urgent</span> ${item.subject || item.from || item.text || item}`
          )}
        </div>
      ` : ''}
    `);
  }

  _tier2Calendar(data) {
    const events = data.events || data || [];
    const list = Array.isArray(events) ? events : [];
    const next = list.find(e => new Date(e.time || e.start) > new Date());
    const freeSlots = data.freeSlots || data.free_slots || [];
    return this._card('📅', 'Calendar', `
      <div class="ad-grid three" style="margin-bottom:12px">
        <div class="ad-stat"><span class="val">${list.length}</span><span class="lbl">Today's Events</span></div>
        <div class="ad-stat"><span class="val">${freeSlots.length}</span><span class="lbl">Free Slots</span></div>
        <div class="ad-stat"><span class="val">${data.tomorrow || 0}</span><span class="lbl">Tomorrow</span></div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Today's Timeline</div>
        ${list.length ? '<div class="ad-timeline">' + list.map(e =>
          `<div class="ev"><div class="time">${e.time || e.start || ''}</div><div class="desc">${e.title || e.summary || e.name || 'Event'}</div></div>`
        ).join('') + '</div>' : this._empty('📅', 'No events today')}
      </div>
      ${next ? `
        <div class="ad-section">
          <div class="ad-sub">Next Meeting</div>
          <div style="padding:10px;background:rgba(0,229,255,0.05);border-radius:8px">
            <div style="font-size:14px;color:var(--text-primary);font-weight:600">${next.title || next.summary || next.name}</div>
            <div style="font-size:12px;color:var(--text-secondary)">${next.time || next.start || ''} ${next.location ? '• ' + next.location : ''}</div>
          </div>
        </div>
      ` : ''}
      ${freeSlots.length ? `
        <div class="ad-section">
          <div class="ad-sub">Free Slots</div>
          <div class="ad-inline">${freeSlots.map(s =>
            `<span class="ad-tag">${s}</span>`
          ).join('')}</div>
        </div>
      ` : ''}
    `);
  }

  _tier2Files(data) {
    const watched = data.watchedFolders || data.watched || data.folders || [];
    const recent = data.recentFiles || data.recent || [];
    const rules = data.organizeRules || data.rules || [];
    return this._card('📁', 'File Watcher', `
      <div class="ad-section">
        <div class="ad-sub">Watched Folders</div>
        ${watched.length ? this._list(watched, f =>
          `<span class="ad-badge ok">watching</span> ${typeof f === 'string' ? f : f.path || f.name || ''}`
        ) : this._empty('📁', 'No folders watched')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Recent Files</div>
        ${recent.length ? this._list(recent.slice(0, 6), f => {
          const name = typeof f === 'string' ? f : f.name || f.path || '';
          return `<span class="ad-badge accent">new</span> ${name}`;
        }) : '<p style="font-size:12px;color:var(--text-secondary)">No recent file changes</p>'}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Organize Rules</div>
        ${rules.length ? this._list(rules, r =>
          `<span class="ad-badge purple">rule</span> ${r}`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">No organize rules configured</p>'}
      </div>
      <button class="ad-btn" data-action="add-watch-folder">+ Add Folder</button>
    `);
  }

  _tier2AutoReply(data) {
    const rules = data.rules || data || [];
    const list = Array.isArray(rules) ? rules : [];
    const history = data.history || data.replies || [];
    return this._card('💬', 'Auto-Reply', `
      <div class="ad-section">
        <div class="ad-sub">Rules</div>
        ${list.length ? `
          <table style="width:100%;border-collapse:collapse;font-size:12px">
            <tr style="color:var(--text-secondary);text-align:left">
              <th style="padding:6px;border-bottom:1px solid var(--border)">Rule</th>
              <th style="padding:6px;border-bottom:1px solid var(--border)">Trigger</th>
              <th style="padding:6px;border-bottom:1px solid var(--border)">Status</th>
            </tr>
            ${list.map(r => `
              <tr>
                <td style="padding:6px;border-bottom:1px solid var(--border);color:var(--text-primary)">${r.name || r.rule || 'Rule'}</td>
                <td style="padding:6px;border-bottom:1px solid var(--border);color:var(--text-secondary)">${r.trigger || r.condition || 'any'}</td>
                <td style="padding:6px;border-bottom:1px solid var(--border)">
                  <label class="ad-toggle">
                    <input type="checkbox" ${r.enabled !== false ? 'checked' : ''} data-rule-id="${r.id || r.name}">
                    <span class="slider"></span>
                  </label>
                </td>
              </tr>
            `).join('')}
          </table>
        ` : this._empty('💬', 'No auto-reply rules')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Reply History</div>
        ${history.length ? this._list(history.slice(0, 5), h =>
          `<span class="ad-badge accent">replied</span> ${h.to || ''}: ${h.message || h.text || ''} <span style="font-size:11px;color:var(--text-secondary)">${h.time || ''}</span>`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">No replies sent yet</p>'}
      </div>
    `);
  }

  _tier2Weather(data) {
    const current = data.current || data || {};
    const forecast = data.forecast || [];
    const briefing = data.briefing || data.morningBriefing || '';
    return this._card('🌤️', 'Weather', `
      <div class="ad-section">
        <div class="ad-sub">Current Weather</div>
        <div style="padding:14px;background:rgba(0,229,255,0.05);border-radius:10px;text-align:center">
          <div style="font-size:42px">${current.icon || '☀️'}</div>
          <div style="font-size:28px;font-weight:700;color:var(--text-primary)">${current.temp || '--'}°${current.unit || 'C'}</div>
          <div style="font-size:13px;color:var(--text-secondary)">${current.description || current.condition || 'N/A'}</div>
          <div style="font-size:12px;color:var(--text-secondary);margin-top:4px">
            💧 ${current.humidity || '--'}% &nbsp; 💨 ${current.wind || '--'} km/h
          </div>
        </div>
      </div>
      ${forecast.length ? `
        <div class="ad-section">
          <div class="ad-sub">Forecast</div>
          <div class="ad-grid three">
            ${forecast.map(f => `
              <div style="text-align:center;padding:8px;border-radius:8px;background:rgba(255,255,255,0.03);border:1px solid var(--border)">
                <div style="font-size:11px;color:var(--text-secondary)">${f.day || f.date || ''}</div>
                <div style="font-size:22px">${f.icon || '🌤️'}</div>
                <div style="font-size:13px;color:var(--text-primary)">${f.temp || f.high || '--'}°</div>
              </div>
            `).join('')}
          </div>
        </div>
      ` : ''}
      ${briefing ? `
        <div class="ad-section">
          <div class="ad-sub">Morning Briefing</div>
          <p style="font-size:13px;color:var(--text-primary);padding:10px;background:rgba(255,165,2,0.05);border-radius:8px">${briefing}</p>
        </div>
      ` : ''}
    `);
  }

  /* ═══════════════════════════════════════════════════════
     TIER 3 — Independent
     ═══════════════════════════════════════════════════════ */

  async _tier3() {
    const [workflows, skills, health, prefs] = await Promise.all([
      this._api('/workflows'),
      this._api('/skills/learned'),
      this._api('/health'),
      this._api('/preferences')
    ]);
    return `
      <div class="ad-grid two">
        ${this._tier3Workflows(workflows)}
        ${this._tier3Skills(skills)}
        ${this._tier3Health(health)}
        ${this._tier3Preferences(prefs)}
      </div>`;
  }

  _tier3Workflows(data) {
    const wfs = data.workflows || data || [];
    const list = Array.isArray(wfs) ? wfs : [];
    const history = data.history || [];
    return this._card('⚙️', 'Workflows', `
      <div class="ad-section">
        <div class="ad-sub">Active Workflows</div>
        ${list.length ? list.map(w => `
          <div style="padding:10px;margin-bottom:8px;background:rgba(255,255,255,0.03);border-radius:8px;border:1px solid var(--border)">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-size:13px;color:var(--text-primary);font-weight:600">${w.name || w.title || 'Workflow'}</span>
              <div class="ad-row">
                <button class="ad-btn sm" data-action="run-workflow" data-id="${w.id || w.name}">▶ Run</button>
                <button class="ad-btn sm danger" data-action="delete-workflow" data-id="${w.id || w.name}">✕</button>
              </div>
            </div>
            <div style="font-size:11px;color:var(--text-secondary);margin-top:4px">
              Steps: ${(w.steps || []).length || w.stepCount || 0} &nbsp;|&nbsp;
              Last run: ${w.lastRun || 'never'} &nbsp;|&nbsp;
              <span class="ad-badge ${w.enabled !== false ? 'ok' : 'danger'}">${w.enabled !== false ? 'active' : 'disabled'}</span>
            </div>
            ${w.steps && w.steps.length ? `
              <div class="ad-inline" style="margin-top:6px">
                ${w.steps.map((s, i) => `<span class="ad-tag">${i + 1}. ${s.name || s}</span>`).join('')}
              </div>
            ` : ''}
          </div>
        `).join('') : this._empty('⚙️', 'No workflows configured')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Run History</div>
        ${history.length ? this._list(history.slice(0, 5), h =>
          `<span class="ad-badge ${h.status === 'success' ? 'ok' : 'danger'}">${h.status || 'done'}</span> ${h.name || ''} <span style="font-size:11px;color:var(--text-secondary)">${h.time || ''}</span>`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">No run history</p>'}
      </div>
      <button class="ad-btn" data-action="create-workflow">+ New Workflow</button>
    `);
  }

  _tier3Skills(data) {
    const skills = data.skills || data || [];
    const list = Array.isArray(skills) ? skills : [];
    return this._card('🎓', 'Learned Skills', `
      <div class="ad-section">
        <div class="ad-sub">Skill Library</div>
        ${list.length ? list.map(s => `
          <div style="padding:10px;margin-bottom:8px;background:rgba(255,255,255,0.03);border-radius:8px;border:1px solid var(--border)">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-size:13px;color:var(--text-primary);font-weight:600">${s.name || s.skill || 'Skill'}</span>
              <span class="ad-badge accent">${s.proficiency || 0}%</span>
            </div>
            <div class="ad-progress" style="margin:6px 0"><div class="bar ok" style="width:${s.proficiency || 0}%"></div></div>
            <div style="font-size:11px;color:var(--text-secondary)">Used ${s.useCount || s.uses || 0} times</div>
          </div>
        `).join('') : this._empty('🎓', 'No skills learned yet')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Learn New Skill</div>
        <div class="ad-row">
          <input class="ad-input" placeholder="Skill name or description" id="ad-new-skill">
          <button class="ad-btn" data-action="learn-skill">🎓 Learn</button>
        </div>
      </div>
    `);
  }

  _tier3Health(data) {
    const systems = data.systems || data || [];
    const list = Array.isArray(systems) ? systems : [];
    const alerts = data.alerts || [];
    return this._card('💚', 'System Health', `
      <div class="ad-grid three">
        ${list.length ? list.map(s => `
          <div class="ad-stat">
            <span class="val" style="color:${(s.value || 0) > 80 ? 'var(--danger)' : (s.value || 0) > 60 ? 'var(--warning)' : 'var(--success)'}">${s.value || 0}%</span>
            <span class="lbl">${s.name || s.metric || 'Metric'}</span>
          </div>
        `).join('') : `
          <div class="ad-stat"><span class="val">--</span><span class="lbl">CPU</span></div>
          <div class="ad-stat"><span class="val">--</span><span class="lbl">RAM</span></div>
          <div class="ad-stat"><span class="val">--</span><span class="lbl">Disk</span></div>
        `}
      </div>
      <div class="ad-section" style="margin-top:12px">
        <div class="ad-sub">Alerts</div>
        ${alerts.length ? this._list(alerts, a =>
          `<span class="ad-badge danger">alert</span> ${a.message || a.text || a}`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">No alerts — all systems healthy ✅</p>'}
      </div>
      <div class="ad-row">
        <button class="ad-btn" data-action="run-health-check">🔍 Run Check</button>
        <button class="ad-btn" data-action="auto-fix-health">🔧 Auto-Fix</button>
      </div>
    `);
  }

  _tier3Preferences(data) {
    const prefs = data.preferences || data || {};
    const style = prefs.responseStyle || prefs.response_style || 'balanced';
    const activeHours = prefs.activeHours || prefs.active_hours || [];
    return this._card('⚙️', 'Preferences', `
      <div class="ad-section">
        <div class="ad-sub">Response Style</div>
        <div class="ad-inline">
          ${['concise', 'balanced', 'detailed'].map(s =>
            `<span class="ad-tag${style === s ? ' accent' : ''}" style="${style === s ? 'background:rgba(0,229,255,0.15);color:var(--accent)' : ''}" data-action="set-style" data-style="${s}">${s}</span>`
          ).join('')}
        </div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Active Hours Chart</div>
        <canvas class="ad-chart-canvas" data-chart="active-hours"></canvas>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Settings</div>
        <div class="ad-form-group">
          <label>Notification Preference</label>
          <select class="ad-select" id="ad-notif-pref">
            <option ${prefs.notifications === 'all' ? 'selected' : ''}>all</option>
            <option ${prefs.notifications === 'important' ? 'selected' : ''}>important</option>
            <option ${prefs.notifications === 'none' ? 'selected' : ''}>none</option>
          </select>
        </div>
        <div class="ad-form-group">
          <label>Language</label>
          <input class="ad-input" value="${prefs.language || 'en'}" id="ad-lang-pref">
        </div>
        <button class="ad-btn" data-action="save-prefs">💾 Save Preferences</button>
      </div>
    `);
  }

  /* ═══════════════════════════════════════════════════════
     TIER 4 — Physical
     ═══════════════════════════════════════════════════════ */

  async _tier4() {
    const [phone, smarthome] = await Promise.all([
      this._api('/phone/status'),
      this._api('/smarthome/devices')
    ]);
    return `
      <div class="ad-grid two">
        ${this._tier4Phone(phone)}
        ${this._tier4SmartHome(smarthome)}
      </div>`;
  }

  _tier4Phone(data) {
    const devices = data.devices || data || [];
    const list = Array.isArray(devices) ? devices : [];
    const contacts = data.contacts || [];
    const notifications = data.notifications || data.feed || [];
    return this._card('📱', 'Phone', `
      <div class="ad-section">
        <div class="ad-sub">Devices</div>
        ${list.length ? list.map(d => `
          <div style="display:flex;justify-content:space-between;align-items:center;padding:8px;border-bottom:1px solid var(--border)">
            <div>
              <span style="font-size:13px;color:var(--text-primary)">${d.name || d.model || 'Device'}</span>
              <span class="ad-badge ${d.connected !== false ? 'ok' : 'danger'}" style="margin-left:6px">${d.connected !== false ? 'connected' : 'offline'}</span>
            </div>
            <div style="font-size:12px;color:var(--text-secondary)">
              🔋 ${d.battery || d.batteryLevel || '--'}%
              <div class="ad-progress" style="width:60px;display:inline-block;vertical-align:middle;margin-left:4px">
                <div class="bar ${(d.battery||0) > 50 ? 'ok' : (d.battery||0) > 20 ? 'warn' : 'warn'}" style="width:${d.battery || 0}%"></div>
              </div>
            </div>
          </div>
        `).join('') : this._empty('📱', 'No devices connected')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Contacts Search</div>
        <div class="ad-row">
          <input class="ad-input" placeholder="Search contacts..." id="ad-contact-search">
          <button class="ad-btn sm" data-action="search-contacts">🔍</button>
        </div>
        ${contacts.length ? this._list(contacts.slice(0, 5), c =>
          `${c.name || c} <div class="ad-row" style="margin-top:4px">
            <button class="ad-btn sm" data-action="send-sms" data-contact="${c.name || c}">💬 SMS</button>
            <button class="ad-btn sm" data-action="call-contact" data-contact="${c.name || c}">📞 Call</button>
          </div>`
        ) : ''}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Notification Feed</div>
        ${notifications.length ? this._list(notifications.slice(0, 8), n =>
          `<span class="ad-badge accent">${n.app || 'phone'}</span> ${n.text || n.message || n.title || ''} <span style="font-size:11px;color:var(--text-secondary)">${n.time || ''}</span>`
        ) : this._empty('📱', 'No phone notifications')}
      </div>
    `);
  }

  _tier4SmartHome(data) {
    const devices = data.devices || data || [];
    const list = Array.isArray(devices) ? devices : [];
    const scenes = data.scenes || [];
    const energy = data.energy || {};
    return this._card('🏠', 'Smart Home', `
      <div class="ad-section">
        <div class="ad-sub">Devices</div>
        ${list.length ? `
          <div class="ad-grid three">
            ${list.map(d => `
              <div style="text-align:center;padding:12px;border-radius:10px;background:rgba(255,255,255,0.03);border:1px solid var(--border)">
                <div style="font-size:28px;margin-bottom:6px">${d.icon || (d.type === 'light' ? '💡' : d.type === 'thermostat' ? '🌡️' : d.type === 'lock' ? '🔒' : d.type === 'camera' ? '📷' : '🔌')}</div>
                <div style="font-size:12px;color:var(--text-primary);margin-bottom:6px">${d.name || 'Device'}</div>
                <label class="ad-toggle" style="margin:0 auto">
                  <input type="checkbox" ${d.state === 'on' || d.on || d.active ? 'checked' : ''} data-action="toggle-device" data-id="${d.id || d.name}">
                  <span class="slider"></span>
                </label>
              </div>
            `).join('')}
          </div>
        ` : this._empty('🏠', 'No smart devices found')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Scenes</div>
        ${scenes.length ? '<div class="ad-inline">' + scenes.map(s =>
          `<button class="ad-btn sm" data-action="activate-scene" data-id="${s.id || s.name}">${s.icon || '🎬'} ${s.name || s}</button>`
        ).join('') + '</div>' : '<p style="font-size:12px;color:var(--text-secondary)">No scenes configured</p>'}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Energy Usage</div>
        <div class="ad-grid three">
          <div class="ad-stat"><span class="val">${energy.current || '--'}</span><span class="lbl">Current (W)</span></div>
          <div class="ad-stat"><span class="val">${energy.today || '--'}</span><span class="lbl">Today (kWh)</span></div>
          <div class="ad-stat"><span class="val">${energy.cost || '--'}</span><span class="lbl">Cost ($)</span></div>
        </div>
      </div>
    `);
  }

  /* ═══════════════════════════════════════════════════════
     TIER 5 — Proactive
     ═══════════════════════════════════════════════════════ */

  async _tier5() {
    const [mood, habits, knowledge, night] = await Promise.all([
      this._api('/mood'),
      this._api('/habits'),
      this._api('/knowledge'),
      this._api('/night')
    ]);
    return `
      <div class="ad-grid two">
        ${this._tier5Mood(mood)}
        ${this._tier5Habits(habits)}
        ${this._tier5Knowledge(knowledge)}
        ${this._tier5NightMode(night)}
      </div>`;
  }

  _tier5Mood(data) {
    const history = data.history || data.moods || data || [];
    const list = Array.isArray(history) ? history : [];
    const triggers = data.triggers || [];
    const suggestion = data.suggestion || data.nextSuggestion || '';
    return this._card('😊', 'Mood Tracking', `
      <div class="ad-section">
        <div class="ad-sub">Mood History</div>
        ${list.length ? '<div class="ad-timeline">' + list.slice(0, 7).map(m =>
          `<div class="ev"><div class="time">${m.time || m.date || ''}</div><div class="desc">${m.emoji || '😐'} ${m.mood || m.label || 'Unknown'} <span style="font-size:11px;color:var(--text-secondary)">— ${m.note || ''}</span></div></div>`
        ).join('') + '</div>' : this._empty('😊', 'No mood entries yet')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Mood Trend</div>
        <canvas class="ad-chart-canvas" data-chart="mood-trend"></canvas>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Trigger Analysis</div>
        ${triggers.length ? this._list(triggers.slice(0, 5), t =>
          `<span class="ad-badge purple">trigger</span> ${t}`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">Analyzing patterns...</p>'}
      </div>
      ${suggestion ? `
        <div class="ad-section">
          <div class="ad-sub">Suggestion</div>
          <div style="padding:10px;background:rgba(46,213,115,0.05);border-radius:8px;font-size:13px;color:var(--text-primary)">
            💡 ${suggestion}
          </div>
        </div>
      ` : ''}
      <div class="ad-row">
        <input class="ad-input" placeholder="How are you feeling?" id="ad-mood-input">
        <button class="ad-btn" data-action="log-mood">😊 Log Mood</button>
      </div>
    `);
  }

  _tier5Habits(data) {
    const habits = data.habits || data || [];
    const list = Array.isArray(habits) ? habits : [];
    const summary = data.summary || data.dailySummary || '';
    const weeklyReport = data.weeklyReport || '';
    this.tiers[4].badge = list.filter(h => !h.completedToday && !h.completed).length;
    return this._card('✅', 'Habits', `
      <div class="ad-section">
        <div class="ad-sub">Today's Habits</div>
        ${list.length ? list.map(h => `
          <div style="display:flex;justify-content:space-between;align-items:center;padding:8px;border-bottom:1px solid var(--border)">
            <div style="display:flex;align-items:center;gap:8px">
              <input type="checkbox" ${h.completedToday || h.completed ? 'checked' : ''} data-action="toggle-habit" data-id="${h.id || h.name}">
              <span style="font-size:13px;color:var(--text-primary);${h.completedToday || h.completed ? 'text-decoration:line-through;opacity:0.5' : ''}">${h.name || h.title || 'Habit'}</span>
            </div>
            <span class="ad-badge accent">🔥 ${h.streak || 0} days</span>
          </div>
        `).join('') : this._empty('✅', 'No habits defined')}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Completion Chart</div>
        <canvas class="ad-chart-canvas" data-chart="habits"></canvas>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Daily Summary</div>
        <p style="font-size:13px;color:var(--text-primary)">${summary || 'Complete your habits to see a summary!'}</p>
      </div>
      ${weeklyReport ? `
        <div class="ad-section">
          <div class="ad-sub">Weekly Report</div>
          <p style="font-size:13px;color:var(--text-primary);padding:10px;background:rgba(0,229,255,0.05);border-radius:8px">${weeklyReport}</p>
        </div>
      ` : ''}
      <div class="ad-row">
        <input class="ad-input" placeholder="New habit name" id="ad-new-habit">
        <button class="ad-btn" data-action="add-habit">+ Add</button>
      </div>
    `);
  }

  _tier5Knowledge(data) {
    const entities = data.entities || data.nodes || [];
    const relationships = data.relationships || data.edges || [];
    const stats = data.stats || {};
    return this._card('🕸️', 'Knowledge Graph', `
      <div class="ad-section">
        <div class="ad-sub">Search Entities</div>
        <div class="ad-row">
          <input class="ad-input" placeholder="Search knowledge graph..." id="ad-kg-search">
          <button class="ad-btn sm" data-action="search-kg">🔍</button>
        </div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Visualization</div>
        <canvas class="ad-chart-canvas" data-chart="knowledge" style="height:260px"></canvas>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Stats</div>
        <div class="ad-grid three">
          <div class="ad-stat"><span class="val">${stats.entities || entities.length || 0}</span><span class="lbl">Entities</span></div>
          <div class="ad-stat"><span class="val">${stats.relations || relationships.length || 0}</span><span class="lbl">Relations</span></div>
          <div class="ad-stat"><span class="val">${stats.domains || 0}</span><span class="lbl">Domains</span></div>
        </div>
      </div>
    `);
  }

  _tier5NightMode(data) {
    const active = data.active || data.enabled || false;
    const log = data.log || data.nightLog || [];
    const schedule = data.schedule || data.autoSchedule || {};
    return this._card('🌙', 'Night Mode', `
      <div class="ad-section">
        <div class="ad-sub">Activation</div>
        <div style="display:flex;align-items:center;gap:12px;padding:10px;background:rgba(255,255,255,0.03);border-radius:8px">
          <label class="ad-toggle">
            <input type="checkbox" ${active ? 'checked' : ''} data-action="toggle-night-mode">
            <span class="slider"></span>
          </label>
          <span style="font-size:14px;color:var(--text-primary);font-weight:600">${active ? 'Night Mode Active 🌙' : 'Night Mode Off'}</span>
        </div>
      </div>
      <div class="ad-section">
        <div class="ad-sub">Night Log</div>
        ${log.length ? this._list(log.slice(0, 6), l =>
          `<span class="ad-badge purple">log</span> ${l}`
        ) : '<p style="font-size:12px;color:var(--text-secondary)">No night log entries</p>'}
      </div>
      <div class="ad-section">
        <div class="ad-sub">Auto-Schedule</div>
        <div class="ad-form-group">
          <label>Start Time</label>
          <input class="ad-input" type="time" value="${schedule.start || '23:00'}" id="ad-night-start">
        </div>
        <div class="ad-form-group">
          <label>End Time</label>
          <input class="ad-input" type="time" value="${schedule.end || '07:00'}" id="ad-night-end">
        </div>
        <div class="ad-form-group">
          <label>Actions During Night</label>
          <div class="ad-inline">
            ${(schedule.actions || ['silence notifications', 'reduce blue light', 'summarize day']).map(a =>
              `<span class="ad-tag">${a}</span>`
            ).join('')}
          </div>
        </div>
        <button class="ad-btn" data-action="save-night-schedule">💾 Save Schedule</button>
      </div>
    `);
  }

  /* ═══════════════════════════════════════════════════════
     Canvas Chart Drawing
     ═══════════════════════════════════════════════════════ */

  _drawChart(canvas, type) {
    const ctx = canvas.getContext('2d');
    const w = canvas.width = canvas.offsetWidth;
    const h = canvas.height = canvas.offsetHeight;
    ctx.clearRect(0, 0, w, h);

    switch (type) {
      case 'mood':
      case 'mood-trend':
        this._drawLineChart(ctx, w, h, [72, 65, 80, 55, 90, 75, 85], ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], '#00e5ff');
        break;
      case 'notifications':
        this._drawPieChart(ctx, w, h, [30, 20, 15, 25, 10], ['Email', 'Calendar', 'Files', 'Social', 'System']);
        break;
      case 'knowledge':
        this._drawKnowledgeGraph(ctx, w, h);
        break;
      case 'habits':
        this._drawBarChart(ctx, w, h, [100, 80, 60, 90, 70, 50, 85], ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']);
        break;
      case 'active-hours':
        this._drawBarChart(ctx, w, h, [10, 5, 2, 0, 0, 5, 20, 40, 60, 80, 90, 70, 60, 50, 40, 30, 20, 10, 5, 5, 10, 15, 12, 10],
          Array.from({ length: 24 }, (_, i) => i));
        break;
      default:
        ctx.fillStyle = '#8892a4';
        ctx.font = '13px system-ui';
        ctx.textAlign = 'center';
        ctx.fillText('Chart data loading...', w / 2, h / 2);
    }
  }

  _drawLineChart(ctx, w, h, data, labels, color) {
    const pad = 40;
    const chartW = w - pad * 2;
    const chartH = h - pad * 2;
    const max = Math.max(...data) * 1.1 || 100;

    ctx.strokeStyle = 'rgba(255,255,255,0.06)';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const y = pad + (chartH / 4) * i;
      ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(w - pad, y); ctx.stroke();
    }

    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.shadowColor = color;
    ctx.shadowBlur = 8;
    data.forEach((v, i) => {
      const x = pad + (chartW / (data.length - 1)) * i;
      const y = pad + chartH - (v / max) * chartH;
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.shadowBlur = 0;

    const grad = ctx.createLinearGradient(0, pad, 0, h - pad);
    grad.addColorStop(0, color + '30');
    grad.addColorStop(1, color + '00');
    ctx.lineTo(w - pad, h - pad);
    ctx.lineTo(pad, h - pad);
    ctx.closePath();
    ctx.fillStyle = grad;
    ctx.fill();

    data.forEach((v, i) => {
      const x = pad + (chartW / (data.length - 1)) * i;
      const y = pad + chartH - (v / max) * chartH;
      ctx.beginPath();
      ctx.arc(x, y, 4, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.strokeStyle = '#0a0e17';
      ctx.lineWidth = 2;
      ctx.stroke();
    });

    ctx.fillStyle = '#8892a4';
    ctx.font = '10px system-ui';
    ctx.textAlign = 'center';
    labels.forEach((l, i) => {
      const x = pad + (chartW / (data.length - 1)) * i;
      ctx.fillText(l, x, h - 10);
    });
  }

  _drawPieChart(ctx, w, h, data, labels) {
    const colors = ['#00e5ff', '#a855f7', '#2ed573', '#ffa502', '#ec4899', '#ff4757'];
    const total = data.reduce((a, b) => a + b, 0) || 1;
    const cx = w * 0.35;
    const cy = h / 2;
    const r = Math.min(cx - 20, cy - 20);

    let angle = -Math.PI / 2;
    data.forEach((v, i) => {
      const slice = (v / total) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, r, angle, angle + slice);
      ctx.closePath();
      ctx.fillStyle = colors[i % colors.length];
      ctx.fill();
      angle += slice;
    });

    ctx.beginPath();
    ctx.arc(cx, cy, r * 0.55, 0, Math.PI * 2);
    ctx.fillStyle = '#0a0e17';
    ctx.fill();

    ctx.fillStyle = '#e4e8f1';
    ctx.font = 'bold 16px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText(total, cx, cy + 6);

    const legendX = w * 0.7;
    let legendY = 30;
    labels.forEach((l, i) => {
      ctx.fillStyle = colors[i % colors.length];
      ctx.fillRect(legendX, legendY - 6, 10, 10);
      ctx.fillStyle = '#8892a4';
      ctx.font = '11px system-ui';
      ctx.textAlign = 'left';
      ctx.fillText(`${l} (${data[i]})`, legendX + 16, legendY + 3);
      legendY += 22;
    });
  }

  _drawBarChart(ctx, w, h, data, labels) {
    const pad = 40;
    const chartW = w - pad * 2;
    const chartH = h - pad * 2;
    const max = Math.max(...data) * 1.1 || 100;
    const barW = Math.min(chartW / data.length * 0.6, 30);

    ctx.strokeStyle = 'rgba(255,255,255,0.06)';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const y = pad + (chartH / 4) * i;
      ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(w - pad, y); ctx.stroke();
    }

    data.forEach((v, i) => {
      const x = pad + (chartW / data.length) * (i + 0.5);
      const barH = (v / max) * chartH;
      const y = pad + chartH - barH;

      const grad = ctx.createLinearGradient(0, y, 0, pad + chartH);
      grad.addColorStop(0, '#00e5ff');
      grad.addColorStop(1, '#a855f7');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.roundRect(x - barW / 2, y, barW, barH, 3);
      ctx.fill();

      ctx.fillStyle = '#8892a4';
      ctx.font = '10px system-ui';
      ctx.textAlign = 'center';
      ctx.fillText(labels[i], x, h - 10);
    });
  }

  _drawKnowledgeGraph(ctx, w, h) {
    const nodes = [
      { x: w * 0.2, y: h * 0.3, r: 12, label: 'AI', color: '#00e5ff' },
      { x: w * 0.5, y: h * 0.15, r: 10, label: 'NLP', color: '#a855f7' },
      { x: w * 0.8, y: h * 0.3, r: 14, label: 'ML', color: '#2ed573' },
      { x: w * 0.3, y: h * 0.7, r: 8, label: 'Vision', color: '#ffa502' },
      { x: w * 0.7, y: h * 0.7, r: 11, label: 'Robotics', color: '#ec4899' },
      { x: w * 0.5, y: h * 0.5, r: 16, label: 'Jarvis', color: '#00e5ff' },
    ];
    const edges = [[0, 5], [1, 5], [2, 5], [3, 5], [4, 5], [0, 1], [1, 2], [3, 4]];

    edges.forEach(([a, b]) => {
      ctx.beginPath();
      ctx.moveTo(nodes[a].x, nodes[a].y);
      ctx.lineTo(nodes[b].x, nodes[b].y);
      ctx.strokeStyle = 'rgba(255,255,255,0.1)';
      ctx.lineWidth = 1;
      ctx.stroke();
    });

    nodes.forEach(n => {
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
      ctx.fillStyle = n.color + '40';
      ctx.fill();
      ctx.strokeStyle = n.color;
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r * 0.6, 0, Math.PI * 2);
      ctx.fillStyle = n.color;
      ctx.fill();

      ctx.fillStyle = '#e4e8f1';
      ctx.font = 'bold 10px system-ui';
      ctx.textAlign = 'center';
      ctx.fillText(n.label, n.x, n.y + n.r + 14);
    });
  }

  /* ═══════════════════════════════════════════════════════
     Action Handlers
     ═══════════════════════════════════════════════════════ */

  async _handleAction(action, dataset) {
    switch (action) {
      case 'create-goal': {
        const title = document.getElementById('ad-goal-title')?.value;
        const desc = document.getElementById('ad-goal-desc')?.value;
        const deadline = document.getElementById('ad-goal-deadline')?.value;
        if (!title) return this.toast('Title required', 'warn');
        await this._api('/goals', { method: 'POST', body: { title, description: desc, deadline } });
        this.toast('Goal created!', 'success');
        this.render();
        break;
      }
      case 'search-context': {
        const q = document.getElementById('ad-ctx-search')?.value;
        if (q) {
          const res = await this._api(`/context/search?q=${encodeURIComponent(q)}`);
          this.toast(`Found ${res.count || 0} results`, 'info');
        }
        break;
      }
      case 'record-activity':
        await this._api('/patterns/record', { method: 'POST' });
        this.toast('Activity recorded', 'success');
        break;
      case 'process-email':
        await this._api('/email/process', { method: 'POST' });
        this.toast('Email processing started', 'info');
        this.render();
        break;
      case 'refresh-email':
        this.render();
        this.toast('Email refreshed', 'success');
        break;
      case 'search-contacts': {
        const q = document.getElementById('ad-contact-search')?.value;
        if (q) await this._api(`/phone/contacts?q=${encodeURIComponent(q)}`);
        break;
      }
      case 'send-sms':
        this.toast(`Opening SMS to ${dataset.contact}`, 'info');
        break;
      case 'call-contact':
        this.toast(`Calling ${dataset.contact}...`, 'info');
        break;
      case 'toggle-device':
        await this._api(`/smarthome/device/${dataset.id}/toggle`, { method: 'POST' });
        this.toast('Device toggled', 'success');
        break;
      case 'activate-scene':
        await this._api(`/smarthome/scene/${dataset.id}/activate`, { method: 'POST' });
        this.toast('Scene activated!', 'success');
        break;
      case 'run-workflow':
        await this._api(`/workflows/${dataset.id}/run`, { method: 'POST' });
        this.toast('Workflow started', 'success');
        break;
      case 'delete-workflow':
        if (confirm('Delete this workflow?')) {
          await this._api(`/workflows/${dataset.id}`, { method: 'DELETE' });
          this.toast('Workflow deleted', 'success');
          this.render();
        }
        break;
      case 'create-workflow':
        this.toast('Workflow creator opening...', 'info');
        break;
      case 'learn-skill': {
        const name = document.getElementById('ad-new-skill')?.value;
        if (name) {
          await this._api('/skills/learn', { method: 'POST', body: { name } });
          this.toast('Learning new skill!', 'success');
          this.render();
        }
        break;
      }
      case 'run-health-check':
        await this._api('/health/check', { method: 'POST' });
        this.toast('Health check running...', 'info');
        this.render();
        break;
      case 'auto-fix-health':
        await this._api('/health/autofix', { method: 'POST' });
        this.toast('Auto-fix initiated', 'info');
        break;
      case 'save-prefs':
        this.toast('Preferences saved!', 'success');
        break;
      case 'set-style':
        this.toast(`Response style: ${dataset.style}`, 'info');
        break;
      case 'toggle-night-mode':
        await this._api('/night/toggle', { method: 'POST' });
        this.toast('Night mode toggled', 'success');
        this.render();
        break;
      case 'save-night-schedule':
        this.toast('Night schedule saved!', 'success');
        break;
      case 'search-kg': {
        const q = document.getElementById('ad-kg-search')?.value;
        if (q) await this._api(`/knowledge/search?q=${encodeURIComponent(q)}`);
        break;
      }
      case 'log-mood': {
        const mood = document.getElementById('ad-mood-input')?.value;
        if (mood) {
          await this._api('/mood', { method: 'POST', body: { mood } });
          this.toast('Mood logged!', 'success');
          this.render();
        }
        break;
      }
      case 'toggle-habit':
        await this._api(`/habits/${dataset.id}/toggle`, { method: 'POST' });
        this.toast('Habit toggled', 'success');
        this.render();
        break;
      case 'add-habit': {
        const name = document.getElementById('ad-new-habit')?.value;
        if (name) {
          await this._api('/habits', { method: 'POST', body: { name } });
          this.toast('Habit added!', 'success');
          this.render();
        }
        break;
      }
      case 'add-watch-folder':
        this.toast('Folder picker opening...', 'info');
        break;
      default:
        this.toast(`Unknown action: ${action}`, 'warn');
    }
  }

  async _toggleAutoReply(ruleId, enabled) {
    await this._api(`/auto-reply/rules/${ruleId}`, { method: 'PUT', body: { enabled } });
    this.toast(`Rule ${enabled ? 'enabled' : 'disabled'}`, 'success');
  }

  /* ═══════════════════════════════════════════════════════
     Utility & Formatting Helpers
     ═══════════════════════════════════════════════════════ */

  _formatTime(date) {
    if (!date) return '';
    const d = new Date(date);
    if (isNaN(d)) return String(date);
    const now = new Date();
    const diff = now - d;
    if (diff < 60000) return 'just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return d.toLocaleDateString();
  }

  _formatBytes(bytes) {
    if (!bytes || bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  }

  _formatDuration(ms) {
    if (!ms) return '0s';
    const s = Math.floor(ms / 1000);
    if (s < 60) return `${s}s`;
    const m = Math.floor(s / 60);
    return `${m}m ${s % 60}s`;
  }

  _truncate(str, len = 60) {
    if (!str) return '';
    return str.length > len ? str.slice(0, len) + '...' : str;
  }

  _escapeHtml(str) {
    if (!str) return '';
    const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
    return String(str).replace(/[&<>"']/g, c => map[c]);
  }

  _debounce(fn, ms = 300) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), ms);
    };
  }

  /* ═══════════════════════════════════════════════════════
     Loading States & Skeletons
     ═══════════════════════════════════════════════════════ */

  _skeleton(count = 3) {
    let html = '';
    for (let i = 0; i < count; i++) {
      html += `
        <div style="padding:14px;margin-bottom:10px;background:rgba(255,255,255,0.03);border-radius:10px;border:1px solid var(--border)">
          <div style="height:12px;width:40%;background:rgba(255,255,255,0.06);border-radius:4px;margin-bottom:8px;animation:adskeleton 1.5s infinite"></div>
          <div style="height:10px;width:80%;background:rgba(255,255,255,0.04);border-radius:4px;margin-bottom:6px;animation:adskeleton 1.5s infinite 0.1s"></div>
          <div style="height:10px;width:60%;background:rgba(255,255,255,0.04);border-radius:4px;animation:adskeleton 1.5s infinite 0.2s"></div>
        </div>`;
    }
    return html;
  }

  _loadingCard(icon, title) {
    return this._card(icon, title, `
      <div style="text-align:center;padding:16px">
        <div class="ad-spinner" style="margin:0 auto 8px"></div>
        <div style="font-size:12px;color:var(--text-secondary)">Loading data...</div>
      </div>
    `);
  }

  /* ═══════════════════════════════════════════════════════
     Additional Visualization Helpers
     ═══════════════════════════════════════════════════════ */

  _miniSparkline(ctx, x, y, w, h, data, color) {
    if (!data || data.length < 2) return;
    const max = Math.max(...data) || 1;
    const step = w / (data.length - 1);
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    data.forEach((v, i) => {
      const px = x + step * i;
      const py = y + h - (v / max) * h;
      i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
    });
    ctx.stroke();
  }

  _drawHeatmap(ctx, x, y, w, h, data, cols, rows) {
    const cellW = w / cols;
    const cellH = h / rows;
    const max = Math.max(...data.flat()) || 1;
    data.forEach((row, r) => {
      row.forEach((v, c) => {
        const intensity = v / max;
        ctx.fillStyle = `rgba(0, 229, 255, ${intensity * 0.6})`;
        ctx.fillRect(x + c * cellW, y + r * cellH, cellW - 1, cellH - 1);
      });
    });
  }

  _drawGauge(ctx, cx, cy, r, value, max, color) {
    const startAngle = Math.PI * 0.75;
    const endAngle = Math.PI * 2.25;
    const valAngle = startAngle + (value / max) * (endAngle - startAngle);

    ctx.beginPath();
    ctx.arc(cx, cy, r, startAngle, endAngle);
    ctx.strokeStyle = 'rgba(255,255,255,0.08)';
    ctx.lineWidth = 8;
    ctx.lineCap = 'round';
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(cx, cy, r, startAngle, valAngle);
    ctx.strokeStyle = color;
    ctx.lineWidth = 8;
    ctx.lineCap = 'round';
    ctx.stroke();

    ctx.fillStyle = '#e4e8f1';
    ctx.font = 'bold 14px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText(`${Math.round(value)}%`, cx, cy + 5);
  }

  /* ═══════════════════════════════════════════════════════
     Keyboard Navigation
     ═══════════════════════════════════════════════════════ */

  _initKeyboardNav() {
    this._keyHandler = (e) => {
      if (!document.getElementById('ad-overlay').classList.contains('open')) return;
      if (e.key >= '1' && e.key <= '5') {
        const idx = parseInt(e.key) - 1;
        if (this.tiers[idx]) {
          this.activeTab = this.tiers[idx].id;
          this.render();
        }
      }
      if (e.key === 'r' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        this.render();
      }
      if (e.key === '/') {
        e.preventDefault();
        const searchInput = document.querySelector('#ad-ctx-search, #ad-kg-search, #ad-contact-search');
        if (searchInput) searchInput.focus();
      }
    };
    document.addEventListener('keydown', this._keyHandler);
  }

  /* ═══════════════════════════════════════════════════════
     Data Export & Import
     ═══════════════════════════════════════════════════════ */

  exportData(format = 'json') {
    const exportObj = {
      timestamp: new Date().toISOString(),
      activeTab: this.activeTab,
      tiers: this.tiers.map(t => ({ id: t.id, label: t.label, badge: t.badge }))
    };
    if (format === 'json') {
      const blob = new Blob([JSON.stringify(exportObj, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `jarvis-dashboard-export-${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
      this.toast('Dashboard data exported', 'success');
    }
    return exportObj;
  }

  /* ═══════════════════════════════════════════════════════
     Notification Sound
     ═══════════════════════════════════════════════════════ */

  _playNotificationSound() {
    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.frequency.value = 880;
      osc.type = 'sine';
      gain.gain.setValueAtTime(0.1, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.3);
      osc.start(audioCtx.currentTime);
      osc.stop(audioCtx.currentTime + 0.3);
    } catch (e) {
      // Audio not available
    }
  }

  /* ═══════════════════════════════════════════════════════
     Responsive Layout Manager
     ═══════════════════════════════════════════════════════ */

  _getResponsiveCols() {
    const w = window.innerWidth;
    if (w < 640) return 1;
    if (w < 1024) return 2;
    if (w < 1440) return 3;
    return 4;
  }

  _handleResize() {
    this._resizeTimer && clearTimeout(this._resizeTimer);
    this._resizeTimer = setTimeout(() => {
      document.querySelectorAll('.ad-chart-canvas').forEach(c => {
        const type = c.dataset.chart;
        if (type) this._drawChart(c, type);
      });
    }, 250);
  }

  /* ═══════════════════════════════════════════════════════
     Status Indicators
     ═══════════════════════════════════════════════════════ */

  _statusDot(status) {
    const colors = {
      online: 'var(--success)',
      active: 'var(--success)',
      healthy: 'var(--success)',
      warning: 'var(--warning)',
      degraded: 'var(--warning)',
      offline: 'var(--danger)',
      error: 'var(--danger)',
      disabled: 'var(--text-secondary)'
    };
    const color = colors[status] || 'var(--text-secondary)';
    return `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${color};margin-right:6px;box-shadow:0 0 6px ${color}"></span>`;
  }

  _statusBadge(status) {
    const classes = {
      online: 'ok', active: 'ok', healthy: 'ok',
      warning: 'warn', degraded: 'warn',
      offline: 'danger', error: 'danger',
      disabled: 'danger', idle: 'accent'
    };
    return `<span class="ad-badge ${classes[status] || 'accent'}">${status}</span>`;
  }

  /* ═══════════════════════════════════════════════════════
     Confirmation Dialogs
     ═══════════════════════════════════════════════════════ */

  _confirm(message) {
    return new Promise(resolve => {
      const overlay = document.createElement('div');
      overlay.className = 'ad-overlay open';
      overlay.style.zIndex = '100000';
      overlay.innerHTML = `
        <div style="background:var(--bg-primary);border:1px solid var(--border);border-radius:14px;padding:24px;max-width:380px;text-align:center">
          <div style="font-size:16px;color:var(--text-primary);margin-bottom:16px">${this._escapeHtml(message)}</div>
          <div class="ad-row" style="justify-content:center">
            <button class="ad-btn" id="ad-confirm-yes">Confirm</button>
            <button class="ad-btn danger" id="ad-confirm-no">Cancel</button>
          </div>
        </div>`;
      document.body.appendChild(overlay);
      overlay.querySelector('#ad-confirm-yes').onclick = () => { overlay.remove(); resolve(true); };
      overlay.querySelector('#ad-confirm-no').onclick = () => { overlay.remove(); resolve(false); };
      overlay.addEventListener('click', e => { if (e.target === overlay) { overlay.remove(); resolve(false); } });
    });
  }

  /* ═══════════════════════════════════════════════════════
     Timestamp Helpers
     ═══════════════════════════════════════════════════════ */

  _now() {
    return new Date().toISOString();
  }

  _todayKey() {
    return new Date().toISOString().split('T')[0];
  }

  _timeAgo(date) {
    return this._formatTime(date);
  }

  _relativeDate(days) {
    const d = new Date();
    d.setDate(d.getDate() + days);
    return d.toISOString().split('T')[0];
  }

  /* ═══════════════════════════════════════════════════════
     Batch API Operations
     ═══════════════════════════════════════════════════════ */

  async _batchFetch(paths) {
    const results = await Promise.allSettled(
      paths.map(p => this._api(p))
    );
    return results.map((r, i) => ({
      path: paths[i],
      data: r.status === 'fulfilled' ? r.value : { error: r.reason?.message || 'Failed' },
      ok: r.status === 'fulfilled' && !r.value.error
    }));
  }

  async _batchMutate(operations) {
    const results = await Promise.allSettled(
      operations.map(op => this._api(op.path, { method: op.method || 'POST', body: op.body }))
    );
    const failed = results.filter(r => r.status === 'rejected');
    if (failed.length) {
      this.toast(`${failed.length} operation(s) failed`, 'error');
    }
    return results;
  }

  /* ═══════════════════════════════════════════════════════
     Local Cache (IndexedDB-like via localStorage)
     ═══════════════════════════════════════════════════════ */

  _cacheKey(key) {
    return `jarvis_dash_${key}`;
  }

  _cacheGet(key) {
    try {
      const raw = localStorage.getItem(this._cacheKey(key));
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (parsed.expire && Date.now() > parsed.expire) {
        localStorage.removeItem(this._cacheKey(key));
        return null;
      }
      return parsed.value;
    } catch {
      return null;
    }
  }

  _cacheSet(key, value, ttlMs = 60000) {
    try {
      localStorage.setItem(this._cacheKey(key), JSON.stringify({
        value,
        expire: Date.now() + ttlMs,
        stored: Date.now()
      }));
    } catch {
      // Storage full
    }
  }

  _cacheClear() {
    Object.keys(localStorage)
      .filter(k => k.startsWith('jarvis_dash_'))
      .forEach(k => localStorage.removeItem(k));
  }

  /* ═══════════════════════════════════════════════════════
     Auto-Refresh Management
     ═══════════════════════════════════════════════════════ */

  setRefreshInterval(ms) {
    if (this.refreshInterval) clearInterval(this.refreshInterval);
    this.refreshInterval = setInterval(() => this.render(), ms);
  }

  pauseRefresh() {
    if (this.refreshInterval) clearInterval(this.refreshInterval);
    this.refreshInterval = null;
  }

  resumeRefresh() {
    this.setRefreshInterval(30000);
  }

  /* ═══════════════════════════════════════════════════════
     Analytics & Metrics
     ═══════════════════════════════════════════════════════ */

  _trackView(tab) {
    try {
      const views = JSON.parse(localStorage.getItem('jarvis_dash_views') || '{}');
      views[tab] = (views[tab] || 0) + 1;
      views._last = this._now();
      localStorage.setItem('jarvis_dash_views', JSON.stringify(views));
    } catch {
      // Ignore
    }
  }

  _getUsageStats() {
    try {
      return JSON.parse(localStorage.getItem('jarvis_dash_views') || '{}');
    } catch {
      return {};
    }
  }

  /* ═══════════════════════════════════════════════════════
     Accessibility
     ═══════════════════════════════════════════════════════ */

  _addA11yAttributes() {
    const panel = document.querySelector('.ad-panel');
    if (panel) {
      panel.setAttribute('role', 'dialog');
      panel.setAttribute('aria-label', 'Jarvis Automation Dashboard');
      panel.setAttribute('aria-modal', 'true');
    }
    document.querySelectorAll('.ad-tab').forEach(tab => {
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-selected', tab.classList.contains('active'));
    });
    document.querySelectorAll('.ad-btn').forEach(btn => {
      if (!btn.getAttribute('aria-label')) {
        btn.setAttribute('aria-label', btn.textContent.trim());
      }
    });
  }

  /* ═══════════════════════════════════════════════════════
     Print Support
     ═══════════════════════════════════════════════════════ */

  print() {
    const body = document.getElementById('ad-body');
    if (!body) return;
    const win = window.open('', '_blank');
    win.document.write(`
      <html><head><title>Jarvis Dashboard Export</title>
      <style>body{font-family:system-ui,sans-serif;padding:20px;background:#fff;color:#333}
      .ad-card{border:1px solid #ddd;border-radius:8px;padding:16px;margin-bottom:12px}
      .ad-card h3{color:#0066cc;margin:0 0 8px}
      .ad-badge{padding:2px 6px;border-radius:4px;font-size:10px;background:#eee}
      .ad-progress{height:6px;background:#eee;border-radius:3px;margin:4px 0}
      .ad-progress .bar{height:100%;background:#0066cc;border-radius:3px}</style>
      </head><body>
      <h1>🤖 Jarvis Automation Dashboard</h1>
      <p>Exported: ${new Date().toLocaleString()}</p>
      ${body.innerHTML}
      </body></html>
    `);
    win.document.close();
    win.print();
  }
}

window.AutomationDashboard = AutomationDashboard;
