import { Cpu, MemoryStick, Wifi, Clock } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'

export default function StatusBar() {
  const { cpu, ram, phoneConnected, uptime } = useSystemStore()

  return (
    <div className="h-8 flex items-center justify-between px-4 border-b border-border/50 bg-bg-card/30 text-xs text-text-muted shrink-0">
      <div className="flex items-center gap-4">
        <span className="flex items-center gap-1.5">
          <Cpu size={12} className="text-accent-cyan" />
          CPU {cpu}%
        </span>
        <span className="flex items-center gap-1.5">
          <MemoryStick size={12} className="text-brand" />
          RAM {ram}%
        </span>
        <span className="flex items-center gap-1.5">
          <Wifi size={12} className={phoneConnected ? 'text-accent-green' : 'text-text-muted'} />
          Phone {phoneConnected ? 'Connected' : 'Offline'}
        </span>
      </div>
      <div className="flex items-center gap-1.5">
        <Clock size={12} />
        {uptime}
      </div>
    </div>
  )
}
