import { useState } from 'react'
import { Mic, MicOff, Zap, Activity } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'

export default function VoiceCore() {
  const [active, setActive] = useState(false)
  const { emotion, cpu, ram } = useSystemStore()

  return (
    <div className="relative flex-1 bg-bg-card rounded-xl border border-border overflow-hidden min-h-[240px]">
      {/* Background gradient */}
      <div className="absolute inset-0 opacity-30" style={{
        background: `radial-gradient(ellipse at center, ${emotion?.color || '#6366f1'}20 0%, transparent 70%)`
      }} />

      {/* Content */}
      <div className="relative z-10 flex flex-col items-center justify-center h-full gap-4 p-6">
        {/* Voice Visualizer Ring */}
        <button
          onClick={() => setActive(!active)}
          className="relative w-28 h-28 rounded-full flex items-center justify-center group cursor-pointer"
        >
          {/* Outer ring */}
          <div className={`absolute inset-0 rounded-full border-2 transition-all duration-500 ${
            active ? 'border-brand scale-110 animate-pulse' : 'border-border'
          }`} />
          {/* Middle ring */}
          <div className={`absolute inset-2 rounded-full border transition-all duration-500 ${
            active ? 'border-brand-light scale-105' : 'border-border/50'
          }`} />
          {/* Inner circle */}
          <div className={`w-20 h-20 rounded-full flex items-center justify-center transition-all duration-300 ${
            active
              ? 'bg-brand shadow-lg shadow-brand/30'
              : 'bg-bg-elevated group-hover:bg-bg-card'
          }`}>
            {active ? <Mic size={28} className="text-white" /> : <MicOff size={28} className="text-text-muted" />}
          </div>
          {/* Emotion indicator */}
          <div className="absolute -bottom-1 left-1/2 -translate-x-1/2 px-2 py-0.5 rounded-full text-[10px] font-medium border"
            style={{
              background: `${emotion?.color || '#6366f1'}15`,
              borderColor: `${emotion?.color || '#6366f1'}30`,
              color: emotion?.color || '#6366f1'
            }}>
            {emotion?.emotion || 'Calm'}
          </div>
        </button>

        {/* Status */}
        <div className="text-center">
          <p className="text-sm font-medium">{active ? 'Listening...' : 'Tap to Start'}</p>
          <p className="text-xs text-text-muted mt-1">Voice Assistant</p>
        </div>

        {/* Quick Stats */}
        <div className="flex items-center gap-4 text-xs text-text-muted">
          <span className="flex items-center gap-1">
            <Activity size={12} className="text-accent-cyan" />
            CPU {cpu}%
          </span>
          <span className="flex items-center gap-1">
            <Zap size={12} className="text-accent-amber" />
            RAM {ram}%
          </span>
        </div>
      </div>
    </div>
  )
}
