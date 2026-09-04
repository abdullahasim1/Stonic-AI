// =========================================================
// WEBSOCKET MODULE (websocket.js)
// =========================================================

import { state, clientId, playSciFiSound } from "./state.js";
import {
  appendChatMessage,
  startStreamMessage,
  appendStreamToken,
  finishStreamMessage,
  updateAgentState,
  updateEmotionIndicator,
  updateCodeInspector,
} from "./chat_terminal.js";
import {
  updateAgentRealTimeStatus,
  triggerAgentTaskSprint,
  triggerAgentVictory,
} from "./agent_town.js?v=5.0";

let ws = null;
const messageQueue = [];

export function getWebSocket() {
  return ws;
}

export function connectWS(callbacks = {}) {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${protocol}//${window.location.host}/ws/${clientId}`);

  ws.onopen = () => {
    appendChatMessage(
      "SYSTEM",
      "Neural link synchronized. Autonomous OS Online with Modular Component Engine.",
      "msg-system",
    );

    // Flush any commands queued while disconnected
    if (messageQueue.length > 0) {
      appendChatMessage(
        "SYSTEM",
        `Flushing ${messageQueue.length} queued command(s)...`,
        "msg-system",
      );
      while (messageQueue.length > 0) {
        const item = messageQueue.shift();
        sendCommand(item.command, item.callbacks);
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
  } else if (data.type === "stream_start") {
    startStreamMessage(data.agent || "ALICE");
  } else if (data.type === "stream_token") {
    appendStreamToken(data.delta);
  } else if (data.type === "command_response") {
    if (chatTyping) chatTyping.style.display = "none";
    playSciFiSound("response");
    const targetAgent = data.agent || "ALICE";
    finishStreamMessage(data.response, targetAgent);

    if (data.emotion) {
      updateEmotionIndicator(data.emotion);
    }

    if (callbacks.onSpeakVoice) {
      callbacks.onSpeakVoice(data.response, targetAgent);
    }

    if (data.execution) {
      updateCodeInspector(data.execution);
    }

    triggerAgentVictory(targetAgent);
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech(
        targetAgent,
        data.response.substring(0, 55) +
          (data.response.length > 55 ? "..." : ""),
      );
    }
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
  } else if (data.type === "circuits_updated") {
    state.circuitsData = data.circuits;
    if (callbacks.onCircuitsUpdated) callbacks.onCircuitsUpdated(data.circuits);
  } else if (data.type === "whiteboard_draw" && callbacks.onWhiteboardDraw) {
    callbacks.onWhiteboardDraw(data);
  }
}

export function sendCommand(text, callbacks = {}) {
  if (!text || !text.trim()) return;
  const cmd = text.trim();
  const lower = cmd.toLowerCase();

  // 1. Direct Agent name addressing takes highest routing priority!
  let routedAgent = "ALICE";
  if (/\b(bob|@bob)\b/i.test(cmd)) {
    routedAgent = "BOB";
  } else if (/\b(carol|@carol)\b/i.test(cmd)) {
    routedAgent = "CAROL";
  } else if (/\b(dave|@dave)\b/i.test(cmd)) {
    routedAgent = "DAVE";
  } else if (/\b(alice|@alice)\b/i.test(cmd)) {
    routedAgent = "ALICE";
  } else if (
    lower.includes("phone") ||
    lower.includes("unlock") ||
    lower.includes("whatsapp") ||
    lower.includes("sms") ||
    lower.includes("adb") ||
    lower.includes("android")
  ) {
    routedAgent = "CAROL";
  } else if (
    lower.includes("system") ||
    lower.includes("run") ||
    lower.includes("media") ||
    lower.includes("process") ||
    lower.includes("screen") ||
    lower.includes("linux") ||
    lower.includes("bash") ||
    lower.includes("ram") ||
    lower.includes("cpu")
  ) {
    routedAgent = "BOB";
  } else if (
    lower.includes("weather") ||
    lower.includes("cyber") ||
    lower.includes("threat") ||
    lower.includes("iss") ||
    lower.includes("security") ||
    lower.includes("intel")
  ) {
    routedAgent = "DAVE";
  } else {
    routedAgent = "ALICE";
  }

  if (!ws || ws.readyState !== WebSocket.OPEN) {
    messageQueue.push({ command: cmd, callbacks });
    appendChatMessage("USER", cmd, "msg-user");
    appendChatMessage(
      "SYSTEM",
      `⚠️ Neural link reconnecting. Command buffered for [${routedAgent}] (will auto-dispatch upon connect).`,
      "msg-system",
    );
    if (!ws || ws.readyState === WebSocket.CLOSED) {
      connectWS(callbacks);
    }
    return;
  }

  playSciFiSound("activate");
  appendChatMessage("USER", cmd, "msg-user");
  const chatTyping = document.getElementById("chat-typing");
  if (chatTyping) chatTyping.style.display = "flex";

  ws.send(
    JSON.stringify({
      type: "command",
      command: cmd,
      target_agent: routedAgent,
    }),
  );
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
  } else {
    if (callbacks.onTownSpeech) {
      callbacks.onTownSpeech("ALICE", "Processing strategic intent...");
    }
  }

  if (lower.includes("collaborate") || lower.includes("team")) {
    if (callbacks.onTeamCollaboration) callbacks.onTeamCollaboration(cmd);
  }

  // Trigger immediate living agent physical sprint to desk!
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
