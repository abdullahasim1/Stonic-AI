import { Globe as GlobeIcon, Satellite, Shield, Newspaper, RefreshCw } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useSystemStore } from '../../store/systemStore'

const TABS = [
  { id: 'globe', label: 'Globe', icon: GlobeIcon },
  { id: 'news', label: 'News', icon: Newspaper },
  { id: 'threats', label: 'Threats', icon: Shield },
]

export default function GlobeMonitor() {
  const [activeTab, setActiveTab] = useState('globe')
  const [headlines, setHeadlines] = useState([])

  useEffect(() => {
    fetch('/api/headlines')
      .then(r => r.json())
      .then(d => setHeadlines(d.headlines || []))
      .catch(() => {})
  }, [])

  return (
    <div className="flex-1 flex flex-col glass rounded-2xl overflow-hidden min-h-0 animate-fade-in relative">
      <div className="absolute inset-0 scanlines pointer-events-none" />

      {/* Tabs */}
      <div className="flex items-center border-b border-border shrink-0 relative z-10">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id)}
            className={`flex-1 flex items-center justify-center gap-1.5 py-2.5 text-[11px] font-semibold tracking-wide transition-all duration-300 border-b-2 ${
              activeTab === id
                ? 'text-brand border-brand'
                : 'text-text-muted border-transparent hover:text-text'
            }`}
          >
            <Icon size={12} />
            {label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto min-h-0 relative z-10">
        {activeTab === 'globe' && (
          <div className="h-full flex items-center justify-center text-text-muted">
            <div className="text-center animate-fade-in">
              <div className="w-14 h-14 rounded-2xl glass mx-auto mb-3 flex items-center justify-center animate-pulse-glow">
                <GlobeIcon size={24} className="text-brand" />
              </div>
              <p className="text-xs font-medium">3D Globe</p>
            </div>
          </div>
        )}

        {activeTab === 'news' && (
          <div className="p-3 space-y-2">
            {headlines.length === 0 && (
              <p className="text-xs text-text-muted text-center py-8 animate-pulse">Loading headlines...</p>
            )}
            {headlines.map((h, i) => (
              <div
                key={i}
                className="p-3 glass rounded-xl hover:border-brand/20 transition-all cursor-pointer animate-fade-in group"
                style={{ animationDelay: `${i * 40}ms` }}
              >
                <div className="flex items-start gap-2">
                  {h.hot && (
                    <span className="w-1.5 h-1.5 rounded-full bg-accent-red mt-1.5 shrink-0 animate-pulse" style={{ boxShadow: '0 0 8px #f8717180' }} />
                  )}
                  <p className="text-xs leading-relaxed group-hover:text-brand-light transition-colors">{h.title}</p>
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <span className="text-[10px] px-1.5 py-0.5 rounded-md glass text-text-muted">{h.category}</span>
                  <span className="text-[10px] text-text-muted">{h.region}</span>
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === 'threats' && (
          <div className="h-full flex items-center justify-center text-text-muted">
            <div className="text-center animate-fade-in">
              <div className="w-14 h-14 rounded-2xl glass mx-auto mb-3 flex items-center justify-center">
                <Shield size={24} className="text-accent-purple" />
              </div>
              <p className="text-xs font-medium">Threat Radar</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
