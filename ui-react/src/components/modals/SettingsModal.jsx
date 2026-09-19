import { useState } from 'react';
import { Volume2, Palette, Brain, Database, Shield } from 'lucide-react';

const sections = [
  { id: 'voice', label: 'Voice', icon: Volume2 },
  { id: 'theme', label: 'Theme', icon: Palette },
  { id: 'ai', label: 'AI Model', icon: Brain },
  { id: 'memory', label: 'Memory', icon: Database },
  { id: 'security', label: 'Security', icon: Shield },
];

const themes = [
  { id: 'professional', name: 'Professional', colors: ['#18181b', '#27272a', '#6366f1'] },
  { id: 'cyberpunk', name: 'Cyberpunk', colors: ['#0a0a0a', '#1a0a2e', '#e040fb'] },
  { id: 'light', name: 'Light', colors: ['#ffffff', '#f4f4f5', '#6366f1'] },
  { id: 'dark', name: 'Dark', colors: ['#000000', '#111111', '#818cf8'] },
];

const providers = ['OpenAI', 'Anthropic', 'Google', 'Ollama', 'Local'];

export default function SettingsModal() {
  const [section, setSection] = useState('voice');
  const [speechRate, setSpeechRate] = useState(1);
  const [pitch, setPitch] = useState(1);
  const [selectedTheme, setSelectedTheme] = useState('professional');
  const [provider, setProvider] = useState('OpenAI');
  const [decayThreshold, setDecayThreshold] = useState(30);
  const [workingTTL, setWorkingTTL] = useState(5);

  return (
    <div className="flex gap-4">
      <div className="w-32 shrink-0 space-y-1">
        {sections.map(s => (
          <button key={s.id} onClick={() => setSection(s.id)}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors ${
              section === s.id ? 'bg-brand/20 text-brand' : 'text-text-muted hover:bg-bg-elevated'
            }`}>
            <s.icon size={14} /> {s.label}
          </button>
        ))}
      </div>

      <div className="flex-1 min-w-0">
        {section === 'voice' && (
          <div className="space-y-4">
            <div>
              <label className="text-sm text-text mb-2 block">Speech Rate: {speechRate.toFixed(1)}x</label>
              <input type="range" min="0.5" max="2" step="0.1" value={speechRate} onChange={e => setSpeechRate(+e.target.value)}
                className="w-full accent-brand" />
            </div>
            <div>
              <label className="text-sm text-text mb-2 block">Pitch: {pitch.toFixed(1)}</label>
              <input type="range" min="0.5" max="2" step="0.1" value={pitch} onChange={e => setPitch(+e.target.value)}
                className="w-full accent-brand" />
            </div>
          </div>
        )}

        {section === 'theme' && (
          <div className="grid grid-cols-2 gap-3">
            {themes.map(t => (
              <button key={t.id} onClick={() => setSelectedTheme(t.id)}
                className={`p-3 rounded-xl border transition-colors ${selectedTheme === t.id ? 'border-brand bg-brand/10' : 'border-border bg-bg-elevated hover:border-brand/50'}`}>
                <div className="flex gap-1.5 mb-2">
                  {t.colors.map((c, i) => (
                    <div key={i} className="w-5 h-5 rounded-full border border-border" style={{ backgroundColor: c }} />
                  ))}
                </div>
                <span className="text-sm text-text">{t.name}</span>
              </button>
            ))}
          </div>
        )}

        {section === 'ai' && (
          <div className="space-y-2">
            {providers.map(p => (
              <button key={p} onClick={() => setProvider(p)}
                className={`w-full text-left px-4 py-3 rounded-lg border text-sm transition-colors ${
                  provider === p ? 'border-brand bg-brand/10 text-brand' : 'border-border bg-bg-elevated text-text hover:border-brand/50'
                }`}>
                {p}
              </button>
            ))}
          </div>
        )}

        {section === 'memory' && (
          <div className="space-y-4">
            <div>
              <label className="text-sm text-text mb-2 block">Decay Threshold: {decayThreshold} days</label>
              <input type="range" min="7" max="90" value={decayThreshold} onChange={e => setDecayThreshold(+e.target.value)}
                className="w-full accent-brand" />
            </div>
            <div>
              <label className="text-sm text-text mb-2 block">Working Memory TTL: {workingTTL} min</label>
              <input type="range" min="1" max="30" value={workingTTL} onChange={e => setWorkingTTL(+e.target.value)}
                className="w-full accent-brand" />
            </div>
          </div>
        )}

        {section === 'security' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between p-3 bg-bg-elevated rounded-lg border border-border">
              <span className="text-sm text-text">Two-factor Auth</span>
              <div className="w-9 h-5 bg-brand rounded-full relative cursor-pointer">
                <span className="absolute top-0.5 right-0.5 w-4 h-4 bg-white rounded-full" />
              </div>
            </div>
            <div className="flex items-center justify-between p-3 bg-bg-elevated rounded-lg border border-border">
              <span className="text-sm text-text">Command Approval</span>
              <div className="w-9 h-5 bg-brand rounded-full relative cursor-pointer">
                <span className="absolute top-0.5 right-0.5 w-4 h-4 bg-white rounded-full" />
              </div>
            </div>
            <div className="flex items-center justify-between p-3 bg-bg-elevated rounded-lg border border-border">
              <span className="text-sm text-text">Auto-lock Timeout</span>
              <span className="text-sm text-text-muted">15 min</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
