import { useState, useRef, useEffect } from 'react'
import { Send, Mic, MicOff, Image, Paperclip, Bot, User, Sparkles } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'


function MessageBubble({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex gap-2.5 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="w-7 h-7 rounded-full bg-brand/10 flex items-center justify-center shrink-0 mt-0.5">
          <Bot size={14} className="text-brand" />
        </div>
      )}
      <div className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
        isUser
          ? 'bg-brand text-white rounded-br-md'
          : 'bg-bg-elevated text-text rounded-bl-md'
      }`}>
        {msg.text}
      </div>
      {isUser && (
        <div className="w-7 h-7 rounded-full bg-bg-elevated flex items-center justify-center shrink-0 mt-0.5">
          <User size={14} className="text-text-muted" />
        </div>
      )}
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
  }, [messages])

  const handleSend = () => {
    if (!input.trim()) return
    const text = input.trim()
    setInput('')
    useSystemStore.getState().addMessage({ role: 'user', text })
    window._ws?.send(JSON.stringify({ type: 'command', command: text }))
    useSystemStore.getState().setTyping(true)
  }

  return (
    <div className="flex-1 flex flex-col bg-bg-card rounded-xl border border-border overflow-hidden min-h-0">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-border shrink-0">
        <div className="flex items-center gap-2">
          <Sparkles size={16} className="text-brand" />
          <span className="text-sm font-medium">Chat</span>
        </div>
        <div className="flex items-center gap-1.5 px-2 py-1 rounded-full bg-bg-elevated text-xs">
          <span className="w-2 h-2 rounded-full animate-pulse" style={{ background: emotion?.color || '#6366f1' }} />
          <span className="text-text-muted">{emotion?.emotion || 'Calm'}</span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 min-h-0">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-text-muted gap-3">
            <div className="w-14 h-14 rounded-2xl bg-brand/10 flex items-center justify-center">
              <Sparkles size={24} className="text-brand" />
            </div>
            <div className="text-center">
              <p className="text-sm font-medium text-text">Stonic AI</p>
              <p className="text-xs mt-1">Kuch bhi poocho, main yahan hoon.</p>
            </div>
          </div>
        )}
        {messages.map((msg, i) => <MessageBubble key={i} msg={msg} />)}
        {isTyping && (
          <div className="flex gap-2.5">
            <div className="w-7 h-7 rounded-full bg-brand/10 flex items-center justify-center shrink-0">
              <Bot size={14} className="text-brand" />
            </div>
            <div className="bg-bg-elevated rounded-2xl rounded-bl-md px-4 py-3 flex gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-text-muted animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-text-muted animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-text-muted animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input */}
      <div className="p-3 border-t border-border shrink-0">
        <div className="flex items-center gap-2 bg-bg-input rounded-xl px-3 py-2 border border-border focus-within:border-brand transition-colors">
          <button className="p-1.5 rounded-lg hover:bg-bg-elevated text-text-muted transition-colors">
            <Paperclip size={16} />
          </button>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
            placeholder="Message..."
            className="flex-1 bg-transparent text-sm outline-none placeholder:text-text-muted"
          />
          <button className="p-1.5 rounded-lg hover:bg-bg-elevated text-text-muted transition-colors">
            <Image size={16} />
          </button>
          <button
            onClick={() => setListening(!listening)}
            className={`p-1.5 rounded-lg transition-colors ${listening ? 'bg-accent-red text-white' : 'hover:bg-bg-elevated text-text-muted'}`}
          >
            {listening ? <MicOff size={16} /> : <Mic size={16} />}
          </button>
          <button
            onClick={handleSend}
            disabled={!input.trim()}
            className="p-1.5 rounded-lg bg-brand text-white hover:bg-brand-dark transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
          >
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  )
}
