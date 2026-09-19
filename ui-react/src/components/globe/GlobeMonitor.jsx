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
    <div className="flex-1 flex flex-col bg-bg-card rounded-xl border border-border overflow-hidden min-h-0">
      {/* Tabs */}
      <div className="flex items-center border-b border-border shrink-0">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id)}
            className={`flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs font-medium transition-colors border-b-2 ${
              activeTab === id
                ? 'text-brand border-brand'
                : 'text-text-muted border-transparent hover:text-text'
            }`}
          >
            <Icon size={13} />
            {label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto min-h-0">
        {activeTab === 'globe' && (
          <div className="h-full flex items-center justify-center text-text-muted">
            <div className="text-center">
              <GlobeIcon size={32} className="mx-auto mb-2 opacity-30" />
              <p className="text-xs">3D Globe</p>
            </div>
          </div>
        )}

        {activeTab === 'news' && (
          <div className="p-3 space-y-2">
            {headlines.length === 0 && (
              <p className="text-xs text-text-muted text-center py-8">Loading headlines...</p>
            )}
            {headlines.map((h, i) => (
              <div key={i} className="p-3 rounded-lg bg-bg-elevated/50 border border-border/50 hover:border-border transition-colors cursor-pointer">
                <div className="flex items-start gap-2">
                  {h.hot && <span className="w-1.5 h-1.5 rounded-full bg-accent-red mt-1.5 shrink-0 animate-pulse" />}
                  <p className="text-xs leading-relaxed">{h.title}</p>
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-bg-card text-text-muted">{h.category}</span>
                  <span className="text-[10px] text-text-muted">{h.region}</span>
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === 'threats' && (
          <div className="h-full flex items-center justify-center text-text-muted">
            <div className="text-center">
              <Shield size={32} className="mx-auto mb-2 opacity-30" />
              <p className="text-xs">Threat Radar</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
