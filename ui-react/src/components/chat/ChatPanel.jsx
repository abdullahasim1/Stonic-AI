import { useState, useRef, useEffect } from 'react'
import { Send, Mic, MicOff, Image, Paperclip, Bot, User, Sparkles, Zap } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'


function MessageBubble({ msg, index }) {
  const isUser = msg.role === 'user'
  return (
    <div
      className={`flex gap-2.5 animate-fade-in ${isUser ? 'justify-end' : 'justify-start'}`}
      style={{ animationDelay: `${Math.min(index * 20, 200)}ms` }}
    >
      {!isUser && (
        <div className="w-7 h-7 rounded-xl bg-brand/10 border border-brand/20 flex items-center justify-center shrink-0 mt-0.5">
          <Bot size={13} className="text-brand" />
        </div>
      )}
      <div
        className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-[13px] leading-relaxed transition-all ${
          isUser
            ? 'bg-gradient-to-br from-brand to-brand-dark text-white rounded-br-md shadow-lg shadow-brand/10'
            : 'glass rounded-bl-md glow-cyan-sm'
        }`}
      >
        {msg.text}
      </div>
      {isUser && (
        <div className="w-7 h-7 rounded-xl bg-white/5 border border-border flex items-center justify-center shrink-0 mt-0.5">
          <User size={13} className="text-text-muted" />
        </div>
      )}
    </div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex gap-2.5 animate-fade-in">
      <div className="w-7 h-7 rounded-xl bg-brand/10 border border-brand/20 flex items-center justify-center shrink-0">
        <Bot size={13} className="text-brand" />
      </div>
      <div className="glass rounded-2xl rounded-bl-md px-4 py-3 flex gap-1.5 items-center">
        <span className="w-1.5 h-1.5 rounded-full bg-brand animate-bounce" style={{ animationDelay: '0ms' }} />
        <span className="w-1.5 h-1.5 rounded-full bg-brand animate-bounce" style={{ animationDelay: '150ms' }} />
        <span className="w-1.5 h-1.5 rounded-full bg-brand animate-bounce" style={{ animationDelay: '300ms' }} />
        <span className="text-[11px] text-text-muted ml-2">thinking...</span>
      </div>
    </div>
  )
}

export default function ChatPanel() {
  const [input, setInput] = useState('')
  const [listening, setListening] = useState(false)
  const { messages, isTyping, emotion } = useSystemStore()
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isTyping])

  const handleSend = () => {
    if (!input.trim()) return
    const text = input.trim()
    setInput('')
    useSystemStore.getState().addMessage({ role: 'user', text })
    window._ws?.send(JSON.stringify({ type: 'command', command: text }))
    useSystemStore.getState().setTyping(true)
  }

  return (
    <div className="flex-1 flex flex-col glass rounded-2xl overflow-hidden min-h-0 animate-fade-in relative">
      {/* Scan line effect */}
      <div className="absolute inset-0 scanlines pointer-events-none z-10" />

      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-border shrink-0 relative z-20">
        <div className="flex items-center gap-2">
          <div className="w-6 h-6 rounded-lg bg-brand/20 flex items-center justify-center">
            <Zap size={12} className="text-brand" />
          </div>
          <span className="text-sm font-semibold tracking-wide">CHAT</span>
        </div>
        <div className="flex items-center gap-2 px-2.5 py-1 rounded-full glass text-[11px]">
          <span
            className="w-2 h-2 rounded-full animate-pulse"
            style={{ background: emotion?.color || '#22d3ee', boxShadow: `0 0 8px ${emotion?.color || '#22d3ee'}60` }}
          />
          <span className="text-text-muted">{emotion?.emotion || 'Calm'}</span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 min-h-0 relative z-20">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-text-muted gap-4 animate-fade-in">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand/20 to-accent-purple/20 border border-brand/20 flex items-center justify-center animate-pulse-glow">
              <Sparkles size={28} className="text-brand" />
            </div>
            <div className="text-center">
              <p className="text-sm font-semibold glow-text">STONIC AI</p>
              <p className="text-xs mt-1.5 text-text-muted">Kuch bhi poocho, main yahan hoon.</p>
            </div>
          </div>
        )}
        {messages.map((msg, i) => <MessageBubble key={i} msg={msg} index={i} />)}
        {isTyping && <TypingIndicator />}
        <div ref={endRef} />
      </div>

      {/* Input */}
      <div className="p-3 border-t border-border shrink-0 relative z-20">
        <div className="flex items-center gap-2 glass rounded-2xl px-3 py-2 border border-border/50 focus-within:border-brand/40 transition-all duration-300 focus-within:glow-cyan-sm">
          <button className="p-1.5 rounded-lg hover:bg-brand/10 text-text-muted hover:text-brand transition-all">
            <Paperclip size={15} />
          </button>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
            placeholder="Message..."
            className="flex-1 bg-transparent text-sm outline-none placeholder:text-text-muted"
          />
          <button className="p-1.5 rounded-lg hover:bg-brand/10 text-text-muted hover:text-brand transition-all">
            <Image size={15} />
          </button>
          <button
            onClick={() => setListening(!listening)}
            className={`p-1.5 rounded-lg transition-all ${listening ? 'bg-accent-red/20 text-accent-red border border-accent-red/30' : 'hover:bg-brand/10 text-text-muted hover:text-brand'}`}
          >
            {listening ? <MicOff size={15} /> : <Mic size={15} />}
          </button>
          <button
            onClick={handleSend}
            disabled={!input.trim()}
            className="p-1.5 rounded-lg bg-brand/20 text-brand hover:bg-brand/30 border border-brand/30 transition-all disabled:opacity-20 disabled:cursor-not-allowed"
          >
            <Send size={15} />
          </button>
        </div>
      </div>
    </div>
  )
}
