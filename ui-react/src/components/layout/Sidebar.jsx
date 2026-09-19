import { X, Settings, Brain, Wrench, Shield, Smartphone, Camera, MessageSquare, BarChart3, FileText, Workflow, Monitor } from 'lucide-react'

const NAV_ITEMS = [
  { icon: MessageSquare, label: 'Communications', desc: 'WhatsApp, SMS, Email', modal: 'comms', color: '#22d3ee' },
  { icon: Smartphone, label: 'Phone Control', desc: 'ADB Mirror & Control', modal: 'phone', color: '#34d399' },
  { icon: Camera, label: 'Camera & Vision', desc: 'Webcam & Screen AI', modal: 'camera', color: '#f472b6' },
  { icon: Monitor, label: 'Process Manager', desc: 'System Resources', modal: 'processes', color: '#fbbf24' },
  { icon: Brain, label: 'Memory Chamber', desc: '5-Tier Cognitive Brain', modal: 'memory', color: '#a78bfa' },
  { icon: Wrench, label: 'Skills Circuit', desc: 'Tool Matrix', modal: 'skills', color: '#f87171' },
  { icon: Shield, label: 'Soul Circuit', desc: 'Personality & Mood', modal: 'soul', color: '#22d3ee' },
  { icon: BarChart3, label: 'Analytics', desc: 'Performance Reports', modal: 'analytics', color: '#34d399' },
  { icon: FileText, label: 'Reports', desc: 'Executive Briefings', modal: 'reports', color: '#fbbf24' },
  { icon: Workflow, label: 'Whiteboard', desc: 'Collaborative Drawing', modal: 'whiteboard', color: '#a78bfa' },
  { icon: Settings, label: 'Settings', desc: 'Preferences & Config', modal: 'settings', color: '#64748b' },
]

export default function Sidebar({ open, onClose, onOpenModal }) {
  const handleClick = (modal) => {
    onOpenModal?.(modal)
    onClose()
  }

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 bg-black/60 z-40 backdrop-blur-sm transition-opacity"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed top-0 left-0 h-full w-72 glass-strong z-50 transform transition-all duration-300 ease-out ${
          open ? 'translate-x-0 shadow-2xl shadow-brand/5' : '-translate-x-full'
        }`}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-border">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-accent-cyan animate-pulse" />
            <h2 className="text-sm font-semibold tracking-wide">SYSTEMS</h2>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-accent-red/10 text-text-muted hover:text-accent-red transition-all"
          >
            <X size={16} />
          </button>
        </div>

        {/* Nav Items */}
        <nav className="p-2 space-y-0.5 overflow-y-auto h-[calc(100%-57px)]">
          {NAV_ITEMS.map(({ icon: Icon, label, desc, modal, color }, idx) => (
            <button
              key={label}
              onClick={() => handleClick(modal)}
              className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 text-left group animate-fade-in hover:bg-white/5"
              style={{ animationDelay: `${idx * 30}ms` }}
            >
              <div
                className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0 transition-all duration-300 group-hover:scale-110"
                style={{
                  background: `${color}10`,
                  boxShadow: `0 0 0 1px ${color}20`,
                }}
              >
                <Icon size={16} style={{ color }} />
              </div>
              <div className="min-w-0">
                <div className="text-sm font-medium truncate group-hover:text-white transition-colors">{label}</div>
                <div className="text-[11px] text-text-muted truncate">{desc}</div>
              </div>
            </button>
          ))}
        </nav>
      </aside>
    </>
  )
}
