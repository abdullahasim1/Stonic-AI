import { X, Settings, Brain, Wrench, Shield, Smartphone, Camera, MessageSquare, BarChart3, FileText, Workflow, Monitor } from 'lucide-react'

const NAV_ITEMS = [
  { icon: MessageSquare, label: 'Communications', desc: 'WhatsApp, SMS, Email', modal: 'comms' },
  { icon: Smartphone, label: 'Phone Control', desc: 'ADB Mirror & Control', modal: 'phone' },
  { icon: Camera, label: 'Camera & Vision', desc: 'Webcam & Screen AI', modal: 'camera' },
  { icon: Monitor, label: 'Process Manager', desc: 'System Resources', modal: 'processes' },
  { icon: Brain, label: 'Memory Chamber', desc: '5-Tier Cognitive Brain', modal: 'memory' },
  { icon: Wrench, label: 'Skills Circuit', desc: 'Tool Matrix', modal: 'skills' },
  { icon: Shield, label: 'Soul Circuit', desc: 'Personality & Mood', modal: 'soul' },
  { icon: BarChart3, label: 'Analytics', desc: 'Performance Reports', modal: 'analytics' },
  { icon: FileText, label: 'Reports', desc: 'Executive Briefings', modal: 'reports' },
  { icon: Workflow, label: 'Whiteboard', desc: 'Collaborative Drawing', modal: 'whiteboard' },
  { icon: Settings, label: 'Settings', desc: 'Preferences & Config', modal: 'settings' },
]

export default function Sidebar({ open, onClose, onOpenModal }) {
  const handleClick = (modal) => {
    onOpenModal?.(modal)
    onClose()
  }

  return (
    <>
      {open && <div className="fixed inset-0 bg-black/40 z-40 backdrop-blur-sm" onClick={onClose} />}
      <aside className={`fixed top-0 left-0 h-full w-72 bg-bg-card border-r border-border z-50 transform transition-transform duration-200 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex items-center justify-between p-4 border-b border-border">
          <h2 className="text-sm font-semibold">Navigation</h2>
          <button onClick={onClose} className="p-1 rounded-md hover:bg-bg-elevated text-text-muted">
            <X size={18} />
          </button>
        </div>
        <nav className="p-2 space-y-0.5 overflow-y-auto h-[calc(100%-57px)]">
          {NAV_ITEMS.map(({ icon: Icon, label, desc, modal }) => (
            <button
              key={label}
              onClick={() => handleClick(modal)}
              className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-bg-elevated transition-colors text-left group"
            >
              <div className="w-8 h-8 rounded-lg bg-bg-elevated flex items-center justify-center shrink-0 group-hover:bg-brand/10 group-hover:text-brand transition-colors">
                <Icon size={16} />
              </div>
              <div className="min-w-0">
                <div className="text-sm font-medium truncate">{label}</div>
                <div className="text-xs text-text-muted truncate">{desc}</div>
              </div>
            </button>
          ))}
        </nav>
      </aside>
    </>
  )
}
