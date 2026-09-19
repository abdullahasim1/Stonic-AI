import { Cpu, MemoryStick, Wifi, Clock, Activity } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'

function MetricBar({ value, color }) {
  return (
    <div className="w-12 h-1 rounded-full bg-white/5 overflow-hidden">
      <div
        className="h-full rounded-full transition-all duration-700"
        style={{ width: `${Math.min(value, 100)}%`, background: color }}
      />
    </div>
  )
}

export default function StatusBar() {
  const { cpu, ram, phoneConnected, uptime } = useSystemStore()

  return (
    <div className="h-7 flex items-center justify-between px-3 sm:px-4 border-b border-border/50 glass shrink-0 relative z-10">
      <div className="flex items-center gap-3 sm:gap-5">
        <span className="flex items-center gap-1.5 text-[11px]">
          <Activity size={10} className="text-accent-cyan animate-pulse" />
          <span className="text-text-muted">CPU</span>
          <span className="font-mono text-accent-cyan">{cpu}%</span>
          <MetricBar value={cpu} color="#22d3ee" />
        </span>
        <span className="flex items-center gap-1.5 text-[11px]">
          <MemoryStick size={10} className="text-accent-purple" />
          <span className="text-text-muted">RAM</span>
          <span className="font-mono text-accent-purple">{ram}%</span>
          <MetricBar value={ram} color="#a78bfa" />
        </span>
        <span className="flex items-center gap-1.5 text-[11px]">
          <Wifi size={10} className={phoneConnected ? 'text-accent-green' : 'text-accent-red'} />
          <span className={phoneConnected ? 'text-accent-green' : 'text-accent-red'}>
            {phoneConnected ? 'ONLINE' : 'OFFLINE'}
          </span>
        </span>
      </div>
      <div className="flex items-center gap-1.5 text-[11px] text-text-muted">
        <Clock size={10} />
        <span className="font-mono">{uptime}</span>
      </div>
    </div>
  )
}
