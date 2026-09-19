import { useState, useEffect } from 'react';
import { Brain, Clock, Archive, KeyRound, BookOpen, Plus, Search } from 'lucide-react';

const tiers = [
  { id: 'working', label: 'Working Memory', icon: Brain, color: 'text-brand' },
  { id: 'short_term', label: 'Short-term', icon: Clock, color: 'text-yellow-400' },
  { id: 'long_term', label: 'Long-term', icon: Archive, color: 'text-green-400' },
  { id: 'core', label: 'Core Facts', icon: KeyRound, color: 'text-red-400' },
  { id: 'episodic', label: 'Episodic', icon: BookOpen, color: 'text-purple-400' },
];

export default function MemoryModal() {
  const [memory, setMemory] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [newKey, setNewKey] = useState('');
  const [newValue, setNewValue] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchMemory = () => {
    setLoading(true);
    fetch('/api/memory')
      .then(r => r.json())
      .then(d => { setMemory(d); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(() => { fetchMemory(); }, []);

  const searchMemory = async () => {
    if (!searchQuery) { setSearchResults([]); return; }
    try {
      const r = await fetch(`/api/memory/search?q=${encodeURIComponent(searchQuery)}`);
      const d = await r.json();
      setSearchResults(d.results || d.facts || []);
    } catch { setSearchResults([]); }
  };

  useEffect(() => { searchMemory(); }, [searchQuery]);

  const addFact = async () => {
    if (!newKey || !newValue) return;
    try {
      await fetch('/api/memory', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key: newKey, value: newValue }),
      });
      setNewKey('');
      setNewValue('');
      fetchMemory();
    } catch {}
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 bg-bg-elevated rounded-lg px-3 py-2 border border-border">
        <Search size={16} className="text-text-muted" />
        <input value={searchQuery} onChange={e => setSearchQuery(e.target.value)} placeholder="Search memories..."
          className="flex-1 bg-transparent text-sm text-text placeholder-text-muted outline-none" />
      </div>

      {searchResults.length > 0 && (
        <div className="bg-bg-elevated rounded-xl border border-border p-3 space-y-1 max-h-32 overflow-y-auto">
          {searchResults.map((r, i) => (
            <div key={i} className="text-sm"><span className="text-brand">{r.key || r[0]}</span>: <span className="text-text-muted">{r.value || r[1]}</span></div>
          ))}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-8"><div className="w-6 h-6 border-2 border-brand border-t-transparent rounded-full animate-spin" /></div>
      ) : (
        <div className="grid grid-cols-1 gap-2">
          {tiers.map(t => {
            const count = memory?.[t.id]?.length || memory?.counts?.[t.id] || 0;
            const items = memory?.[t.id] || [];
            return (
              <div key={t.id} className="bg-bg-elevated rounded-xl border border-border p-3">
                <div className="flex items-center gap-2 mb-2">
                  <t.icon size={16} className={t.color} />
                  <span className="text-sm font-medium text-text">{t.label}</span>
                  <span className="ml-auto text-xs text-text-muted bg-bg-card px-2 py-0.5 rounded-full">{count}</span>
                </div>
                {items.length > 0 && (
                  <div className="space-y-1 ml-6">
                    {items.slice(0, 3).map((item, i) => (
                      <p key={i} className="text-xs text-text-muted truncate">{typeof item === 'string' ? item : `${item.key}: ${item.value}`}</p>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      <div className="border-t border-border pt-4">
        <h4 className="text-sm font-medium text-text mb-2">Add Fact</h4>
        <div className="flex gap-2">
          <input value={newKey} onChange={e => setNewKey(e.target.value)} placeholder="Key"
            className="flex-1 px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
          <input value={newValue} onChange={e => setNewValue(e.target.value)} placeholder="Value"
            className="flex-1 px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
          <button onClick={addFact} disabled={!newKey || !newValue}
            className="px-3 py-2 bg-brand hover:bg-brand/80 rounded-lg text-white transition-colors disabled:opacity-40">
            <Plus size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}
