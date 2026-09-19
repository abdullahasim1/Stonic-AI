import { Bot, Code, Shield, Smartphone, Crown } from 'lucide-react'
import { motion } from 'framer-motion'
import { useSystemStore } from '../../store/systemStore'

const AGENTS = [
  { id: 'ALICE', name: 'Alice', role: 'Strategy Lead', icon: Crown, color: '#22d3ee', status: 'idle' },
  { id: 'BOB', name: 'Bob', role: 'Linux Engineer', icon: Code, color: '#fbbf24', status: 'idle' },
  { id: 'CAROL', name: 'Carol', role: 'Mobile Specialist', icon: Smartphone, color: '#f472b6', status: 'idle' },
  { id: 'DAVE', name: 'Dave', role: 'Threat Analyst', icon: Shield, color: '#a78bfa', status: 'idle' },
]

function AgentCard({ agent, isActive, index }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08, duration: 0.4, ease: 'easeOut' }}
      whileHover={{
        scale: 1.03,
        rotateX: -2,
        rotateY: 3,
        z: 20,
      }}
      whileTap={{ scale: 0.97 }}
      style={{ perspective: 800, transformStyle: 'preserve-3d' }}
      className={`relative flex items-center gap-3 p-3 rounded-xl border transition-all duration-300 cursor-pointer ${
        isActive
          ? 'glass glow-cyan'
          : 'glass hover:bg-white/5 hover:border-white/10'
      }`}
    >
      {/* Glow backdrop */}
      {isActive && (
        <motion.div
          className="absolute inset-0 rounded-xl opacity-20"
          style={{ background: `radial-gradient(ellipse at center, ${agent.color}30, transparent 70%)` }}
          animate={{ opacity: [0.15, 0.25, 0.15] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      )}

      {/* Status ring */}
      <div className="relative">
        <motion.div
          className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-300 ${
            isActive ? 'scale-110' : ''
          }`}
          style={{
            background: `${agent.color}15`,
            boxShadow: isActive ? `0 0 20px ${agent.color}30` : 'none',
          }}
          animate={isActive ? {
            boxShadow: [
              `0 0 15px ${agent.color}20`,
              `0 0 25px ${agent.color}40`,
              `0 0 15px ${agent.color}20`,
            ]
          } : {}}
          transition={{ duration: 2, repeat: Infinity }}
        >
          <agent.icon size={17} style={{ color: agent.color }} />
        </motion.div>
        {isActive && (
          <motion.div
            className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full border-2 border-bg"
            style={{ background: agent.color }}
            animate={{
              scale: [1, 1.3, 1],
              boxShadow: [
                `0 0 5px ${agent.color}60`,
                `0 0 12px ${agent.color}90`,
                `0 0 5px ${agent.color}60`,
              ],
            }}
            transition={{ duration: 1.5, repeat: Infinity }}
          />
        )}
      </div>
      <div className="flex-1 min-w-0 relative z-10">
        <div className="flex items-center gap-1.5">
          <span className="text-[13px] font-semibold truncate">{agent.name}</span>
        </div>
        <p className="text-[11px] text-text-muted truncate">{agent.role}</p>
      </div>
    </motion.div>
  )
}

export default function AgentTown() {
  const { activeAgent } = useSystemStore()

  return (
    <div className="glass rounded-2xl overflow-hidden animate-fade-in relative">
      <div className="absolute inset-0 scanlines pointer-events-none" />
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-border relative z-10">
        <div className="flex items-center gap-2">
          <div className="w-6 h-6 rounded-lg bg-brand/20 flex items-center justify-center">
            <Bot size={12} className="text-brand" />
          </div>
          <span className="text-sm font-semibold tracking-wide">AGENTS</span>
        </div>
        <span className="text-[11px] font-mono text-text-muted">{AGENTS.length} active</span>
      </div>

      {/* Agent Grid */}
      <div className="p-3 grid grid-cols-2 gap-2 relative z-10" style={{ perspective: 1000 }}>
        {AGENTS.map((agent, i) => (
          <AgentCard key={agent.id} agent={agent} isActive={activeAgent === agent.id} index={i} />
        ))}
      </div>
    </div>
  )
}
