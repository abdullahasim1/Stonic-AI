import { useState, useEffect } from 'react';
import { Heart, TrendingUp, Star, Zap } from 'lucide-react';

const moods = {
  focused: { color: 'bg-brand', label: 'Focused' },
  happy: { color: 'bg-green-500', label: 'Happy' },
  curious: { color: 'bg-yellow-500', label: 'Curious' },
  tired: { color: 'bg-gray-500', label: 'Tired' },
  excited: { color: 'bg-purple-500', label: 'Excited' },
};

export default function SoulModal() {
  const [soul, setSoul] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch('/api/soul')
      .then(r => r.json())
      .then(d => { setSoul(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const currentMood = soul?.mood || 'focused';
  const moodInfo = moods[currentMood] || moods.focused;
  const traits = soul?.traits || { curiosity: 80, helpfulness: 90, patience: 75, humor: 60, intelligence: 95 };
  const moodHistory = soul?.mood_history || [
    { mood: 'focused', time: '2m ago' }, { mood: 'curious', time: '15m ago' }, { mood: 'happy', time: '1h ago' },
  ];
  const relationship = soul?.relationship_level || 72;
  const stage = soul?.evolution_stage || 'Learning';

  return (
    loading ? (
      <div className="flex items-center justify-center py-12"><div className="w-6 h-6 border-2 border-brand border-t-transparent rounded-full animate-spin" /></div>
    ) : (
      <div className="space-y-5">
        <div className="flex items-center gap-4 p-4 bg-bg-elevated rounded-xl border border-border">
          <div className={`w-4 h-4 rounded-full ${moodInfo.color}`} />
          <div>
            <p className="text-sm text-text-muted">Current Mood</p>
            <p className="text-lg font-semibold text-text">{moodInfo.label}</p>
          </div>
        </div>

        <div>
          <h4 className="text-sm font-medium text-text mb-2 flex items-center gap-2"><Star size={14} className="text-yellow-400" /> Personality Traits</h4>
          <div className="space-y-2">
            {Object.entries(traits).map(([trait, value]) => (
              <div key={trait} className="flex items-center gap-3">
                <span className="text-xs text-text-muted capitalize w-24">{trait}</span>
                <div className="flex-1 h-2 bg-bg-elevated rounded-full overflow-hidden">
                  <div className="h-full bg-brand rounded-full transition-all" style={{ width: `${value}%` }} />
                </div>
                <span className="text-xs text-text-muted w-8 text-right">{value}</span>
              </div>
            ))}
          </div>
        </div>

        <div>
          <h4 className="text-sm font-medium text-text mb-2 flex items-center gap-2"><Heart size={14} className="text-red-400" /> Relationship</h4>
          <div className="bg-bg-elevated rounded-xl p-3 border border-border">
            <div className="h-2 bg-border rounded-full overflow-hidden mb-2">
              <div className="h-full bg-red-400 rounded-full" style={{ width: `${relationship}%` }} />
            </div>
            <p className="text-xs text-text-muted">Level {relationship}/100</p>
          </div>
        </div>

        <div className="flex items-center gap-3 p-3 bg-bg-elevated rounded-xl border border-border">
          <Zap size={16} className="text-brand" />
          <div>
            <p className="text-xs text-text-muted">Evolution Stage</p>
            <p className="text-sm font-medium text-text">{stage}</p>
          </div>
        </div>

        <div>
          <h4 className="text-sm font-medium text-text mb-2 flex items-center gap-2"><TrendingUp size={14} className="text-green-400" /> Mood History</h4>
          <div className="space-y-1">
            {moodHistory.map((h, i) => (
              <div key={i} className="flex items-center gap-3 px-3 py-1.5 rounded-lg bg-bg-elevated text-sm">
                <div className={`w-2.5 h-2.5 rounded-full ${(moods[h.mood] || moods.focused).color}`} />
                <span className="text-text capitalize">{(moods[h.mood] || moods.focused).label}</span>
                <span className="ml-auto text-xs text-text-muted">{h.time}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    )
  );
}
