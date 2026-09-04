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

export function appendChatMessage(sender, message, cssClass = "") {
  if (!terminalStream) return;
  const msgCard = document.createElement("div");
  msgCard.className = `chat-msg ${cssClass}`;

  const icon =
    sender === "USER"
      ? "fa-user"
      : sender === "JARVIS"
        ? "fa-brain"
        : "fa-terminal";
  const now = new Date();
  const timeStr = now.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  msgCard.innerHTML = `
    <div class="msg-avatar"><i class="fas ${icon}"></i></div>
    <div class="msg-body">
      <div class="msg-header">
        <span>${sender}</span>
        <span class="msg-time">${timeStr}</span>
      </div>
      <div class="msg-text">${escapeAndFormatHtml(message)}</div>
    </div>
  `;

  terminalStream.appendChild(msgCard);
  terminalStream.scrollTop = terminalStream.scrollHeight;
  while (terminalStream.childNodes.length > 60) {
    terminalStream.removeChild(terminalStream.firstChild);
  }
}

export function startStreamMessage(agent = "CORE") {
  if (chatTyping) chatTyping.style.display = "none";
  if (!terminalStream) return;

  const msgCard = document.createElement("div");
  msgCard.className = "chat-msg msg-jarvis streaming-bubble";
  msgCard.innerHTML = `
    <div class="msg-avatar"><i class="fas fa-brain"></i></div>
    <div class="msg-body">
      <div class="msg-header">
        <span>JARVIS [${agent}]</span>
        <span class="msg-time">${new Date().toLocaleTimeString()}</span>
      </div>
      <div class="msg-text stream-text"></div>
    </div>
  `;
  terminalStream.appendChild(msgCard);
  state.currentStreamingMsgEl = msgCard;
  state.currentStreamingContentEl = msgCard.querySelector(".stream-text");
  terminalStream.scrollTop = terminalStream.scrollHeight;
  updateAgentState("EXECUTING");
}

export function appendStreamToken(delta) {
  if (state.currentStreamingContentEl) {
    state.currentStreamingContentEl.textContent += delta;
    if (terminalStream) terminalStream.scrollTop = terminalStream.scrollHeight;
  }
}

export function finishStreamMessage(fullResponse) {
  if (chatTyping) chatTyping.style.display = "none";
  if (state.currentStreamingContentEl) {
    state.currentStreamingContentEl.innerHTML =
      escapeAndFormatHtml(fullResponse);
    state.currentStreamingMsgEl?.classList.remove("streaming-bubble");
    state.currentStreamingMsgEl = null;
    state.currentStreamingContentEl = null;
  } else {
    appendChatMessage("JARVIS", fullResponse, "msg-jarvis");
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
