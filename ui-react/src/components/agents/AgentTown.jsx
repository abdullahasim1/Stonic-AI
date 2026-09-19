import { Bot, Code, Shield, Smartphone, Crown } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'

const AGENTS = [
  { id: 'ALICE', name: 'Alice', role: 'Strategy Lead', icon: Crown, color: '#6366f1', status: 'idle' },
  { id: 'BOB', name: 'Bob', role: 'Linux Engineer', icon: Code, color: '#f59e0b', status: 'idle' },
  { id: 'CAROL', name: 'Carol', role: 'Mobile Specialist', icon: Smartphone, color: '#ef4444', status: 'idle' },
  { id: 'DAVE', name: 'Dave', role: 'Threat Analyst', icon: Shield, color: '#a855f7', status: 'idle' },
]

function AgentCard({ agent, isActive }) {
  return (
    <div className={`flex items-center gap-3 p-3 rounded-xl border transition-all cursor-pointer ${
      isActive
        ? 'bg-bg-elevated border-border'
        : 'bg-bg-card/50 border-transparent hover:bg-bg-elevated/50 hover:border-border/50'
    }`}>
      <div className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
        style={{ background: `${agent.color}15` }}>
        <agent.icon size={18} style={{ color: agent.color }} />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium">{agent.name}</span>
          <span className="w-1.5 h-1.5 rounded-full bg-accent-green" />
        </div>
        <p className="text-xs text-text-muted truncate">{agent.role}</p>
      </div>
    </div>
  )
}

export default function AgentTown() {
  const { activeAgent } = useSystemStore()

  return (
    <div className="bg-bg-card rounded-xl border border-border overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-border">
        <div className="flex items-center gap-2">
          <Bot size={16} className="text-brand" />
          <span className="text-sm font-medium">Agent Town</span>
        </div>
        <span className="text-xs text-text-muted">{AGENTS.length} agents</span>
      </div>

      {/* Agent Grid */}
      <div className="p-3 grid grid-cols-2 gap-2">
        {AGENTS.map((agent) => (
          <AgentCard key={agent.id} agent={agent} isActive={activeAgent === agent.id} />
        ))}
      </div>
    </div>
  )
}
