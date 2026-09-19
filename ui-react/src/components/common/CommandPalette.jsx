import { useState, useEffect, useRef } from 'react'
import { Search, Terminal, Info, Folder, Play, Smartphone, MessageCircle, Camera, Monitor, Globe, Database, Brain, Wifi, Settings, Zap } from 'lucide-react'

const commands = [
  { id: 'open_app', label: 'Open App', icon: Play, shortcut: '⌘O' },
  { id: 'system_info', label: 'System Info', icon: Info, shortcut: '⌘I' },
  { id: 'list_files', label: 'List Files', icon: Folder, shortcut: '⌘F' },
  { id: 'run_shell', label: 'Run Shell', icon: Terminal, shortcut: '⌘>' },
  { id: 'check_phone', label: 'Check Phone', icon: Smartphone, shortcut: '⌘P' },
  { id: 'send_whatsapp', label: 'Send WhatsApp', icon: MessageCircle, shortcut: '⌘W' },
  { id: 'screen_capture', label: 'Screen Capture', icon: Camera, shortcut: '⌘C' },
  { id: 'media_control', label: 'Media Control', icon: Monitor, shortcut: '⌘M' },
  { id: 'web_search', label: 'Web Search', icon: Globe, shortcut: '⌘S' },
  { id: 'store_fact', label: 'Store Fact', icon: Database, shortcut: '⌘D' },
  { id: 'recall_fact', label: 'Recall Fact', icon: Brain, shortcut: '⌘R' },
  { id: 'check_connection', label: 'Check Connection', icon: Wifi, shortcut: '⌘N' },
  { id: 'settings', label: 'Settings', icon: Settings, shortcut: '⌘,' },
]

export default function CommandPalette({ open, onClose }) {
  const [query, setQuery] = useState('')
  const [selectedIndex, setSelectedIndex] = useState(0)
  const inputRef = useRef(null)

  const filtered = commands.filter(c => c.label.toLowerCase().includes(query.toLowerCase()))

  useEffect(() => {
    if (open) {
      setQuery('')
      setSelectedIndex(0)
      setTimeout(() => inputRef.current?.focus(), 50)
    }
  }, [open])

  useEffect(() => { setSelectedIndex(0) }, [query])

  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelectedIndex(i => Math.min(i + 1, filtered.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelectedIndex(i => Math.max(i - 1, 0))
    } else if (e.key === 'Enter' && filtered[selectedIndex]) {
      window._ws?.send(JSON.stringify({ type: 'command', action: filtered[selectedIndex].id }))
      onClose()
    }
  }

  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh] animate-fade-in">
      <div className="absolute inset-0 bg-black/70 backdrop-blur-md" onClick={onClose} />
      <div className="relative w-full max-w-lg mx-4 glass-strong rounded-2xl shadow-2xl shadow-brand/5 overflow-hidden border border-border animate-slide-up">
        {/* Scan line */}
        <div className="absolute inset-0 scanlines pointer-events-none" />

        {/* Search Bar */}
        <div className="flex items-center gap-3 px-4 py-3 border-b border-border relative z-10">
          <Zap size={16} className="text-brand" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type a command..."
            className="flex-1 bg-transparent text-text placeholder-text-muted outline-none text-sm"
          />
          <kbd className="text-[10px] font-mono text-text-muted glass px-1.5 py-0.5 rounded-md">ESC</kbd>
        </div>

        {/* Commands */}
        <div className="max-h-80 overflow-y-auto py-1.5 relative z-10">
          {filtered.map((cmd, i) => (
            <button
              key={cmd.id}
              className={`w-full flex items-center gap-3 px-4 py-2.5 text-sm transition-all duration-200 ${
                i === selectedIndex
                  ? 'bg-brand/10 text-brand border-l-2 border-brand'
                  : 'text-text hover:bg-white/5 border-l-2 border-transparent'
              }`}
              onClick={() => {
                window._ws?.send(JSON.stringify({ type: 'command', action: cmd.id }))
                onClose()
              }}
              onMouseEnter={() => setSelectedIndex(i)}
            >
              <cmd.icon size={15} className={i === selectedIndex ? 'text-brand' : 'text-text-muted'} />
              <span className="flex-1 text-left">{cmd.label}</span>
              <kbd className="text-[10px] font-mono text-text-muted glass px-1.5 py-0.5 rounded-md">{cmd.shortcut}</kbd>
            </button>
          ))}
          {filtered.length === 0 && (
            <p className="text-center text-text-muted text-sm py-8">No commands found</p>
          )}
        </div>
      </div>
    </div>
  )
}
