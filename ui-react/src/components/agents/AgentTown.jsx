import { Bot, Code, Shield, Smartphone, Crown } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'

const AGENTS = [
  { id: 'ALICE', name: 'Alice', role: 'Strategy Lead', icon: Crown, color: '#22d3ee', status: 'idle' },
  { id: 'BOB', name: 'Bob', role: 'Linux Engineer', icon: Code, color: '#fbbf24', status: 'idle' },
  { id: 'CAROL', name: 'Carol', role: 'Mobile Specialist', icon: Smartphone, color: '#f472b6', status: 'idle' },
  { id: 'DAVE', name: 'Dave', role: 'Threat Analyst', icon: Shield, color: '#a78bfa', status: 'idle' },
]

function AgentCard({ agent, isActive, index }) {
  return (
    <div
      className={`relative flex items-center gap-3 p-3 rounded-xl border transition-all duration-300 cursor-pointer animate-fade-in ${
        isActive
          ? 'glass glow-cyan'
          : 'glass hover:bg-white/5 hover:border-white/10'
      }`}
      style={{
        animationDelay: `${index * 60}ms`,
        borderColor: isActive ? `${agent.color}30` : undefined,
      }}
    >
      {/* Status ring */}
      <div className="relative">
        <div
          className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-300 ${
            isActive ? 'scale-110' : ''
          }`}
          style={{
            background: `${agent.color}15`,
            boxShadow: isActive ? `0 0 15px ${agent.color}30` : 'none',
          }}
        >
          <agent.icon size={17} style={{ color: agent.color }} />
        </div>
        {isActive && (
          <div
            className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full border-2 border-bg animate-pulse"
            style={{ background: agent.color, boxShadow: `0 0 8px ${agent.color}80` }}
          />
        )}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-1.5">
          <span className="text-[13px] font-semibold truncate">{agent.name}</span>
        </div>
        <p className="text-[11px] text-text-muted truncate">{agent.role}</p>
      </div>
    </div>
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
      <div className="p-3 grid grid-cols-2 gap-2 relative z-10">
        {AGENTS.map((agent, i) => (
          <AgentCard key={agent.id} agent={agent} isActive={activeAgent === agent.id} index={i} />
        ))}
      </div>
    </div>
  )
}
