/* ═══════════════════════════════════════════════════════════════
   STONIC AI — Command Center V2 Controller
   All-in-one: WebSocket, commands, timeline, monitor, voice
   ═══════════════════════════════════════════════════════════════ */

(function() {
  'use strict';

  // ── Config ──
  const CLIENT_ID = 'web_' + Math.random().toString(36).substring(2, 8);
  const WS_URL = `ws://${window.location.hostname || 'localhost'}:${window.location.port || 8000}/ws/${CLIENT_ID}`;
  const RECONNECT_DELAY = 3000;
  const MAX_TIMELINE = 50;
  const MAX_FEED = 30;

  // ── State ──
  let ws = null;
  let connected = false;
  let streaming = false;
  let currentText = '';
  let startTime = Date.now();
  let commandCount = 0;
  let toolsUsed = 0;

  // ── DOM Cache ──
  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => document.querySelectorAll(sel);

  const els = {
    loading: $('#loadingScreen'),
    clock: $('#headerClock'),
    date: $('#headerDate'),
    statusDot: $('#statusDot'),
    statusValue: $('#statusValue'),
    commandInput: $('#commandInput'),
    sendBtn: $('#sendBtn'),
    micBtn: $('#voiceMicBtn'),
    voiceDot: $('#voiceDot'),
    voiceLabel: $('#voiceLabel'),
    voiceWaves: $('#voiceWaves'),
    timeline: $('#timelineList'),
    feed: $('#feedList'),
    workflowBar: $('#workflowBar'),
    workflowSteps: $('#workflowSteps'),
    statCommands: $('#statCommands'),
    statToolsUsed: $('#statToolsUsed'),
    statMemories: $('#statMemories'),
    statUptime: $('#statUptime'),
    gaugeCPU: $('#gaugeCPU'),
    gaugeRAM: $('#gaugeRAM'),
    gaugeDisk: $('#gaugeDisk'),
    cpuValue: $('#cpuValue'),
    ramValue: $('#ramValue'),
    diskValue: $('#diskValue'),
    settingsOverlay: $('#settingsOverlay'),
    settingsDrawer: $('#settingsDrawer'),
    settingsClose: $('#settingsClose'),
    btnSettings: $('#btnSettings'),
    orbName: $('.orb-name'),
  };

  // ── Initialize ──
  function init() {
    createParticles();
    startClock();
    connectWebSocket();
    bindEvents();
    fetchStats();
    init3DTilt();
    setInterval(fetchStats, 30000);
    setInterval(updateUptime, 60000);

    // Hide loading screen
    setTimeout(() => {
      els.loading.classList.add('hidden');
      setTimeout(() => els.loading.remove(), 500);
    }, 1500);
  }

  // ── 3D Tilt Effect on Cards ──
  function init3DTilt() {
    const cards = document.querySelectorAll('.wire-card, .overview-card, .llm-card');
    cards.forEach(card => {
      card.addEventListener('mousemove', (e) => {
        const rect = card.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        const centerX = rect.width / 2;
        const centerY = rect.height / 2;
        const rotateX = ((y - centerY) / centerY) * -5;
        const rotateY = ((x - centerX) / centerX) * 5;
        card.style.transform = `perspective(800px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateZ(8px)`;
      });
      card.addEventListener('mouseleave', () => {
        card.style.transform = '';
      });
    });

    // AI Core orb special parallax
    const orb = document.querySelector('.ai-core-orb');
    if (orb) {
      orb.addEventListener('mousemove', (e) => {
        const rect = orb.getBoundingClientRect();
        const x = (e.clientX - rect.left - rect.width/2) / rect.width;
        const y = (e.clientY - rect.top - rect.height/2) / rect.height;
        orb.style.transform = `translateY(-5px) rotateX(${y * -15}deg) rotateY(${x * 15}deg)`;
      });
      orb.addEventListener('mouseleave', () => {
        orb.style.transform = '';
      });
    }
  }

  // ── Particles Background ──
  function createParticles() {
    const container = document.getElementById('particles');
    for (let i = 0; i < 30; i++) {
      const p = document.createElement('div');
      p.className = 'particle';
      p.style.left = Math.random() * 100 + '%';
      p.style.animationDuration = (8 + Math.random() * 12) + 's';
      p.style.animationDelay = Math.random() * 10 + 's';
      p.style.width = p.style.height = (1 + Math.random() * 2) + 'px';
      container.appendChild(p);
    }
  }

  // ── Clock ──
  function startClock() {
    function update() {
      const now = new Date();
      const h = now.getHours();
      const m = String(now.getMinutes()).padStart(2, '0');
      const s = String(now.getSeconds()).padStart(2, '0');
      const ampm = h >= 12 ? 'pm' : 'am';
      const h12 = h % 12 || 12;
      els.clock.textContent = `${h12}:${m}:${s} ${ampm}`;

      const days = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
      const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
      els.date.textContent = `${days[now.getDay()]}, ${now.getDate()} ${months[now.getMonth()]} ${now.getFullYear()}`;
    }
    update();
    setInterval(update, 1000);
  }

  // ── Uptime ──
  function updateUptime() {
    const diff = Math.floor((Date.now() - startTime) / 60000);
    if (diff < 60) {
      els.statUptime.textContent = diff + 'm';
    } else {
      els.statUptime.textContent = Math.floor(diff / 60) + 'h ' + (diff % 60) + 'm';
    }
  }

  // ── WebSocket ──
  function connectWebSocket() {
    try {
      ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        connected = true;
        setConnectionStatus(true);
        addFeedItem('Connected to STONIC backend', 'success', 'ONLINE');
      };

      ws.onclose = () => {
        connected = false;
        setConnectionStatus(false);
        setTimeout(connectWebSocket, RECONNECT_DELAY);
      };

      ws.onerror = () => {
        setConnectionStatus(false);
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          handleMessage(msg);
        } catch(e) {
          console.error('WS parse error:', e);
        }
      };
    } catch(e) {
      setTimeout(connectWebSocket, RECONNECT_DELAY);
    }
  }

  function setConnectionStatus(ok) {
    els.statusDot.className = 'status-dot ' + (ok ? 'optimal' : 'error');
    els.statusValue.textContent = ok ? 'OPTIMAL' : 'OFFLINE';
    els.statusValue.style.color = ok ? 'var(--accent-green)' : 'var(--accent-red)';
  }

  // ── Message Handler ──
  function handleMessage(msg) {
    const type = msg.type;

    switch(type) {
      case 'init':
        if (msg.agents) $('#ovAgents').textContent = Object.keys(msg.agents).length + ' ready';
        break;
      case 'stream_start':
        onStreamStart(msg);
        break;
      case 'stream_token':
        onStreamToken(msg);
        break;
      case 'command_response':
        onCommandResponse(msg);
        break;
      case 'agent_delegation':
        onDelegation(msg);
        break;
      case 'agent_status':
        // Agent status update (voice, process, etc)
        if (msg.status === 'listening') setVoiceStatus('listening');
        else if (msg.status === 'thinking') setVoiceStatus('processing');
        else if (msg.status === 'speaking') setVoiceStatus('processing');
        else if (msg.status === 'idle') setVoiceStatus('ready');
        break;
      case 'assistant_speaking':
        setVoiceStatus('processing');
        els.voiceLabel.textContent = 'Speaking...';
        break;
      case 'assistant_silent':
        setVoiceStatus('ready');
        break;
      case 'proactive_alert':
        addFeedItem(msg.message || msg.text || 'Proactive alert', 'warning', 'AUTO');
        addTimelineItem('info', 'Proactive', msg.message || msg.text || '', '');
        break;
      case 'audio_chunk':
        // Streaming audio chunk
        if (msg.audio_base64) playAudio(msg.audio_base64, msg.mime_type || 'audio/mpeg');
        break;
      case 'voice_listening':
        setVoiceStatus('listening');
        break;
      case 'voice_processing':
        setVoiceStatus('processing');
        break;
      case 'voice_error':
        setVoiceStatus('error');
        break;
      case 'voice_ready':
        setVoiceStatus('ready');
        break;
      case 'audio_response':
        if (msg.audio_base64) playAudio(msg.audio_base64, msg.mime_type || 'audio/mpeg');
        break;
      case 'proactive_result':
        onProactiveResult(msg);
        break;
      case 'system_stats':
        updateSystemStats(msg);
        break;
      default:
        // Unknown type — log once, don't spam
        break;
    }
  }

  // ── Stream Handlers ──
  function onStreamStart(msg) {
    streaming = true;
    currentText = '';
    els.commandInput.value = '';
    els.commandInput.placeholder = 'STONIC is thinking...';

    // Show workflow bar
    showWorkflow([
      { icon: '🧠', label: 'THINK', status: 'active' },
      { icon: '⚡', label: 'ACT', status: 'pending' },
      { icon: '👁', label: 'OBSERVE', status: 'pending' },
      { icon: '✓', label: 'RESPOND', status: 'pending' },
    ]);

    // Add thinking entry to timeline
    addTimelineItem('thinking', 'Processing command...', msg.command, '');
  }

  function onStreamToken(msg) {
    currentText += (msg.delta || '');
    // Could display streaming text in a dedicated area
  }

  function onCommandResponse(msg) {
    streaming = false;
    els.commandInput.placeholder = 'Talk to STONIC — I am listening...';
    commandCount++;
    els.statCommands.textContent = commandCount;

    const response = msg.response || '';
    const duration = msg.duration ? msg.duration.toFixed(1) + 's' : '';
    const tool = msg.tool;
    const agent = msg.delegated_agent || msg.agent || 'STONIC';

    if (tool) {
      toolsUsed++;
      els.statToolsUsed.textContent = toolsUsed;
    }

    // Update workflow to done
    showWorkflow([
      { icon: '🧠', label: 'THINK', status: 'done' },
      { icon: '⚡', label: 'ACT', status: 'done' },
      { icon: '👁', label: 'OBSERVE', status: 'done' },
      { icon: '✓', label: 'RESPOND', status: 'done' },
    ]);

    setTimeout(() => hideWorkflow(), 3000);

    // Add to timeline
    const icon = tool ? 'success' : 'info';
    const action = tool ? `Used ${tool}` : `Responded via ${agent}`;
    addTimelineItem(icon, action, response.substring(0, 120), duration);

    // Add to feed
    const feedText = response.substring(0, 200) || 'Task completed';
    addFeedItem(feedText, 'info', agent);

    // If audio pending, note it
    if (msg.audio_pending) {
      addTimelineItem('info', 'Generating audio...', 'TTS synthesis in progress', '');
    }
  }

  function onDelegation(msg) {
    addTimelineItem('info',
      `Delegated to ${msg.agent}`,
      msg.task || 'Sub-agent task',
      ''
    );
  }

  function onProactiveResult(msg) {
    addFeedItem(msg.message || 'Proactive update', 'info', 'AUTO');
    addTimelineItem('info', 'Proactive action', msg.message || '', '');
  }

  // ── Timeline ──
  function addTimelineItem(type, action, detail, duration) {
    const now = new Date();
    const time = String(now.getHours()).padStart(2,'0') + ':' + String(now.getMinutes()).padStart(2,'0');

    const icons = {
      success: '<i class="fas fa-check"></i>',
      error: '<i class="fas fa-times"></i>',
      warning: '<i class="fas fa-exclamation"></i>',
      info: '<i class="fas fa-info"></i>',
      thinking: '<i class="fas fa-brain"></i>',
    };

    const item = document.createElement('div');
    item.className = 'timeline-item animate-in';
    item.innerHTML = `
      <div class="timeline-time">${time}</div>
      <div class="timeline-icon ${type}">${icons[type] || icons.info}</div>
      <div class="timeline-content">
        <div class="timeline-action">${escapeHtml(action)}</div>
        <div class="timeline-detail">${escapeHtml(detail)}</div>
      </div>
      ${duration ? `<div class="timeline-duration">${duration}</div>` : ''}
    `;

    els.timeline.insertBefore(item, els.timeline.firstChild);

    // Trim old items
    while (els.timeline.children.length > MAX_TIMELINE) {
      els.timeline.removeChild(els.timeline.lastChild);
    }
  }

  // ── Feed ──
  function addFeedItem(text, type, badge) {
    const now = new Date();
    const timeStr = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });

    const item = document.createElement('div');
    item.className = 'feed-item animate-in';
    item.innerHTML = `
      <div class="feed-dot ${type}"></div>
      <div class="feed-content">
        <div class="feed-text">${escapeHtml(text)}</div>
        <div class="feed-time">${timeStr}</div>
      </div>
      ${badge ? `<div class="feed-badge ${type}">${badge}</div>` : ''}
    `;

    els.feed.insertBefore(item, els.feed.firstChild);

    while (els.feed.children.length > MAX_FEED) {
      els.feed.removeChild(els.feed.lastChild);
    }
  }

  // ── Workflow Visualization ──
  function showWorkflow(steps) {
    els.workflowBar.classList.add('active');
    els.workflowSteps.innerHTML = '';

    steps.forEach((step, i) => {
      const el = document.createElement('div');
      el.className = `workflow-step ${step.status}`;
      el.innerHTML = `
        <div class="step-icon">${step.icon}</div>
        <div class="step-label">${step.label}</div>
      `;
      els.workflowSteps.appendChild(el);

      if (i < steps.length - 1) {
        const arrow = document.createElement('div');
        arrow.className = 'workflow-arrow';
        arrow.innerHTML = '<i class="fas fa-chevron-right"></i>';
        els.workflowSteps.appendChild(arrow);
      }
    });
  }

  function hideWorkflow() {
    els.workflowBar.classList.remove('active');
  }

  // ── Voice Status ──
  function setVoiceStatus(status) {
    const dot = els.voiceDot;
    const label = els.voiceLabel;
    const waves = els.voiceWaves;

    dot.className = 'voice-dot';
    waves.style.display = 'none';

    switch(status) {
      case 'listening':
        dot.classList.add('listening');
        label.textContent = 'Listening...';
        waves.style.display = 'flex';
        break;
      case 'processing':
        dot.classList.add('processing');
        label.textContent = 'Processing...';
        break;
      case 'error':
        dot.classList.add('error');
        label.textContent = 'Voice Error';
        break;
      default:
        label.textContent = 'Voice Ready';
    }
  }

  // ── System Stats ──
  function updateSystemStats(msg) {
    if (msg.cpu !== undefined) {
      const cpu = Math.round(msg.cpu);
      els.cpuValue.textContent = cpu + '%';
      els.gaugeCPU.setAttribute('stroke-dashoffset', 100 - cpu);
    }
    if (msg.ram !== undefined) {
      const ram = Math.round(msg.ram);
      els.ramValue.textContent = ram + '%';
      els.gaugeRAM.setAttribute('stroke-dashoffset', 100 - ram);
    }
    if (msg.disk !== undefined) {
      const disk = Math.round(msg.disk);
      els.diskValue.textContent = disk + '%';
      els.gaugeDisk.setAttribute('stroke-dashoffset', 100 - disk);
    }
  }

  // ── Fetch Stats ──
  async function fetchStats() {
    try {
      const [memRes, goalRes, routineRes] = await Promise.all([
        fetch('/api/memory/overview').catch(() => null),
        fetch('/api/goals').catch(() => null),
        fetch('/api/routines').catch(() => null),
      ]);

      if (memRes && memRes.ok) {
        const mem = await memRes.json();
        const count = mem.total_facts || mem.total_memories || mem.total || 0;
        els.statMemories.textContent = count;
        $('#ovMemory').textContent = count + ' memories';
      }

      if (goalRes && goalRes.ok) {
        const goals = await goalRes.json();
        const list = goals.goals || goals || [];
        const active = Array.isArray(list) ? list.filter(g => g.status === 'active').length : 0;
        $('#ovGoals').textContent = active + ' active';
      }

      // System monitor
      const sysRes = await fetch('/api/system/status').catch(() => null);
      if (sysRes && sysRes.ok) {
        const sys = await sysRes.json();
        updateSystemStats(sys);
      }
    } catch(e) {
      console.warn('Stats fetch error:', e);
    }
  }

  // ── Audio Playback ──
  function playAudio(base64, mime) {
    try {
      const binary = atob(base64);
      const bytes = new Uint8Array(binary.length);
      for (let i = 0; i < binary.length; i++) {
        bytes[i] = binary.charCodeAt(i);
      }
      const blob = new Blob([bytes], { type: mime });
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audio.onended = () => URL.revokeObjectURL(url);
      audio.play().catch(e => console.warn('Audio play error:', e));
    } catch(e) {
      console.warn('Audio decode error:', e);
    }
  }

  // ── Send Command ──
  function sendCommand(text) {
    if (!text || !text.trim() || !connected) return;

    const cmd = text.trim();
    els.commandInput.value = '';

    // Add to timeline as user input
    addTimelineItem('info', 'You said', cmd, '');

    // Send via WebSocket
    ws.send(JSON.stringify({
      type: 'command',
      command: cmd
    }));
  }

  // ── Event Bindings ──
  function bindEvents() {
    // Command input
    els.commandInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendCommand(els.commandInput.value);
      }
    });

    // Send button
    els.sendBtn.addEventListener('click', () => {
      sendCommand(els.commandInput.value);
    });

    // Mic button
    els.micBtn.addEventListener('click', () => {
      if (connected) {
        ws.send(JSON.stringify({ type: 'voice_start' }));
        setVoiceStatus('listening');
      }
    });

    // Quick commands
    $$('.cmd-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const cmd = btn.getAttribute('data-cmd');
        if (cmd) sendCommand(cmd);
      });
    });

    // Settings
    els.btnSettings.addEventListener('click', () => {
      els.settingsOverlay.classList.add('open');
      els.settingsDrawer.classList.add('open');
    });

    els.settingsClose.addEventListener('click', closeSettings);
    els.settingsOverlay.addEventListener('click', closeSettings);

    // Toggle switches
    $$('.toggle').forEach(toggle => {
      toggle.addEventListener('click', () => {
        toggle.classList.toggle('active');
      });
    });

    // Nav items
    $$('.nav-item').forEach(item => {
      item.addEventListener('click', () => {
        $$('.nav-item').forEach(n => n.classList.remove('active'));
        item.classList.add('active');
      });
    });

    // Overview cards
    $$('.overview-card').forEach(card => {
      card.addEventListener('click', () => {
        const action = card.getAttribute('data-action');
        if (action) sendCommand(`show me ${action} details`);
      });
    });

    // Executive briefing
    $('#execBriefing').addEventListener('click', () => {
      sendCommand('give me an executive briefing of today');
    });

    // Input show/hide send button
    els.commandInput.addEventListener('input', () => {
      els.sendBtn.style.display = els.commandInput.value ? 'flex' : 'none';
    });
  }

  function closeSettings() {
    els.settingsOverlay.classList.remove('open');
    els.settingsDrawer.classList.remove('open');
  }

  // ── Utilities ──
  function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
              .replace(/"/g, '&quot;').replace(/'/g, '&#039;');
  }

  // ── Boot ──
  document.addEventListener('DOMContentLoaded', init);

})();
