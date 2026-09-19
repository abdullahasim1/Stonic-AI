import { LayoutGrid, Heart, Users, Globe, Terminal, Brain, Pen, PanelLeft, Zap } from 'lucide-react'

const MODES = [
  { id: 'panorama', label: 'Panorama', icon: LayoutGrid },
  { id: 'companion', label: 'Companion', icon: Heart },
  { id: 'agents', label: 'Agents', icon: Users },
  { id: 'tactical', label: 'Tactical', icon: Globe },
]

export default function Header({ layout, onLayoutChange, onToggleSidebar }) {
  return (
    <header className="h-12 flex items-center justify-between px-3 sm:px-4 border-b border-border glass-strong shrink-0 relative z-10">
      {/* Left: Brand */}
      <div className="flex items-center gap-2 sm:gap-3">
        <button
          onClick={onToggleSidebar}
          className="p-1.5 rounded-lg hover:bg-brand/10 transition-all text-text-muted hover:text-brand"
        >
          <PanelLeft size={18} />
        </button>
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-brand to-accent-purple flex items-center justify-center animate-pulse-glow">
            <Zap size={14} className="text-white" />
          </div>
          <span className="font-bold text-sm tracking-widest glow-text hidden sm:block">STONIC</span>
        </div>
      </div>

      {/* Center: Layout Switcher */}
      <div className="flex items-center gap-0.5 glass rounded-xl p-1">
        {MODES.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onLayoutChange(id)}
            className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all duration-300 ${
              layout === id
                ? 'bg-brand/20 text-brand-light border border-brand/30 glow-cyan-sm'
                : 'text-text-muted hover:text-text hover:bg-white/5'
            }`}
          >
            <Icon size={13} />
            <span className="hidden md:inline">{label}</span>
          </button>
        ))}
      </div>

      {/* Right: Quick Actions */}
      <div className="flex items-center gap-0.5">
        {[Terminal, Brain, Pen].map((Icon, i) => (
          <button
            key={i}
            className="p-1.5 rounded-lg hover:bg-brand/10 transition-all text-text-muted hover:text-brand hover:glow-cyan-sm"
          >
            <Icon size={15} />
          </button>
        ))}
      </div>
    </header>
  )
}
