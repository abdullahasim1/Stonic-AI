import { useState, useEffect } from 'react';
import { CheckSquare, Square, Plus, Battery, FileText, Key, Search, MapPin, Trash2 } from 'lucide-react';

export default function SuperFeatures() {
  const [tasks, setTasks] = useState(() => {
    try { return JSON.parse(localStorage.getItem('jarvis_tasks') || '[]'); } catch { return []; }
  });
  const [newTask, setNewTask] = useState('');
  const [battery, setBattery] = useState({ level: 85, charging: true });
  const [password, setPassword] = useState('');
  const [passwordLen, setPasswordLen] = useState(16);
  const [ytQuery, setYtQuery] = useState('');
  const [location, setLocation] = useState('Loading...');

  useEffect(() => {
    localStorage.setItem('jarvis_tasks', JSON.stringify(tasks));
  }, [tasks]);

  useEffect(() => {
    navigator.getBattery?.().then(b => {
      setBattery({ level: Math.round(b.level * 100), charging: b.charging });
    }).catch(() => {});
    navigator.geolocation?.getCurrentPosition(
      (pos) => setLocation(`${pos.coords.latitude.toFixed(2)}, ${pos.coords.longitude.toFixed(2)}`),
      () => setLocation('Unavailable')
    );
  }, []);

  const addTask = () => {
    if (!newTask.trim()) return;
    setTasks(prev => [...prev, { id: Date.now(), text: newTask.trim(), done: false }]);
    setNewTask('');
  };

  const toggleTask = (id) => setTasks(prev => prev.map(t => t.id === id ? { ...t, done: !t.done } : t));
  const deleteTask = (id) => setTasks(prev => prev.filter(t => t.id !== id));

  const genPassword = () => {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*';
    let p = '';
    for (let i = 0; i < passwordLen; i++) p += chars[Math.floor(Math.random() * chars.length)];
    setPassword(p);
  };

  return (
    <div className="grid grid-cols-2 gap-2.5">
      {/* Tasks */}
      <div className="col-span-2 sm:col-span-1 glass rounded-2xl p-4 animate-fade-in relative overflow-hidden">
        <div className="absolute inset-0 scanlines pointer-events-none" />
        <h3 className="text-xs font-semibold tracking-wide text-text mb-3 relative z-10">TASKS</h3>
        <div className="flex gap-2 mb-3 relative z-10">
          <input
            value={newTask}
            onChange={e => setNewTask(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && addTask()}
            placeholder="Add task..."
            className="flex-1 px-2.5 py-1.5 glass rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand/40 border border-border/50 transition-all"
          />
          <button onClick={addTask} className="px-2.5 py-1.5 glass rounded-lg hover:bg-brand/20 border border-brand/30 transition-all">
            <Plus size={14} className="text-brand" />
          </button>
        </div>
        <div className="space-y-1 max-h-40 overflow-y-auto relative z-10">
          {tasks.length === 0 && <p className="text-xs text-text-muted text-center py-4">No tasks</p>}
          {tasks.map(t => (
            <div key={t.id} className="flex items-center gap-2 group">
              <button onClick={() => toggleTask(t.id)} className="text-text-muted hover:text-brand transition-colors">
                {t.done ? <CheckSquare size={14} className="text-accent-green" /> : <Square size={14} />}
              </button>
              <span className={`text-sm flex-1 ${t.done ? 'line-through text-text-muted' : 'text-text'}`}>{t.text}</span>
              <button onClick={() => deleteTask(t.id)} className="opacity-0 group-hover:opacity-100 text-accent-red hover:text-accent-red/80 transition-all"><Trash2 size={12} /></button>
            </div>
          ))}
        </div>
      </div>

      {/* Battery */}
      <div className="glass rounded-2xl p-4 animate-fade-in relative overflow-hidden" style={{ animationDelay: '60ms' }}>
        <div className="absolute inset-0 scanlines pointer-events-none" />
        <h3 className="text-xs font-semibold tracking-wide text-text mb-3 flex items-center gap-2 relative z-10">
          <Battery size={13} className="text-accent-green" /> BATTERY
        </h3>
        <div className="text-center py-2 relative z-10">
          <p className="text-3xl font-bold font-mono text-accent-green">{battery.level}%</p>
          <p className="text-[11px] text-text-muted mt-1">{battery.charging ? 'Charging' : 'On Battery'}</p>
          <div className="w-full h-1.5 glass rounded-full mt-2 overflow-hidden">
            <div className="h-full bg-gradient-to-r from-accent-green to-accent-cyan rounded-full transition-all duration-500" style={{ width: `${battery.level}%` }} />
          </div>
        </div>
      </div>

      {/* Password Generator */}
      <div className="glass rounded-2xl p-4 animate-fade-in relative overflow-hidden" style={{ animationDelay: '120ms' }}>
        <div className="absolute inset-0 scanlines pointer-events-none" />
        <h3 className="text-xs font-semibold tracking-wide text-text mb-3 flex items-center gap-2 relative z-10">
          <Key size={13} className="text-accent-amber" /> PASSWORD
        </h3>
        <div className="flex gap-2 mb-2 relative z-10">
          <input type="range" min="8" max="64" value={passwordLen} onChange={e => setPasswordLen(+e.target.value)} className="flex-1 accent-brand" />
          <span className="text-[11px] font-mono text-text-muted w-6">{passwordLen}</span>
        </div>
        <button onClick={genPassword} className="w-full py-1.5 glass rounded-lg text-[11px] font-semibold hover:bg-brand/20 border border-brand/30 text-brand mb-2 transition-all relative z-10">Generate</button>
        {password && (
          <div className="glass rounded-lg p-2 text-[11px] text-text font-mono break-all relative z-10">{password}</div>
        )}
      </div>

      {/* YouTube */}
      <div className="glass rounded-2xl p-4 animate-fade-in relative overflow-hidden" style={{ animationDelay: '180ms' }}>
        <div className="absolute inset-0 scanlines pointer-events-none" />
        <h3 className="text-xs font-semibold tracking-wide text-text mb-3 flex items-center gap-2 relative z-10">
          <Search size={13} className="text-accent-red" /> YOUTUBE
        </h3>
        <div className="relative z-10">
          <input
            value={ytQuery}
            onChange={e => setYtQuery(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && ytQuery) window.open(`https://youtube.com/results?search_query=${encodeURIComponent(ytQuery)}`, '_blank'); }}
            placeholder="Search..."
            className="w-full px-2.5 py-1.5 glass rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand/40 border border-border/50 transition-all"
          />
        </div>
      </div>

      {/* Daily Summary */}
      <div className="col-span-2 sm:col-span-1 glass rounded-2xl p-4 animate-fade-in relative overflow-hidden" style={{ animationDelay: '240ms' }}>
        <div className="absolute inset-0 scanlines pointer-events-none" />
        <h3 className="text-xs font-semibold tracking-wide text-text mb-3 flex items-center gap-2 relative z-10">
          <FileText size={13} className="text-brand" /> SUMMARY
        </h3>
        <div className="text-sm text-text-muted space-y-1.5 relative z-10">
          <p>Tasks completed: <span className="font-mono text-accent-green">{tasks.filter(t => t.done).length}/{tasks.length}</span></p>
          <p>Session: <span className="font-mono">{new Date().toLocaleDateString()}</span></p>
          <p className="flex items-center gap-1"><MapPin size={11} /> <span className="font-mono text-[11px]">{location}</span></p>
        </div>
      </div>
    </div>
  );
}
