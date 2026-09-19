// =========================================================
// WEBSOCKET MODULE (websocket.js)
// =========================================================

import {
  state,
  clientId,
  playSciFiSound,
  extractCleanMessage,
} from "./state.js";
import {
  state,
  clientId,
  playSciFiSound,
  extractCleanMessage,
  escapeHtml,
} from "./state.js";
import {
  appendChatMessage,
  startStreamMessage,
  appendStreamToken,
  finishStreamMessage,
  setupSpeechSyncMessage,
  updateAgentState,
  updateEmotionIndicator,
  updateCodeInspector,
  showLiveVoiceTranscription,
} from "./chat_terminal.js";
import {
  updateAgentRealTimeStatus,
  triggerAgentTaskSprint,
  triggerAgentVictory,
} from "./agent_town.js";
import { handleHudWsEvent } from "./hud_fx.js";

let ws = null;
const messageQueue = [];

export function getWebSocket() {
  return ws;
}

export function connectWS(callbacks = {}) {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${protocol}//${window.location.host}/ws/${clientId}`);

  ws.onopen = () => {
    // Keep console stream clean and uncluttered upon connection

    // Flush any commands queued while disconnected
    if (messageQueue.length > 0) {
      appendChatMessage(
        "SYSTEM",
        `Flushing ${messageQueue.length} queued command(s)...`,
        "msg-system",
      );
      while (messageQueue.length > 0) {
        const item = messageQueue.shift();
        sendCommand(item.command, item.callbacks, item.explicitTarget);
      }
    }
  };

  ws.onmessage = (e) => {
    try {
      const data = JSON.parse(e.data);
      handleServerMessage(data, callbacks);
    } catch (err) {
      console.error("WS Parse error", err);
    }
  };

  ws.onclose = () => {
    appendChatMessage(
      "SYSTEM",
      "Neural link disconnected. Re-syncing in 3s...",
      "msg-system",
    );
    setTimeout(() => connectWS(callbacks), 3000);
  };
}

export function handleServerMessage(data, callbacks = {}) {
  const statCpu = document.getElementById("stat-cpu");
  const statRam = document.getElementById("stat-ram");
  const statAdb = document.getElementById("stat-adb");
  const chatTyping = document.getElementById("chat-typing");

  if (data.type === "init" || data.type === "agent_status") {
    const agent = data.agent || (data.status && data.status.agent);
    const subAgents =
      data.sub_agents || (data.status && data.status.sub_agents);
    const execution =
      data.latest_execution || (data.status && data.status.latest_execution);

    if (data.circuits) {
      state.circuitsData = data.circuits;
      if (callbacks.onCircuitsUpdated)
        callbacks.onCircuitsUpdated(data.circuits);
    }

    if (agent) {
      updateAgentState(agent.status);
      if (agent.metrics) {
        const cpu = Math.round(agent.metrics.cpu_usage || 0);
        const ram = Math.round(agent.metrics.ram_usage || 0);
        if (statCpu) statCpu.textContent = `${cpu}%`;
        if (statRam) statRam.textContent = `${ram}%`;

        const svgCpu = document.getElementById("svg-cpu-fill");
        const valCpu = document.getElementById("telemetry-cpu-val");
        if (svgCpu)
          svgCpu.style.strokeDashoffset =
            251.2 * (1 - Math.min(100, Math.max(0, cpu)) / 100);
        if (valCpu) valCpu.textContent = `${cpu}%`;

        const svgRam = document.getElementById("svg-ram-fill");
        const valRam = document.getElementById("telemetry-ram-val");
        if (svgRam)
          svgRam.style.strokeDashoffset =
            251.2 * (1 - Math.min(100, Math.max(0, ram)) / 100);
        if (valRam) valRam.textContent = `${ram}%`;

        if (statAdb) {
          const connected = agent.metrics.phone_connected;
          statAdb.textContent = connected ? "ONLINE" : "OFFLINE";
          statAdb.style.color = connected
            ? "var(--neon-green)"
            : "var(--neon-silver)";
        }
      }
    }

    if (execution) {
      updateCodeInspector(execution);
    }

    if (subAgents && callbacks.onSubAgentsUpdated) {
      callbacks.onSubAgentsUpdated(subAgents);
      // NEW: Update Agent Town with real-time statuses
      updateAgentRealTimeStatus(subAgents);
      const valNodes = document.getElementById("telemetry-nodes-val");
      if (valNodes)
        valNodes.textContent = `${Object.keys(subAgents).length} / 4`;
    }
  } else if (data.type === "agent_delegation") {
    playSciFiSound("activate");
    // Animate living agent to desk in 3D Agent Town
    triggerAgentTaskSprint(data.agent, data.task);
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech(
        data.agent,
        `Stonic assigned: ${data.task.substring(0, 45)}...`,
      );
    }

    // Post delegation directive card to the Agents tab stream
    appendChatMessage(
      data.agent,
      `⚡ **[MISSION DELEGATED BY STONIC]**\nAssigned Directive: *"${data.task}"*\n⚙️ Running task execution in background...`,
      "msg-jarvis",
      data.agent,
    );

    // Show live feedback banner on Voice tab
    showLiveVoiceTranscription(
      `Stonic delegated task to ${data.agent}...`,
      false,
    );
  } else if (data.type === "stream_start") {
    const streamAgent =
      data.agent ||
      (state.activeConsoleTab === "agents"
        ? state.selectedAgent || "ALICE"
        : "STONIC");
    startStreamMessage(streamAgent);
  } else if (data.type === "stream_token") {
    appendStreamToken(data.delta);
  } else if (data.type === "emotion" && data.emotion) {
    updateEmotionIndicator(data.emotion);
  } else if (data.type === "chat_message") {
    // Voice-command pipeline messages (user transcript + Stonic reply)
    const isUser = data.role === "user";
    appendChatMessage(
      isUser ? "USER" : data.agent || "STONIC",
      data.message,
      isUser ? "msg-user" : "msg-jarvis",
      isUser ? null : data.agent || "STONIC",
    );
  } else if (data.type === "command_response") {
    const chatTypingVoice = document.getElementById("chat-typing");
    const chatTypingAgents = document.getElementById("chat-typing-agents");
    if (chatTypingVoice) chatTypingVoice.style.display = "none";
    if (chatTypingAgents) chatTypingAgents.style.display = "none";

    playSciFiSound("response");
    const targetAgent =
      data.agent ||
      (state.activeConsoleTab === "agents"
        ? state.selectedAgent || "ALICE"
        : "STONIC");
    const cleanText = extractCleanMessage(data.response);

    const isStonic = targetAgent === "STONIC" || targetAgent === "STONIC AI";
    let syncController = null;

    if (isStonic && callbacks.onSpeakVoice) {
      syncController = setupSpeechSyncMessage(cleanText, targetAgent);
    } else {
      finishStreamMessage(cleanText, targetAgent);
    }

    if (data.delegated_agent) {
      triggerAgentVictory(data.delegated_agent);
      appendChatMessage(
        data.delegated_agent,
        `✅ **[TASK COMPLETED & REPORTED TO STONIC]**\nFinished: *${data.command || "directive"}*\nTool: \`${data.tool || "automated"}\` (Duration: ${data.duration || 0}s)`,
        "msg-jarvis",
        data.delegated_agent,
      );
    } else {
      triggerAgentVictory(targetAgent);
    }

    if (data.emotion) {
      updateEmotionIndicator(data.emotion);
    }

    // INSTANT RESPONSE: Show text immediately, audio comes later via audio_chunk
    if (callbacks.onSpeakVoice) {
      if (data.audio_pending) {
        // Audio is being generated in background - show text, store sync controller for later
        if (state._pendingAudioTimer) clearTimeout(state._pendingAudioTimer);
        state._pendingAudioSync = syncController;
        state._pendingAudioTarget = targetAgent;
        state._pendingAudioText = cleanText;
        state._pendingAudioCallbacks = callbacks;
        state._pendingAudioEmotion = data.emotion;
        state._pendingAudioSpeechText = data.speech_text;

        // No browser fallback timer — wait for Gemini audio (no double voice)
        state._pendingAudioTimer = null;

        // Reveal text immediately without waiting for audio
        if (syncController) syncController.revealAll();
      } else if (data.audio_base64) {
        // Audio already available (non-stonic or fallback)
        const preloaded = {
          audio_base64: data.audio_base64,
          mime_type: data.mime_type,
        };
        callbacks.onSpeakVoice(
          cleanText,
          targetAgent,
          null,
          data.emotion,
          syncController,
          data.speech_text,
          preloaded,
        );
      } else {
        // No audio at all - just reveal text
        if (syncController) syncController.revealAll();
      }
    } else if (syncController) {
      syncController.revealAll();
    }

    if (data.execution) {
      updateCodeInspector(data.execution);
    }

    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech(
        data.delegated_agent || targetAgent,
        data.response.substring(0, 55) +
          (data.response.length > 55 ? "..." : ""),
      );
    }
  } else if (data.type === "audio_stream_start") {
    // STREAMING: Gemini PCM chunks incoming — start gapless playback now
    try {
      handleHudWsEvent({ type: "assistant_speaking" });
    } catch {}
    const ps = window._pcmStream;
    if (ps) {
      const targetAgent = data.agent || "STONIC";
      ps.start(data.sample_rate || 24000, () => {
        // Stream finished → duplex: re-open mic for next command
        try {
          if (typeof window._streamVoiceEnded === "function") {
            window._streamVoiceEnded(targetAgent);
          }
        } catch {}
      });
      // register fallback timer (audio_stream_end will deliver full WAV)
    }
  } else if (data.type === "audio_stream_chunk") {
    // STREAMING: raw PCM chunk → instant speaker output
    const ps = window._pcmStream;
    if (ps && data.audio_base64) {
      ps.pushChunk(data.audio_base64);
    }
  } else if (data.type === "audio_stream_end") {
    // STREAMING COMPLETE: PCM already played live — DON'T replay WAV (double voice).
    // Just finalize state (word-sync reveal + duplex mic reopen).
    const ps = window._pcmStream;
    if (ps) {
      ps.playing = false;
      if (ps.onFinished) {
        const cb = ps.onFinished;
        ps.onFinished = null;
        cb();
      }
    }
    if (state._pendingAudioSync) {
      try {
        state._pendingAudioSync.revealAll();
      } catch {}
      state._pendingAudioSync = null;
    }
    // clear pending
    state._pendingAudioTarget = null;
    state._pendingAudioText = null;
    state._pendingAudioCallbacks = null;
    state._pendingAudioEmotion = null;
    state._pendingAudioSpeechText = null;
    // duplex: reopen mic for next command
    if (state._pendingAudioCallbacks?.onSpeakVoice || callbacks.onSpeakVoice) {
      try {
        if (typeof window._streamVoiceEnded === "function")
          window._streamVoiceEnded(data.agent || "STONIC");
      } catch {}
    }
  } else if (data.type === "audio_chunk") {
    // AUDIO READY: Play immediately when TTS completes in background
    if (state._pendingAudioTimer) {
      clearTimeout(state._pendingAudioTimer);
      state._pendingAudioTimer = null;
    }
    const preloaded = {
      audio_base64: data.audio_base64,
      mime_type: data.mime_type,
    };
    const targetAgent = data.agent || "STONIC";

    // HUD FX: Stonic speaking → waveform animation
    try {
      handleHudWsEvent({ type: "assistant_speaking" });
    } catch {}

    if (
      state._pendingAudioCallbacks &&
      state._pendingAudioCallbacks.onSpeakVoice
    ) {
      // Play audio with pending sync controller
      state._pendingAudioCallbacks.onSpeakVoice(
        state._pendingAudioText,
        targetAgent,
        null,
        state._pendingAudioEmotion || data.emotion,
        state._pendingAudioSync,
        state._pendingAudioSpeechText,
        preloaded,
      );
    } else if (callbacks.onSpeakVoice) {
      // No pending state (e.g. voice-command pipeline) — play audio directly.
      // Chat text was already rendered via chat_message, so no word-sync needed.
      callbacks.onSpeakVoice(
        "",
        targetAgent,
        null,
        data.emotion || "Calm",
        null,
        null,
        preloaded,
      );
    }
    // Clear pending state
    state._pendingAudioSync = null;
    state._pendingAudioTarget = null;
    state._pendingAudioText = null;
    state._pendingAudioCallbacks = null;
    state._pendingAudioEmotion = null;
    state._pendingAudioSpeechText = null;
  } else if (data.type === "audio_fallback") {
    // Gemini unavailable this turn — no browser TTS, keep text only
    if (state._pendingAudioTimer) {
      clearTimeout(state._pendingAudioTimer);
      state._pendingAudioTimer = null;
    }
    state._pendingAudioSync = null;
    state._pendingAudioTarget = null;
    state._pendingAudioText = null;
    state._pendingAudioCallbacks = null;
    state._pendingAudioEmotion = null;
    state._pendingAudioSpeechText = null;
  } else if (data.type === "proactive_alert") {
    playSciFiSound("sentry_alert");
    appendChatMessage(
      data.agent || "BOB",
      `🛡️ **[PROACTIVE SENTRY ALERT]**\n${data.message}`,
      "msg-jarvis",
      data.agent || "BOB",
    );
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech(
        data.agent || "BOB",
        data.message.substring(0, 55) + "...",
      );
    }
  } else if (data.type === "companion_care") {
    playSciFiSound("activate");
    if (typeof window.showToast === "function") {
      window.showToast(`🌸 ${data.message}`, "memory");
    }
    appendChatMessage(
      "STONIC",
      `🌸 **[STONIC COMPANION CARE]**\n${data.message}`,
      "msg-jarvis",
      "STONIC",
    );
    if (callbacks.onSpeakVoice) {
      callbacks.onSpeakVoice(data.message, "STONIC", null, "Caring");
    }
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech("STONIC", data.message.substring(0, 55) + "...");
    }
  } else if (data.type === "whatsapp_incoming") {
    playSciFiSound("activate");
    const sender = data.sender || "Someone";
    const body = data.body || "";
    const prefix = data.is_group
      ? `WhatsApp [${data.group_name || "Group"}]`
      : "WhatsApp";
    const alertMsg = `💬 **[${prefix} — ${sender}]**\n"${body}"`;

    if (typeof window.showToast === "function") {
      window.showToast(`💬 ${sender}: ${body.substring(0, 40)}...`, "info");
    }

    appendChatMessage("STONIC", alertMsg, "msg-jarvis", "STONIC");

    // Push to Live Intelligence Feed
    const feedList = document.getElementById("feedList");
    if (feedList) {
      const feedItem = document.createElement("div");
      feedItem.className = "feed-item";
      feedItem.innerHTML = `
        <div class="feed-dot" style="background:#25D366; box-shadow: 0 0 8px #25D366;"></div>
        <div class="feed-content">
          <div class="feed-text"><strong style="color:#25D366;">${sender}:</strong> ${body}</div>
          <div class="feed-text"><strong style="color:#25D366;">${escapeHtml(sender)}:</strong> ${escapeHtml(body)}</div>
          <div class="feed-time">Just now</div>
        </div>
        <div class="feed-badge" style="color:#25D366; border-color:#25D366;">WA</div>
      `;
      feedList.insertBefore(feedItem, feedList.firstChild);
    }

    // Play Stonic voice reading the message!
    if (callbacks.onSpeakVoice) {
      const spokenText =
        data.speech_text ||
        `Aapko ${sender} ka WhatsApp message aaya hai: ${body}`;
      const preloaded = data.audio_base64
        ? { audio_base64: data.audio_base64, mime_type: data.mime_type }
        : null;
      callbacks.onSpeakVoice(
        spokenText,
        "STONIC",
        null,
        "Caring",
        null,
        null,
        preloaded,
      );
    }
  } else if (data.type === "chrono_event") {
    // Memory Brain 4.0: ChronoDaemon proactive events
    playSciFiSound("activate");
    const evt = data.data || {};
    const evtType = evt.type || "";

    if (evtType === "milestone_alert" || evtType === "milestone_reminder") {
      appendChatMessage(
        "STONIC",
        `ChronoDaemon Alert: ${evt.message || evt.event || "Special event detected"}`,
        "msg-jarvis",
        "STONIC",
      );
      if (typeof window.showToast === "function") {
        window.showToast(`ChronoDaemon: ${evt.event || evt.message}`, "memory");
      }
    } else if (evtType === "dream_consolidation") {
      appendChatMessage(
        "STONIC",
        `Dream Cycle Complete: ${evt.message || "Memory consolidation finished"}`,
        "msg-system",
        "STONIC",
      );
    } else if (evtType === "spaced_reinforcement") {
      appendChatMessage(
        "STONIC",
        `Spaced Repetition: ${evt.message || "Memories reinforced"}`,
        "msg-system",
        "STONIC",
      );
    } else if (evtType === "memory_health_alert") {
      appendChatMessage(
        "STONIC",
        `Memory Health Alert: ${evt.message || "Health check completed"}`,
        "msg-jarvis",
        "STONIC",
      );
      if (typeof window.showToast === "function") {
        window.showToast(
          `Memory Health: ${evt.grade} (${evt.score}/100)`,
          "memory",
        );
      }
    }
  } else if (data.type === "circuits_updated") {
    state.circuitsData = data.circuits;
    if (callbacks.onCircuitsUpdated) callbacks.onCircuitsUpdated(data.circuits);
  } else if (data.type === "memory_learned") {
    playSciFiSound("activate");
    const fact = data.fact || {};
    const key = (fact.key || "Fact")
      .replace(/[_-]/g, " ")
      .replace(/\b\w/g, (c) => c.toUpperCase());
    const val = fact.value || "";
    const cat = fact.category
      ? fact.category.replace(/[_-]/g, " ").toUpperCase()
      : "FACT";

    if (typeof window.showToast === "function") {
      window.showToast(
        `🧠 Stonic ne yaad rakh liya [${cat}]: ${key} ➔ "${val}"`,
        "memory",
      );
    }

    if (typeof window.renderMemoryItems === "function") {
      window.renderMemoryItems();
    }
  } else if (data.type === "whiteboard_draw" && callbacks.onWhiteboardDraw) {
    callbacks.onWhiteboardDraw(data);
  }

  // ── HUD FX events (system-control stack: tools, confirmations, voice) ──
  if (
    data.type === "tool_progress" ||
    data.type === "confirmation_request" ||
    data.type === "voice_command_result" ||
    data.type === "voice_partial_transcript" ||
    data.type === "voice_wake_word" ||
    data.type === "voice_barge_in" ||
    data.type === "assistant_speaking" ||
    data.type === "assistant_silent" ||
    data.emotion
  ) {
    try {
      handleHudWsEvent(data);
    } catch (err) {
      console.warn("[HUD FX] event error", err);
    }
  }
}

export function sendCommand(
  text,
  callbacks = {},
  explicitTarget = null,
  audioTelemetry = null,
) {
  if (!text || !text.trim()) return;
  const cmd = text.trim();
  const lower = cmd.toLowerCase();

  let routedAgent = "STONIC";
  if (explicitTarget) {
    routedAgent = explicitTarget.toUpperCase();
  } else if (state.activeConsoleTab === "agents") {
    if (/\b(bob|@bob)\b/i.test(cmd)) {
      routedAgent = "BOB";
    } else if (/\b(carol|@carol)\b/i.test(cmd)) {
      routedAgent = "CAROL";
    } else if (/\b(dave|@dave)\b/i.test(cmd)) {
      routedAgent = "DAVE";
    } else if (/\b(alice|@alice)\b/i.test(cmd)) {
      routedAgent = "ALICE";
    } else {
      routedAgent = (state.selectedAgent || "ALICE").toUpperCase();
    }
  } else {
    // Voice / Stonic tab: 1-on-1 direct channel with Stonic Core
    if (/\b(bob|@bob)\b/i.test(cmd)) {
      routedAgent = "BOB";
    } else if (/\b(carol|@carol)\b/i.test(cmd)) {
      routedAgent = "CAROL";
    } else if (/\b(dave|@dave)\b/i.test(cmd)) {
      routedAgent = "DAVE";
    } else if (/\b(alice|@alice)\b/i.test(cmd)) {
      routedAgent = "ALICE";
    } else {
      routedAgent = "STONIC";
    }
  }

  if (!ws || ws.readyState !== WebSocket.OPEN) {
    messageQueue.push({ command: cmd, callbacks, explicitTarget: routedAgent });
    appendChatMessage("USER", cmd, "msg-user", routedAgent);
    appendChatMessage(
      "SYSTEM",
      `⚠️ Neural link reconnecting. Command buffered for [${routedAgent}] (will auto-dispatch upon connect).`,
      "msg-system",
      routedAgent,
    );
    if (!ws || ws.readyState === WebSocket.CLOSED) {
      connectWS(callbacks);
    }
    return;
  }

  playSciFiSound("activate");
  appendChatMessage("USER", cmd, "msg-user", routedAgent);

  const activeTyping =
    routedAgent === "STONIC"
      ? document.getElementById("chat-typing")
      : document.getElementById("chat-typing-agents") ||
        document.getElementById("chat-typing");
  if (activeTyping) activeTyping.style.display = "flex";

  const wsPayload = {
    type: "command",
    command: cmd,
    target_agent: routedAgent,
  };
  if (audioTelemetry) {
    wsPayload.audio_telemetry = audioTelemetry;
  }
  ws.send(JSON.stringify(wsPayload));
  updateAgentState("THINKING");

  if (routedAgent === "CAROL") {
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech("CAROL", "Accessing Android ADB Bridge...");
    }
  } else if (routedAgent === "BOB") {
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech("BOB", "Executing Linux OS instruction...");
    }
  } else if (routedAgent === "DAVE") {
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech("DAVE", "Scanning global intelligence radar...");
    }
  } else if (routedAgent === "ALICE") {
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech("ALICE", "Processing strategic intent...");
    }
  } else {
    // STONIC Core
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech("STONIC", "Stonic Core AI processing request...");
    }
  }

  if (lower.includes("collaborate") || lower.includes("team")) {
    if (callbacks.onTeamCollaboration) callbacks.onTeamCollaboration(cmd);
  }

  // Trigger living agent physical sprint to desk
  triggerAgentTaskSprint(routedAgent, cmd);
}

export function syncCircuits(category, data) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(
      JSON.stringify({
        type: "sync_circuits",
        category: category,
        data: data,
      }),
    );
  }
}
