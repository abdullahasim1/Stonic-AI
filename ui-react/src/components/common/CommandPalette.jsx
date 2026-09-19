import { useState, useEffect, useRef } from 'react'
import { Search, Terminal, Info, Folder, Play, Smartphone, MessageCircle, Camera, Monitor, Globe, Database, Brain, Wifi, Settings } from 'lucide-react'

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
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh]">
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <div className="relative w-full max-w-lg mx-4 bg-bg-card border border-border rounded-2xl shadow-2xl overflow-hidden">
        <div className="flex items-center gap-3 px-4 py-3 border-b border-border">
          <Search size={18} className="text-text-muted" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type a command..."
            className="flex-1 bg-transparent text-text placeholder-text-muted outline-none text-sm"
          />
          <kbd className="text-xs text-text-muted bg-bg-elevated px-1.5 py-0.5 rounded">ESC</kbd>
        </div>
        <div className="max-h-80 overflow-y-auto py-2">
          {filtered.map((cmd, i) => (
            <button
              key={cmd.id}
              className={`w-full flex items-center gap-3 px-4 py-2.5 text-sm transition-colors ${
                i === selectedIndex ? 'bg-brand/20 text-brand' : 'text-text hover:bg-bg-elevated'
              }`}
              onClick={() => {
                window._ws?.send(JSON.stringify({ type: 'command', action: cmd.id }))
                onClose()
              }}
              onMouseEnter={() => setSelectedIndex(i)}
            >
              <cmd.icon size={16} />
              <span className="flex-1 text-left">{cmd.label}</span>
              <kbd className="text-xs text-text-muted bg-bg-elevated px-1.5 py-0.5 rounded">{cmd.shortcut}</kbd>
            </button>
          ))}
          {filtered.length === 0 && (
            <p className="text-center text-text-muted text-sm py-6">No commands found</p>
          )}
        </div>
      </div>
    </div>
  )
}
