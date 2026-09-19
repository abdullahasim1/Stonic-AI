import { useState } from 'react'
import { Mic, MicOff, Zap, Activity } from 'lucide-react'
import { useSystemStore } from '../../store/systemStore'

export default function VoiceCore() {
  const [active, setActive] = useState(false)
  const { emotion, cpu, ram } = useSystemStore()
  const emoColor = emotion?.color || '#22d3ee'

  return (
    <div className="relative flex-1 glass rounded-2xl overflow-hidden min-h-[240px] animate-fade-in">
      <div className="absolute inset-0 scanlines pointer-events-none" />

      {/* Background gradient */}
      <div
        className="absolute inset-0 transition-all duration-700"
        style={{
          background: active
            ? `radial-gradient(ellipse at center, ${emoColor}15 0%, transparent 60%)`
            : 'radial-gradient(ellipse at center, rgba(6,182,212,0.03) 0%, transparent 60%)',
        }}
      />

      {/* Content */}
      <div className="relative z-10 flex flex-col items-center justify-center h-full gap-5 p-6">
        {/* Voice Visualizer Ring */}
        <button
          onClick={() => setActive(!active)}
          className="relative w-32 h-32 rounded-full flex items-center justify-center group cursor-pointer"
        >
          {/* Outer ring — glow when active */}
          <div
            className={`absolute inset-0 rounded-full border transition-all duration-700 ${
              active ? 'scale-110' : 'border-white/10'
            }`}
            style={{
              borderColor: active ? `${emoColor}40` : undefined,
              boxShadow: active ? `0 0 30px ${emoColor}20, inset 0 0 30px ${emoColor}10` : 'none',
            }}
          />
          {/* Middle ring */}
          <div
            className="absolute inset-3 rounded-full border transition-all duration-700"
            style={{
              borderColor: active ? `${emoColor}25` : 'rgba(255,255,255,0.05)',
              animation: active ? 'ring-pulse 2s ease-in-out infinite' : 'none',
            }}
          />
          {/* Inner ring */}
          <div
            className="absolute inset-5 rounded-full border transition-all duration-500"
            style={{
              borderColor: active ? `${emoColor}20` : 'rgba(255,255,255,0.03)',
            }}
          />
          {/* Core button */}
          <div
            className={`w-20 h-20 rounded-full flex items-center justify-center transition-all duration-300 ${
              active ? 'scale-95' : 'group-hover:scale-105'
            }`}
            style={{
              background: active
                ? `linear-gradient(135deg, ${emoColor}30, ${emoColor}10)`
                : 'rgba(255,255,255,0.03)',
              boxShadow: active ? `0 0 40px ${emoColor}25` : 'none',
              border: `1px solid ${active ? `${emoColor}30` : 'rgba(255,255,255,0.06)'}`,
            }}
          >
            {active ? (
              <Mic size={28} style={{ color: emoColor }} />
            ) : (
              <MicOff size={28} className="text-text-muted" />
            )}
          </div>

          {/* Emotion badge */}
          <div
            className="absolute -bottom-1 left-1/2 -translate-x-1/2 px-2.5 py-0.5 rounded-full text-[10px] font-semibold border"
            style={{
              background: `${emoColor}10`,
              borderColor: `${emoColor}25`,
              color: emoColor,
              boxShadow: active ? `0 0 10px ${emoColor}20` : 'none',
            }}
          >
            {emotion?.emotion || 'Calm'}
          </div>
        </button>

        {/* Status */}
        <div className="text-center">
          <p className="text-sm font-semibold tracking-wide">
            {active ? (
              <span className="glow-text" style={{ color: emoColor }}>LISTENING</span>
            ) : (
              'TAP TO ACTIVATE'
            )}
          </p>
          <p className="text-[11px] text-text-muted mt-1">Voice Assistant</p>
        </div>

        {/* Quick Stats */}
        <div className="flex items-center gap-5 text-[11px] text-text-muted">
          <span className="flex items-center gap-1.5">
            <Activity size={11} className="text-accent-cyan" />
            <span className="font-mono">{cpu}%</span>
          </span>
          <span className="flex items-center gap-1.5">
            <Zap size={11} className="text-accent-purple" />
            <span className="font-mono">{ram}%</span>
          </span>
        </div>
      </div>
    </div>
  )
}
