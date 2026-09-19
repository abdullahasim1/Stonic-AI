import { create } from 'zustand'

export const useSystemStore = create((set, get) => ({
  // System metrics
  cpu: 0,
  ram: 0,
  phoneConnected: false,
  uptime: '0s',
  activeAgent: 'STONIC',
  emotion: { emotion: 'Calm', color: '#6366f1' },

  // Chat
  messages: [],
  isTyping: false,
  streamText: '',
  streamAgent: null,

  // Voice
  isSpeaking: false,
  speakingAgent: null,
  speakingEmotion: null,

  // Circuits & data
  circuits: {},
  headlines: [],
  execution: null,

  // Whiteboard
  whiteboardDraws: [],

  // Actions
  setMetrics: (data) => set(data),
  setActiveAgent: (agent) => set({ activeAgent: agent }),
  setEmotion: (emotion) => set({ emotion }),
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg].slice(-200) })),
  setTyping: (v) => set({ isTyping: v }),

  setStreamAgent: (agent) => set({ streamAgent: agent, streamText: '' }),
  appendToStream: (delta) => set((s) => ({ streamText: s.streamText + delta })),
  finishStream: (text, agent) => set((s) => ({
    streamText: '',
    streamAgent: null,
    messages: [...s.messages, { role: 'assistant', text, agent: agent || s.streamAgent || 'STONIC' }].slice(-200),
  })),

  setSpeaking: (speaking, agent, emotion) => set({
    isSpeaking: speaking,
    speakingAgent: agent || null,
    speakingEmotion: emotion || null,
  }),

  setCircuits: (circuits) => set({ circuits }),
  setHeadlines: (headlines) => set({ headlines }),
  setExecution: (execution) => set({ execution }),

  addWhiteboardDraw: (data) => set((s) => ({
    whiteboardDraws: [...s.whiteboardDraws, data].slice(-500),
  })),
  clearWhiteboard: () => set({ whiteboardDraws: [] }),
}))
