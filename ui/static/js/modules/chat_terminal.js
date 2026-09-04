// =========================================================
// CHAT & TERMINAL MODULE (chat_terminal.js)
// =========================================================

import { state, escapeAndFormatHtml } from "./state.js";

const terminalStream = document.getElementById("terminal-stream");
const chatTyping = document.getElementById("chat-typing");
const mindStateText = document.getElementById("mind-state-text");
const mindStateBadge = document.getElementById("mind-state-badge");
const voiceEmotionText = document.getElementById("voice-emotion-text");
const voiceEmotionBadge = document.getElementById("voice-emotion-badge");
const interactiveCodeInput = document.getElementById("interactive-code-input");
const outputContentEl = document.getElementById("code-runner-output");
const execDurationTag = document.getElementById("exec-duration-tag");
const execFilenameEl = document.getElementById("exec-filename");
const execStatusBadge = document.getElementById("exec-status-badge");

// Track last sender and timestamp for message grouping
// Persona definition mapping for chat avatars, badges, and neon accents
export const AGENT_THEMES = {
  ALICE: {
    name: "ALICE",
    title: "Executive AI & Strategy Lead",
    role: "Strategic Lead",
    icon: "fa-chess-queen",
    color: "#38bdf8",
    badgeClass: "agent-alice",
  },
  BOB: {
    name: "BOB",
    title: "Linux Dev & OS Healer",
    role: "Linux Dev",
    icon: "fa-terminal",
    color: "#f97316",
    badgeClass: "agent-bob",
  },
  CAROL: {
    name: "CAROL",
    title: "Mobile ADB & Hardware Specialist",
    role: "Mobile/ADB",
    icon: "fa-mobile-alt",
    color: "#ef4444",
    badgeClass: "agent-carol",
  },
  DAVE: {
    name: "DAVE",
    title: "Cyber Threat & Global Intel Analyst",
    role: "Cyber Intel",
    icon: "fa-shield-alt",
    color: "#a855f7",
    badgeClass: "agent-dave",
  },
};

export function getAgentTheme(agent) {
  const key = (agent || "ALICE").toUpperCase();
  if (AGENT_THEMES[key]) return AGENT_THEMES[key];
  return {
    name: key,
    title: "Autonomous Agent",
    role: "Agent",
    icon: "fa-brain",
    color: "#00e5ff",
    badgeClass: "agent-alice",
  };
}

let lastSender = null;
let lastMessageTime = 0;
const GROUP_TIME_THRESHOLD = 60000; // 1 minute

export function appendChatMessage(
  sender,
  message,
  cssClass = "",
  agent = null,
) {
  if (!terminalStream) return;

  const now = new Date();
  const timeStr = now.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const senderUpper = (sender || "JARVIS").toUpperCase();
  const isUser = senderUpper === "USER";
  const isSystem = senderUpper === "SYSTEM";
  const resolvedAgent =
    agent ||
    (AGENT_THEMES[senderUpper]
      ? senderUpper
      : isUser || isSystem
        ? null
        : "ALICE");
  const groupingSender = resolvedAgent ? `AGENT_${resolvedAgent}` : sender;

  // Check if we can group with the previous message
  const isSameSender = groupingSender === lastSender;
  const timeDiff = now.getTime() - lastMessageTime;
  const shouldGroup =
    isSameSender &&
    timeDiff < GROUP_TIME_THRESHOLD &&
    !cssClass.includes("msg-system") &&
    !cssClass.includes("streaming-bubble");

  let targetGroup = null;

  if (shouldGroup) {
    // Append to the last matching group element
    const existingGroups = terminalStream.querySelectorAll(".chat-msg");
    for (let i = existingGroups.length - 1; i >= 0; i--) {
      const group = existingGroups[i];
      if (group.dataset.senderKey === groupingSender) {
        targetGroup = group;
        break;
      }
    }
  }

  if (shouldGroup && targetGroup) {
    // Append message to existing group
    const body = targetGroup.querySelector(".msg-body");
    const newTextDiv = document.createElement("div");
    newTextDiv.className = "msg-text-grouped";
    newTextDiv.innerHTML = escapeAndFormatHtml(message);
    body.appendChild(newTextDiv);
    terminalStream.scrollTop = terminalStream.scrollHeight;
    lastSender = groupingSender;
    lastMessageTime = now.getTime();
    return;
  }

  // Create new message card
  const msgCard = document.createElement("div");
  msgCard.dataset.senderKey = groupingSender;

  let icon = "fa-brain";
  let avatarStyle = "";
  let headerHtml = `<span>${sender}</span><span class="msg-time">${timeStr}</span>`;
  let cardClass = `chat-msg ${cssClass}`;

  if (isUser) {
    icon = "fa-user";
    headerHtml = `<span>USER</span><span class="msg-time">${timeStr}</span>`;
  } else if (isSystem) {
    icon = "fa-cog";
    headerHtml = `<span>SYSTEM</span><span class="msg-time">${timeStr}</span>`;
  } else {
    const theme = getAgentTheme(resolvedAgent);
    icon = theme.icon;
    avatarStyle = `style="border-color: ${theme.color}; color: ${theme.color}; box-shadow: 0 0 8px ${theme.color}33;"`;
    cardClass = `chat-msg msg-jarvis ${theme.badgeClass} ${cssClass}`;
    headerHtml = `
      <span style="color: ${theme.color}; font-weight: 700;">JARVIS [${theme.name}]</span>
      <span class="agent-role-pill" style="font-size: 0.7rem; color: ${theme.color}; border: 1px solid ${theme.color}40; background: ${theme.color}18; padding: 1px 6px; border-radius: 4px; margin-left: 6px;">${theme.role}</span>
      <span class="msg-time" style="margin-left: auto;">${timeStr}</span>
    `;
  }

  msgCard.className = cardClass;
  msgCard.innerHTML = `
    <div class="msg-avatar" ${avatarStyle}><i class="fas ${icon}"></i></div>
    <div class="msg-body">
      <div class="msg-header">
        ${headerHtml}
      </div>
      <div class="msg-text">${escapeAndFormatHtml(message)}</div>
    </div>
  `;

  terminalStream.appendChild(msgCard);
  terminalStream.scrollTop = terminalStream.scrollHeight;
  while (terminalStream.childNodes.length > 60) {
    terminalStream.removeChild(terminalStream.firstChild);
  }

  lastSender = groupingSender;
  lastMessageTime = now.getTime();
}

export function startStreamMessage(agent = "ALICE") {
  if (chatTyping) chatTyping.style.display = "none";
  if (!terminalStream) return;

  const theme = getAgentTheme(agent);
  const timeStr = new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const msgCard = document.createElement("div");
  msgCard.className = `chat-msg msg-jarvis streaming-bubble ${theme.badgeClass}`;
  msgCard.dataset.senderKey = `AGENT_${theme.name}`;
  msgCard.setAttribute("data-agent", theme.name);
  msgCard.innerHTML = `
    <div class="msg-avatar" style="border-color: ${theme.color}; color: ${theme.color}; box-shadow: 0 0 10px ${theme.color}40;">
      <i class="fas ${theme.icon}"></i>
    </div>
    <div class="msg-body">
      <div class="msg-header">
        <span style="color: ${theme.color}; font-weight: 700;">JARVIS [${theme.name}]</span>
        <span class="agent-role-pill" style="font-size: 0.7rem; color: ${theme.color}; border: 1px solid ${theme.color}40; background: ${theme.color}18; padding: 1px 6px; border-radius: 4px; margin-left: 6px;">${theme.role}</span>
        <span class="msg-time" style="margin-left: auto;">${timeStr}</span>
      </div>
      <div class="msg-text stream-text"></div>
    </div>
  `;
  terminalStream.appendChild(msgCard);
  state.currentStreamingMsgEl = msgCard;
  state.currentStreamingContentEl = msgCard.querySelector(".stream-text");
  state.currentStreamingAgent = theme.name;
  terminalStream.scrollTop = terminalStream.scrollHeight;
  updateAgentState("EXECUTING");
}

export function appendStreamToken(delta) {
  if (state.currentStreamingContentEl) {
    state.currentStreamingContentEl.textContent += delta;
    if (terminalStream) terminalStream.scrollTop = terminalStream.scrollHeight;
  }
}

export function finishStreamMessage(fullResponse, agent = null) {
  if (chatTyping) chatTyping.style.display = "none";
  const resolvedAgent = agent || state.currentStreamingAgent || "ALICE";
  if (state.currentStreamingContentEl) {
    state.currentStreamingContentEl.innerHTML =
      escapeAndFormatHtml(fullResponse);
    state.currentStreamingMsgEl?.classList.remove("streaming-bubble");
    state.currentStreamingMsgEl = null;
    state.currentStreamingContentEl = null;
    lastSender = `AGENT_${resolvedAgent}`;
    lastMessageTime = Date.now();
  } else {
    appendChatMessage("JARVIS", fullResponse, "msg-jarvis", resolvedAgent);
  }
  updateAgentState("STANDBY");
}

export function updateAgentState(status) {
  state.currentAgentState = status.toUpperCase();
  if (mindStateText) mindStateText.textContent = state.currentAgentState;

  if (mindStateBadge) {
    const dot =
      mindStateBadge.querySelector(".state-dot") ||
      mindStateBadge.querySelector(".th-dot");
    if (dot) {
      if (state.currentAgentState === "THINKING") {
        dot.style.color = "#ef4444";
        mindStateBadge.style.borderColor = "#ef4444";
      } else if (state.currentAgentState === "EXECUTING") {
        dot.style.color = "#10b981";
        mindStateBadge.style.borderColor = "#10b981";
      } else if (state.currentAgentState === "LISTENING") {
        dot.style.color = "#00e5ff";
        mindStateBadge.style.borderColor = "#00e5ff";
      } else {
        dot.style.color = "#64748b";
        mindStateBadge.style.borderColor = "rgba(255, 255, 255, 0.1)";
      }
    }
  }
}

export function updateEmotionIndicator(emo) {
  state.currentEmotion = emo;
  if (voiceEmotionText) voiceEmotionText.textContent = emo.emotion;
  if (voiceEmotionBadge) {
    voiceEmotionBadge.style.color = emo.color;
    voiceEmotionBadge.style.borderColor = emo.color;
    const dot = voiceEmotionBadge.querySelector(".emotion-dot");
    if (dot) {
      dot.style.background = emo.color;
      dot.style.boxShadow = `0 0 6px ${emo.color}`;
    }
  }

  // Update Body Theme based on Emotion
  const appBody = document.getElementById("app-body");
  if (appBody) {
    const emotionClass = `theme-emotion-${emo.emotion.toLowerCase()}`;
    // Remove previous emotion themes
    appBody.classList.remove(
      "theme-emotion-urgent",
      "theme-emotion-focus",
      "theme-emotion-curious",
      "theme-emotion-stressed",
      "theme-emotion-excited",
      "theme-emotion-calm",
    );
    // Add current emotion theme
    appBody.classList.add(emotionClass);
  }
}

export function updateCodeInspector(exec) {
  if (!exec) return;
  if (interactiveCodeInput && exec.code) {
    interactiveCodeInput.value = exec.code;
  }
  if (outputContentEl && exec.output) {
    outputContentEl.textContent = exec.output;
  }
  if (execDurationTag && exec.duration !== undefined) {
    execDurationTag.textContent = `${exec.duration}s`;
  }
  if (execFilenameEl && exec.title) {
    execFilenameEl.textContent = exec.title;
  }
  if (execStatusBadge) {
    execStatusBadge.textContent = exec.agent
      ? `AGENT: ${exec.agent}`
      : "SUCCESS";
  }
}
