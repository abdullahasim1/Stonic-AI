// =========================================================
// CHAT & TERMINAL MODULE (chat_terminal.js)
// =========================================================

import {
  state,
  escapeAndFormatHtml,
  playSciFiSound,
  extractCleanMessage,
} from "./state.js";
import { updateEmotionHalo } from "./layout_manager.js";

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
  STONIC: {
    name: "STONIC AI",
    title: "Central Neural Core & Voice Intelligence",
    role: "Core AI",
    icon: "fa-brain",
    color: "#00f3ff",
    badgeClass: "agent-stonic",
  },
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

export const AGENT_QUICK_PROMPTS = {
  ALICE: [
    "Executive morning briefing",
    "Coordinate team sync",
    "System architecture review",
    "Active missions summary",
  ],
  BOB: [
    "Check CPU & RAM usage",
    "Clean system memory",
    "Start coding workspace",
    "Check top heavy processes",
  ],
  CAROL: [
    "Check phone battery",
    "Scan notifications",
    "Check ADB connection",
    "Read incoming SMS",
  ],
  DAVE: [
    "Run cyber threat audit",
    "Check security radar",
    "Scan network anomalies",
    "Local weather & satellites",
  ],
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

function getTargetStream(agent = null) {
  const isAgent =
    agent &&
    agent.toUpperCase() !== "STONIC" &&
    agent.toUpperCase() !== "JARVIS" &&
    agent.toUpperCase() !== "SYSTEM" &&
    agent.toUpperCase() !== "USER";
  if (state.activeConsoleTab === "agents" || isAgent) {
    const agentsStream = document.getElementById("terminal-stream-agents");
    if (agentsStream) return agentsStream;
  }
  return (
    document.getElementById("terminal-stream") ||
    document.getElementById("terminal-stream-voice")
  );
}

function getActiveTypingIndicator() {
  if (state.activeConsoleTab === "agents") {
    return (
      document.getElementById("chat-typing-agents") ||
      document.getElementById("chat-typing")
    );
  }
  return document.getElementById("chat-typing");
}

export function showLiveVoiceTranscription(text, isFinal = false, isError = false) {
  const banner = document.getElementById("live-voice-banner");
  const transcriptEl = document.getElementById("live-voice-transcript");
  if (!banner || !transcriptEl) return;

  if (!text || !text.trim()) {
    banner.style.display = "none";
    return;
  }

  banner.style.display = "flex";
  transcriptEl.textContent = text;

  if (isError) {
    // Mic / transcription errors stay visible until dismissed — never auto-hide.
    transcriptEl.style.color = "#ff5d5d";
    return;
  }

  if (isFinal) {
    transcriptEl.style.color = "#00f3ff";
    setTimeout(() => {
      banner.style.display = "none";
      transcriptEl.textContent = "Listening...";
      transcriptEl.style.color = "#ffffff";
    }, 2000);
  } else {
    transcriptEl.style.color = "#ffffff";
  }
}

export function initConsoleTabs() {
  const tabVoiceBtn = document.getElementById("tab-btn-voice");
  const tabAgentsBtn = document.getElementById("tab-btn-agents");
  const viewVoice = document.getElementById("view-voice-console");
  const viewAgents = document.getElementById("view-agents-console");
  const modeBadge = document.getElementById("console-mode-badge");

  function switchToVoice() {
    if (tabVoiceBtn) tabVoiceBtn.classList.add("active");
    if (tabAgentsBtn) tabAgentsBtn.classList.remove("active");
    if (viewVoice) {
      viewVoice.style.display = "flex";
      viewVoice.classList.add("active-view");
    }
    if (viewAgents) {
      viewAgents.style.display = "none";
      viewAgents.classList.remove("active-view");
    }
    if (modeBadge) modeBadge.textContent = "STONIC CORE";
    state.activeConsoleTab = "voice";
    playSciFiSound("activate");
  }

  function switchToAgents() {
    if (tabAgentsBtn) tabAgentsBtn.classList.add("active");
    if (tabVoiceBtn) tabVoiceBtn.classList.remove("active");
    if (viewVoice) {
      viewVoice.style.display = "none";
      viewVoice.classList.remove("active-view");
    }
    if (viewAgents) {
      viewAgents.style.display = "flex";
      viewAgents.classList.add("active-view");
    }
    if (modeBadge) modeBadge.textContent = state.selectedAgent || "ALICE";
    state.activeConsoleTab = "agents";
    playSciFiSound("activate");
  }

  if (tabVoiceBtn) {
    tabVoiceBtn.onclick = (e) => {
      e.preventDefault();
      switchToVoice();
    };
  }

  if (tabAgentsBtn) {
    tabAgentsBtn.onclick = (e) => {
      e.preventDefault();
      switchToAgents();
    };
  }

  window.switchConsoleTab = (tab) => {
    if (tab === "agents") switchToAgents();
    else switchToVoice();
  };

  const cancelBtn = document.getElementById("live-transcript-cancel");
  if (cancelBtn) {
    cancelBtn.onclick = (e) => {
      e.preventDefault();
      showLiveVoiceTranscription("", true);
    };
  }
}

export function initAgentSwitcher(onSelectPrompt) {
  const chips = document.querySelectorAll(".agent-chip");
  const contextTitle = document.getElementById("agent-context-title");
  const contextSub = document.getElementById("agent-context-sub");
  const contextDot = document.getElementById("agent-context-dot");
  const promptContainer = document.getElementById("agent-quick-prompts");
  const agentInput = document.getElementById("command-input-box-agents");
  const modeBadge = document.getElementById("console-mode-badge");

  function selectAgent(agentKey) {
    state.selectedAgent = agentKey;
    chips.forEach((c) => {
      if (c.dataset.agent === agentKey) c.classList.add("active");
      const a = c.getAttribute("data-agent") || c.dataset?.agent;
      if (a === agentKey) c.classList.add("active");
      else c.classList.remove("active");
    });

    const theme = AGENT_THEMES[agentKey] || AGENT_THEMES.ALICE;
    if (contextTitle)
      contextTitle.textContent = `Direct Channel: ${theme.name}`;
    if (contextSub) contextSub.textContent = `// ${theme.title}`;
    if (contextDot) {
      contextDot.className = `agent-context-dot dot-${agentKey.toLowerCase()}`;
    }
    if (agentInput) {
      agentInput.placeholder = `Direct message to ${theme.name}...`;
    }
    if (state.activeConsoleTab === "agents" && modeBadge) {
      modeBadge.textContent = agentKey;
    }

    if (promptContainer) {
      promptContainer.innerHTML = "";
      const prompts = AGENT_QUICK_PROMPTS[agentKey] || [];
      prompts.forEach((promptText) => {
        const btn = document.createElement("button");
        btn.className = "quick-prompt-btn";
        btn.textContent = promptText;
        btn.addEventListener("click", () => {
          if (agentInput) agentInput.value = promptText;
          if (onSelectPrompt) onSelectPrompt(promptText, agentKey);
        });
        promptContainer.appendChild(btn);
      });
    }
  }

  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      const agent = chip.getAttribute("data-agent") || chip.dataset?.agent;
      if (agent) selectAgent(agent);
    });
  });

  selectAgent(state.selectedAgent || "ALICE");
}

export function appendChatMessage(
  sender,
  message,
  cssClass = "",
  agent = null,
) {
  const targetStream = getTargetStream(
    agent || (sender === "STONIC" ? "STONIC" : null),
  );
  if (!targetStream) return;

  const now = new Date();
  const timeStr = now.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const senderUpper = (sender || "STONIC").toUpperCase();
  const isUser = senderUpper === "USER";
  const isSystem = senderUpper === "SYSTEM";
  const resolvedAgent =
    agent ||
    (AGENT_THEMES[senderUpper]
      ? senderUpper
      : isUser || isSystem
        ? null
        : state.activeConsoleTab === "agents"
          ? state.selectedAgent || "ALICE"
          : "STONIC");
  const groupingSender = resolvedAgent ? `AGENT_${resolvedAgent}` : sender;

  // Check if we can group with the previous message
  // DISABLED: Each message gets its own card for clean step-by-step layout
  const isSameSender = groupingSender === lastSender;
  const timeDiff = now.getTime() - lastMessageTime;
  const shouldGroup = false;

  let targetGroup = null;

  if (shouldGroup) {
    const existingGroups = targetStream.querySelectorAll(".chat-msg");
    for (let i = existingGroups.length - 1; i >= 0; i--) {
      const group = existingGroups[i];
      if (group.dataset.senderKey === groupingSender) {
        targetGroup = group;
        break;
      }
    }
  }

  if (shouldGroup && targetGroup) {
    const body = targetGroup.querySelector(".msg-body");
    const newTextDiv = document.createElement("div");
    newTextDiv.className = "msg-text-grouped";
    newTextDiv.innerHTML = escapeAndFormatHtml(message);
    body.appendChild(newTextDiv);
    targetStream.scrollTop = targetStream.scrollHeight;
    lastSender = groupingSender;
    lastMessageTime = now.getTime();
    return;
  }

  // Clean any raw JSON envelopes from incoming messages
  const cleanMessage = extractCleanMessage(message);

  // Create new message card
  const msgCard = document.createElement("div");
  msgCard.dataset.senderKey = groupingSender;

  let icon = "fa-brain";
  let avatarStyle = "";
  let headerHtml = `<span>${sender}</span><span class="msg-time">${timeStr}</span>`;
  let cardClass = `chat-msg ${cssClass}`;

  if (isUser) {
    icon = "fa-user";
    headerHtml = `<span style="color: var(--neon-orange); font-weight: 700;">You</span><span class="msg-time" style="margin-left: auto;">${timeStr}</span>`;
  } else if (isSystem) {
    icon = "fa-cog";
    headerHtml = `<span style="color: var(--neon-cyan); font-weight: 700;">SYSTEM</span><span class="msg-time" style="margin-left: auto;">${timeStr}</span>`;
  } else {
    const theme = getAgentTheme(resolvedAgent);
    icon = theme.icon;
    avatarStyle = `style="border-color: ${theme.color}; color: ${theme.color}; box-shadow: 0 0 8px ${theme.color}33;"`;
    cardClass = `chat-msg msg-jarvis ${theme.badgeClass} ${cssClass}`;

    const displayName =
      theme.name === "STONIC AI" || theme.name === "STONIC"
        ? "Stonic"
        : theme.name;
    headerHtml = `
      <span style="color: ${theme.color}; font-weight: 700;">${displayName}</span>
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
      <div class="msg-text">${escapeAndFormatHtml(cleanMessage)}</div>
    </div>
  `;

  targetStream.appendChild(msgCard);
  targetStream.scrollTop = targetStream.scrollHeight;
  while (targetStream.childNodes.length > 80) {
    targetStream.removeChild(targetStream.firstChild);
  }

  lastSender = groupingSender;
  lastMessageTime = now.getTime();
}

let activeSpeechSyncController = null;

export function startStreamMessage(agent = "STONIC") {
  const activeTyping = getActiveTypingIndicator();
  if (activeTyping) activeTyping.style.display = "none";

  // Finalize any previous pending speech sync
  if (activeSpeechSyncController) {
    activeSpeechSyncController.revealAll();
    activeSpeechSyncController = null;
  }

  const targetStream = getTargetStream(agent);
  if (!targetStream) return;

  const theme = getAgentTheme(agent);
  const isStonic = theme.name === "STONIC AI" || theme.name === "STONIC";
  const displayName = isStonic ? "Stonic" : theme.name;
  const timeStr = new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const msgCard = document.createElement("div");
  msgCard.className = `chat-msg msg-jarvis streaming-bubble ${theme.badgeClass}`;
  msgCard.dataset.senderKey = `AGENT_${theme.name}`;
  msgCard.setAttribute("data-agent", theme.name);

  const initialContent = `<span class="speech-cursor"></span>`;

  msgCard.innerHTML = `
    <div class="msg-avatar" style="border-color: ${theme.color}; color: ${theme.color}; box-shadow: 0 0 10px ${theme.color}40;">
      <i class="fas ${theme.icon}"></i>
    </div>
    <div class="msg-body">
      <div class="msg-header">
        <span style="color: ${theme.color}; font-weight: 700;">${displayName}</span>
        <span class="msg-time" style="margin-left: auto;">${timeStr}</span>
      </div>
      <div class="msg-text stream-text">${initialContent}</div>
    </div>
  `;
  targetStream.appendChild(msgCard);
  state.currentStreamingMsgEl = msgCard;
  state.currentStreamingContentEl = msgCard.querySelector(".stream-text");
  state.currentStreamingAgent = theme.name;
  state.currentStreamingStream = targetStream;
  targetStream.scrollTop = targetStream.scrollHeight;
  updateAgentState("EXECUTING");
}

export function appendStreamToken(delta) {
  if (state.currentStreamingContentEl) {
    // If the streaming element still contains initial cursor or indicator, clear it
    const placeholder = state.currentStreamingContentEl.querySelector(
      ".speech-cursor, .speech-sync-indicator",
    );
    if (placeholder) {
      placeholder.remove();
    }

    state.currentStreamingContentEl.textContent += delta;
    // Realtime guard against raw JSON token streaming
    const cur = state.currentStreamingContentEl.textContent.trim();
    if (
      cur.startsWith("{\n") ||
      cur.startsWith('{"action"') ||
      cur.startsWith('{"reply"')
    ) {
      const extracted = extractCleanMessage(cur);
      if (extracted && extracted !== cur) {
        state.currentStreamingContentEl.textContent = extracted;
      }
    }
    if (state.currentStreamingStream) {
      state.currentStreamingStream.scrollTop =
        state.currentStreamingStream.scrollHeight;
    }
  }
}

export function finishStreamMessage(fullResponse, agent = null) {
  const activeTyping = getActiveTypingIndicator();
  if (activeTyping) activeTyping.style.display = "none";

  const resolvedAgent =
    agent ||
    state.currentStreamingAgent ||
    (state.activeConsoleTab === "agents"
      ? state.selectedAgent || "ALICE"
      : "STONIC");

  const cleanResponse = extractCleanMessage(fullResponse);

  if (state.currentStreamingContentEl) {
    state.currentStreamingContentEl.innerHTML =
      escapeAndFormatHtml(cleanResponse);
    state.currentStreamingMsgEl?.classList.remove("streaming-bubble");
    state.currentStreamingMsgEl = null;
    state.currentStreamingContentEl = null;
    state.currentStreamingStream = null;
    lastSender = `AGENT_${resolvedAgent}`;
    lastMessageTime = Date.now();
  } else {
    appendChatMessage(
      resolvedAgent === "STONIC" || resolvedAgent === "STONIC AI"
        ? "Stonic"
        : resolvedAgent,
      cleanResponse,
      "msg-jarvis",
      resolvedAgent,
    );
  }
  updateAgentState("STANDBY");
}

export function setupSpeechSyncMessage(fullResponse, agent = "STONIC") {
  const activeTyping = getActiveTypingIndicator();
  if (activeTyping) activeTyping.style.display = "none";

  if (activeSpeechSyncController) {
    activeSpeechSyncController.revealAll();
    activeSpeechSyncController = null;
  }

  const resolvedAgent =
    agent ||
    state.currentStreamingAgent ||
    (state.activeConsoleTab === "agents"
      ? state.selectedAgent || "ALICE"
      : "STONIC");

  const cleanResponse = extractCleanMessage(fullResponse);
  const targetStream = getTargetStream(resolvedAgent);

  let msgCard = state.currentStreamingMsgEl;
  let contentEl = state.currentStreamingContentEl;

  if (!msgCard || !contentEl) {
    const theme = getAgentTheme(resolvedAgent);
    const displayName =
      theme.name === "STONIC AI" || theme.name === "STONIC"
        ? "Stonic"
        : theme.name;
    const timeStr = new Date().toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });

    msgCard = document.createElement("div");
    msgCard.className = `chat-msg msg-jarvis streaming-bubble ${theme.badgeClass}`;
    msgCard.dataset.senderKey = `AGENT_${theme.name}`;
    msgCard.setAttribute("data-agent", theme.name);
    msgCard.innerHTML = `
      <div class="msg-avatar" style="border-color: ${theme.color}; color: ${theme.color}; box-shadow: 0 0 10px ${theme.color}40;">
        <i class="fas ${theme.icon}"></i>
      </div>
      <div class="msg-body">
        <div class="msg-header">
          <span style="color: ${theme.color}; font-weight: 700;">${displayName}</span>
          <span class="msg-time" style="margin-left: auto;">${timeStr}</span>
        </div>
        <div class="msg-text stream-text"></div>
      </div>
    `;
    if (targetStream) {
      targetStream.appendChild(msgCard);
      targetStream.scrollTop = targetStream.scrollHeight;
    }
    contentEl = msgCard.querySelector(".stream-text");
  }

  // ── Speech-Synchronized Word-by-Word Typing ───────────────────────────────
  if (contentEl) {
    contentEl.innerHTML = '<span class="speech-cursor"></span>';
  }

  const words = cleanResponse.split(/(\s+)/);
  let currentWordIdx = 0;
  let intervalId = null;
  let isRevealed = false;

  const revealAll = () => {
    if (isRevealed) return;
    isRevealed = true;
    if (safetyTimer) clearTimeout(safetyTimer);
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
    if (contentEl) {
      contentEl.innerHTML = escapeAndFormatHtml(cleanResponse);
    }
    if (msgCard) {
      msgCard.classList.remove("streaming-bubble");
    }
    state.currentStreamingMsgEl = null;
    state.currentStreamingContentEl = null;
    state.currentStreamingStream = null;
    lastSender = `AGENT_${resolvedAgent}`;
    lastMessageTime = Date.now();
    updateAgentState("STANDBY");
    if (targetStream) {
      targetStream.scrollTop = targetStream.scrollHeight;
    }

    // ── RLHF Feedback Buttons (👍 ❤️ 👎) — only for STONIC responses ──────
    if (msgCard && (resolvedAgent === "STONIC" || resolvedAgent === "stonic")) {
      const feedbackBar = document.createElement("div");
      feedbackBar.className = "rlhf-feedback-bar";
      feedbackBar.style.cssText = `
        display: flex; gap: 6px; margin-top: 6px; margin-left: 48px;
        opacity: 0.7; transition: opacity 0.2s;
      `;
      feedbackBar.addEventListener(
        "mouseenter",
        () => (feedbackBar.style.opacity = "1"),
      );
      feedbackBar.addEventListener(
        "mouseleave",
        () => (feedbackBar.style.opacity = "0.7"),
      );

      const feedbackOptions = [
        { emoji: "❤️", value: "love", title: "Perfect response!" },
        { emoji: "👍", value: "like", title: "Good response" },
        { emoji: "👎", value: "dislike", title: "Not great" },
      ];

      const lastUserMsg = (() => {
        const msgs = targetStream
          ? targetStream.querySelectorAll(".msg-user")
          : [];
        return msgs.length
          ? msgs[msgs.length - 1]
              ?.querySelector(".msg-text")
              ?.textContent?.trim() || ""
          : "";
      })();
      const responseText = cleanResponse;

      feedbackOptions.forEach(({ emoji, value, title }) => {
        const btn = document.createElement("button");
        btn.textContent = emoji;
        btn.title = title;
        btn.style.cssText = `
          background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.12);
          border-radius: 12px; padding: 2px 8px; cursor: pointer; font-size: 14px;
          color: #fff; transition: background 0.15s, transform 0.1s;
        `;
        btn.addEventListener(
          "mouseenter",
          () => (btn.style.background = "rgba(255,255,255,0.15)"),
        );
        btn.addEventListener(
          "mouseleave",
          () => (btn.style.background = "rgba(255,255,255,0.05)"),
        );
        btn.addEventListener("click", async () => {
          feedbackBar.querySelectorAll("button").forEach((b) => {
            b.style.background = "rgba(255,255,255,0.05)";
            b.style.transform = "scale(1)";
          });
          btn.style.background =
            value === "love"
              ? "rgba(255,60,90,0.35)"
              : value === "like"
                ? "rgba(0,200,100,0.3)"
                : "rgba(255,80,80,0.3)";
          btn.style.transform = "scale(1.2)";
          try {
            await fetch("/api/training/feedback", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                query: lastUserMsg,
                response: responseText,
                feedback: value,
              }),
            });
          } catch (e) {
            console.warn("[RLHF] Feedback post failed:", e);
          }
        });
        feedbackBar.appendChild(btn);
      });

      if (msgCard.parentNode) {
        msgCard.parentNode.insertBefore(feedbackBar, msgCard.nextSibling);
      } else if (targetStream) {
        targetStream.appendChild(feedbackBar);
      }
    }
    // ── End RLHF Buttons ─────────────────────────────────────────────────────

    if (activeSpeechSyncController === controller) {
      activeSpeechSyncController = null;
    }
  };

  const revealWordByWord = (durationMs) => {
    if (isRevealed) return;
    if (safetyTimer) clearTimeout(safetyTimer);
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
    if (contentEl) {
      contentEl.innerHTML = '<span class="speech-cursor"></span>';
    }

    const tokenCount = Math.max(
      1,
      words.filter((w) => w.trim().length > 0).length,
    );
    const targetDuration =
      durationMs && !isNaN(durationMs) && durationMs > 500
        ? durationMs
        : tokenCount * 220;
    const intervalMs = Math.max(
      35,
      Math.min(300, Math.round(targetDuration / Math.max(1, words.length))),
    );

    let displayedText = "";
    currentWordIdx = 0;
    intervalId = setInterval(() => {
      if (currentWordIdx >= words.length) {
        clearInterval(intervalId);
        intervalId = null;
        revealAll();
        return;
      }
      displayedText += words[currentWordIdx];
      currentWordIdx++;
      if (contentEl) {
        contentEl.innerHTML =
          escapeAndFormatHtml(displayedText) +
          '<span class="speech-cursor"></span>';
        if (targetStream) {
          targetStream.scrollTop = targetStream.scrollHeight;
        }
      }
    }, intervalMs);
  };

  // Safety fallback: if audio doesn't start within 3s, type naturally
  const safetyTimer = setTimeout(() => {
    if (!isRevealed && currentWordIdx === 0) {
      revealWordByWord();
    }
  }, 3000);

  const controller = {
    revealWordByWord,
    revealAll,
  };

  activeSpeechSyncController = controller;
  return controller;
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
  if (!emo) return;
  state.currentEmotion = emo;

  const emoText =
    document.getElementById("voice-emotion-text") || voiceEmotionText;
  const emoBadge =
    document.getElementById("voice-emotion-badge") || voiceEmotionBadge;

  const emoColor = emo.color || "#06b6d4";
  const emoIcon = emo.icon || "fa-feather";
  const emoName = emo.emotion || "Calm";

  if (emoText) emoText.textContent = emoName;
  if (emoBadge) {
    emoBadge.style.color = emoColor;
    emoBadge.style.borderColor = `${emoColor}80`;
    emoBadge.style.boxShadow = `0 0 10px ${emoColor}33`;
    const dot = emoBadge.querySelector(".emotion-dot");
    if (dot) {
      dot.style.background = emoColor;
      dot.style.boxShadow = `0 0 8px ${emoColor}`;
    }
  }

  // Update active streaming message emotion pill if present
  const streamPill = document.getElementById("stream-emotion-pill");
  if (streamPill && emoName) {
    streamPill.style.color = emoColor;
    streamPill.style.borderColor = `${emoColor}60`;
    streamPill.style.background = `${emoColor}15`;
    streamPill.innerHTML = `<i class="fas ${emoIcon}"></i> ${emoName}`;
  }

  // Synchronize 3D particle core visualizer
  if (window._updateCoreEmotion) {
    window._updateCoreEmotion(emoName);
  }

  // Trigger Ambient Emotion Halo
  updateEmotionHalo(emoName);

  // Update Body Theme based on Emotion
  const appBody = document.getElementById("app-body");
  if (appBody && emoName) {
    const emotionClass = `theme-emotion-${emoName.toLowerCase()}`;
    // Remove previous emotion themes
    appBody.classList.remove(
      "theme-emotion-urgent",
      "theme-emotion-focus",
      "theme-emotion-curious",
      "theme-emotion-stressed",
      "theme-emotion-excited",
      "theme-emotion-calm",
      "theme-emotion-empathetic",
      "theme-emotion-happy",
      "theme-emotion-playful",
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
