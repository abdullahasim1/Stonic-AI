import { useState, useRef, useEffect } from 'react'
import { Send, Mic, MicOff, Image, Paperclip, Bot, User, Sparkles, Zap } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { useSystemStore } from '../../store/systemStore'


function MessageBubble({ msg, index }) {
  const isUser = msg.role === 'user'
  return (
    <motion.div
      initial={{ opacity: 0, y: 15, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.3, delay: Math.min(index * 0.03, 0.3) }}
      className={`flex gap-2.5 ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      {!isUser && (
        <div className="w-7 h-7 rounded-xl bg-brand/10 border border-brand/20 flex items-center justify-center shrink-0 mt-0.5">
          <Bot size={13} className="text-brand" />
        </div>
      )}
      <motion.div
        whileHover={{ scale: 1.01, z: 5 }}
        className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-[13px] leading-relaxed ${
          isUser
            ? 'bg-gradient-to-br from-brand to-brand-dark text-white rounded-br-md shadow-lg shadow-brand/10'
            : 'glass rounded-bl-md glow-cyan-sm'
        }`}
        style={{ transformStyle: 'preserve-3d' }}
      >
        {msg.text}
      </motion.div>
      {isUser && (
        <div className="w-7 h-7 rounded-xl bg-white/5 border border-border flex items-center justify-center shrink-0 mt-0.5">
          <User size={13} className="text-text-muted" />
        </div>
      )}
    </motion.div>
  )
}

function TypingIndicator() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className="flex gap-2.5"
    >
      <div className="w-7 h-7 rounded-xl bg-brand/10 border border-brand/20 flex items-center justify-center shrink-0">
        <Bot size={13} className="text-brand" />
      </div>
      <div className="glass rounded-2xl rounded-bl-md px-4 py-3 flex gap-1.5 items-center">
        <motion.span
          className="w-1.5 h-1.5 rounded-full bg-brand"
          animate={{ y: [0, -6, 0] }}
          transition={{ duration: 0.6, repeat: Infinity, delay: 0 }}
        />
        <motion.span
          className="w-1.5 h-1.5 rounded-full bg-brand"
          animate={{ y: [0, -6, 0] }}
          transition={{ duration: 0.6, repeat: Infinity, delay: 0.15 }}
        />
        <motion.span
          className="w-1.5 h-1.5 rounded-full bg-brand"
          animate={{ y: [0, -6, 0] }}
          transition={{ duration: 0.6, repeat: Infinity, delay: 0.3 }}
        />
        <span className="text-[11px] text-text-muted ml-2">thinking...</span>
      </div>
    </motion.div>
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
    <motion.div
      initial={{ opacity: 0, rotateY: -5 }}
      animate={{ opacity: 1, rotateY: 0 }}
      transition={{ duration: 0.5 }}
      className="flex-1 flex flex-col glass rounded-2xl overflow-hidden min-h-0 relative"
      style={{ perspective: 1200, transformStyle: 'preserve-3d' }}
    >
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
        <motion.div
          className="flex items-center gap-2 px-2.5 py-1 rounded-full glass text-[11px]"
          animate={{ borderColor: [`${emotion?.color || '#22d3ee'}20`, `${emotion?.color || '#22d3ee'}40`, `${emotion?.color || '#22d3ee'}20`] }}
          transition={{ duration: 2, repeat: Infinity }}
        >
          <motion.span
            className="w-2 h-2 rounded-full"
            style={{ background: emotion?.color || '#22d3ee' }}
            animate={{
              scale: [1, 1.3, 1],
              boxShadow: [
                `0 0 5px ${emotion?.color || '#22d3ee'}60`,
                `0 0 12px ${emotion?.color || '#22d3ee'}90`,
                `0 0 5px ${emotion?.color || '#22d3ee'}60`,
              ],
            }}
            transition={{ duration: 1.5, repeat: Infinity }}
          />
          <span className="text-text-muted">{emotion?.emotion || 'Calm'}</span>
        </motion.div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 min-h-0 relative z-20">
        {messages.length === 0 && (
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, ease: 'easeOut' }}
            className="flex flex-col items-center justify-center h-full text-text-muted gap-4"
          >
            <motion.div
              className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand/20 to-accent-purple/20 border border-brand/20 flex items-center justify-center"
              animate={{
                boxShadow: [
                  '0 0 20px rgba(6,182,212,0.1)',
                  '0 0 40px rgba(6,182,212,0.2)',
                  '0 0 20px rgba(6,182,212,0.1)',
                ],
              }}
              transition={{ duration: 3, repeat: Infinity }}
            >
              <Sparkles size={28} className="text-brand" />
            </motion.div>
            <div className="text-center">
              <p className="text-sm font-semibold glow-text">STONIC AI</p>
              <p className="text-xs mt-1.5 text-text-muted">Kuch bhi poocho, main yahan hoon.</p>
            </div>
          </motion.div>
        )}
        <AnimatePresence mode="popLayout">
          {messages.map((msg, i) => <MessageBubble key={i} msg={msg} index={i} />)}
        </AnimatePresence>
        <AnimatePresence>
          {isTyping && <TypingIndicator />}
        </AnimatePresence>
        <div ref={endRef} />
      </div>

      {/* Input */}
      <div className="p-3 border-t border-border shrink-0 relative z-20">
        <motion.div
          className="flex items-center gap-2 glass rounded-2xl px-3 py-2 border border-border/50"
          whileFocus={{ borderColor: 'rgba(6,182,212,0.4)' }}
          style={{ transition: 'all 0.3s' }}
        >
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
          <motion.button
            onClick={handleSend}
            disabled={!input.trim()}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className="p-1.5 rounded-lg bg-brand/20 text-brand hover:bg-brand/30 border border-brand/30 transition-all disabled:opacity-20 disabled:cursor-not-allowed"
          >
            <Send size={15} />
          </motion.button>
        </motion.div>
      </div>
    </motion.div>
  )
}
