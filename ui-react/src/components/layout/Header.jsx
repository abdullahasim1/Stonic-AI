import { LayoutGrid, Heart, Users, Globe, Terminal, Brain, Pen, Moon, PanelLeft } from 'lucide-react'

const MODES = [
  { id: 'panorama', label: 'Panorama', icon: LayoutGrid },
  { id: 'companion', label: 'Companion', icon: Heart },
  { id: 'agents', label: 'Agents', icon: Users },
  { id: 'tactical', label: 'Tactical', icon: Globe },
]

export default function Header({ layout, onLayoutChange, onToggleSidebar }) {
  return (
    <header className="h-12 flex items-center justify-between px-4 border-b border-border bg-bg-card/50 backdrop-blur-sm shrink-0">
      {/* Left: Brand */}
      <div className="flex items-center gap-3">
        <button onClick={onToggleSidebar} className="p-1.5 rounded-md hover:bg-bg-elevated transition-colors text-text-muted">
          <PanelLeft size={18} />
        </button>
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-brand flex items-center justify-center">
            <span className="text-white font-bold text-xs">S</span>
          </div>
          <span className="font-semibold text-sm tracking-wide hidden sm:block">STONIC AI</span>
        </div>
      </div>

      {/* Center: Layout Switcher */}
      <div className="flex items-center gap-1 bg-bg-elevated/50 rounded-lg p-1">
        {MODES.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onLayoutChange(id)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
              layout === id
                ? 'bg-brand text-white shadow-sm'
                : 'text-text-muted hover:text-text hover:bg-bg-card'
            }`}
          >
            <Icon size={14} />
            <span className="hidden md:inline">{label}</span>
          </button>
        ))}
      </div>

      {/* Right: Quick Actions */}
      <div className="flex items-center gap-1">
        {[Terminal, Brain, Pen, Moon].map((Icon, i) => (
          <button key={i} className="p-1.5 rounded-md hover:bg-bg-elevated transition-colors text-text-muted">
            <Icon size={16} />
          </button>
        ))}
      </div>
    </header>
  )
}
