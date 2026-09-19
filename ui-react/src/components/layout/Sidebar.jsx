import { X, Settings, Brain, Wrench, Shield, Smartphone, Camera, MessageSquare, BarChart3, FileText, Workflow, Monitor, ChevronRight, Zap } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'

const SECTIONS = [
  {
    title: 'CORE',
    items: [
      { icon: MessageSquare, label: 'Communications', desc: 'WhatsApp, SMS, Email', modal: 'comms', color: '#22d3ee' },
      { icon: Smartphone, label: 'Phone Control', desc: 'ADB Mirror & Control', modal: 'phone', color: '#34d399' },
      { icon: Camera, label: 'Camera & Vision', desc: 'Webcam & Screen AI', modal: 'camera', color: '#f472b6' },
    ]
  },
  {
    title: 'SYSTEMS',
    items: [
      { icon: Monitor, label: 'Process Manager', desc: 'System Resources', modal: 'processes', color: '#fbbf24' },
      { icon: Brain, label: 'Memory Chamber', desc: '5-Tier Cognitive Brain', modal: 'memory', color: '#a78bfa' },
      { icon: Wrench, label: 'Skills Circuit', desc: 'Tool Matrix', modal: 'skills', color: '#f87171' },
    ]
  },
  {
    title: 'INTEL',
    items: [
      { icon: Shield, label: 'Soul Circuit', desc: 'Personality & Mood', modal: 'soul', color: '#22d3ee' },
      { icon: BarChart3, label: 'Analytics', desc: 'Performance Reports', modal: 'analytics', color: '#34d399' },
      { icon: FileText, label: 'Reports', desc: 'Executive Briefings', modal: 'reports', color: '#fbbf24' },
    ]
  },
  {
    title: 'TOOLS',
    items: [
      { icon: Workflow, label: 'Whiteboard', desc: 'Collaborative Drawing', modal: 'whiteboard', color: '#a78bfa' },
      { icon: Settings, label: 'Settings', desc: 'Preferences & Config', modal: 'settings', color: '#64748b' },
    ]
  },
]

let _idx = 0

function NavItem({ icon: Icon, label, desc, color, onClick }) {
  const i = _idx++
  return (
    <motion.button
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.1 + i * 0.03, duration: 0.3 }}
      onClick={onClick}
      className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-left group relative overflow-hidden"
      whileHover={{ x: 4 }}
      whileTap={{ scale: 0.98 }}
    >
      <div
        className="absolute inset-0 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"
        style={{ background: `linear-gradient(90deg, ${color}08, transparent)` }}
      />
      <div
        className="relative w-9 h-9 rounded-xl flex items-center justify-center shrink-0 transition-all duration-300 group-hover:scale-110"
        style={{ background: `${color}10`, boxShadow: `0 0 0 1px ${color}20, inset 0 0 0 1px ${color}10` }}
      >
        <Icon size={16} style={{ color }} />
        <div
          className="absolute inset-0 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"
          style={{ boxShadow: `0 0 15px ${color}30` }}
        />
      </div>
      <div className="flex-1 min-w-0 relative z-10">
        <div className="text-[13px] font-medium truncate group-hover:text-white transition-colors duration-200">{label}</div>
        <div className="text-[10px] text-text-muted truncate group-hover:text-text-secondary transition-colors duration-200">{desc}</div>
      </div>
      <ChevronRight size={14} className="text-text-muted/30 group-hover:text-brand group-hover:translate-x-0.5 transition-all duration-200 shrink-0" />
    </motion.button>
  )
}

export default function Sidebar({ open, onClose, onOpenModal }) {
  const handleClick = (modal) => {
    onOpenModal?.(modal)
    onClose()
  }
  _idx = 0

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 bg-black/60 z-40 backdrop-blur-md"
            onClick={onClose}
          />
          <motion.aside
            initial={{ x: -300, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: -300, opacity: 0 }}
            transition={{ type: 'spring', damping: 30, stiffness: 300 }}
            className="fixed top-0 left-0 h-full w-72 glass-strong z-50 flex flex-col"
          >
            <div className="absolute inset-0 scanlines pointer-events-none" />

            {/* Header */}
            <div className="relative z-10 flex items-center justify-between px-4 py-4 border-b border-border">
              <div className="flex items-center gap-3">
                <div className="relative">
                  <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-brand to-accent-purple flex items-center justify-center">
                    <Zap size={14} className="text-white" />
                  </div>
                  <motion.div
                    className="absolute inset-0 rounded-lg"
                    animate={{ boxShadow: ['0 0 10px rgba(6,182,212,0.2)', '0 0 20px rgba(6,182,212,0.4)', '0 0 10px rgba(6,182,212,0.2)'] }}
                    transition={{ duration: 2, repeat: Infinity }}
                  />
                </div>
                <div>
                  <h2 className="text-sm font-bold tracking-wider glow-text">STONIC</h2>
                  <p className="text-[10px] text-text-muted">System Navigation</p>
                </div>
              </div>
              <motion.button
                onClick={onClose}
                whileHover={{ scale: 1.1, rotate: 90 }}
                whileTap={{ scale: 0.9 }}
                className="p-1.5 rounded-lg hover:bg-accent-red/10 text-text-muted hover:text-accent-red transition-colors"
              >
                <X size={16} />
              </motion.button>
            </div>

            {/* Nav Sections */}
            <nav className="flex-1 overflow-y-auto relative z-10 py-2">
              {SECTIONS.map((section) => (
                <div key={section.title} className="mb-1">
                  <div className="px-4 py-2 flex items-center gap-2">
                    <div className="h-px flex-1 bg-border/50" />
                    <span className="text-[9px] font-bold tracking-[0.2em] text-text-muted/60">{section.title}</span>
                    <div className="h-px flex-1 bg-border/50" />
                  </div>
                  <div className="px-1.5 space-y-0.5">
                    {section.items.map((item) => (
                      <NavItem key={item.label} {...item} onClick={() => handleClick(item.modal)} />
                    ))}
                  </div>
                </div>
              ))}
            </nav>

            {/* Footer */}
            <div className="relative z-10 px-4 py-3 border-t border-border">
              <div className="flex items-center gap-2 text-[10px] text-text-muted/50">
                <div className="w-1.5 h-1.5 rounded-full bg-accent-green animate-pulse" />
                <span>System Online</span>
                <span className="ml-auto font-mono">v2.0</span>
              </div>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  )
}
