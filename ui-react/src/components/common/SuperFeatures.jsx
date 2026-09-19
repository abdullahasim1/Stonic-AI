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
    <div className="grid grid-cols-2 gap-3">
      <div className="col-span-2 sm:col-span-1 bg-bg-card border border-border rounded-xl p-4">
        <h3 className="text-sm font-medium text-text mb-3">Tasks</h3>
        <div className="flex gap-2 mb-3">
          <input value={newTask} onChange={e => setNewTask(e.target.value)} onKeyDown={e => e.key === 'Enter' && addTask()}
            placeholder="Add task..." className="flex-1 px-2 py-1.5 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
          <button onClick={addTask} className="px-2 py-1.5 bg-brand rounded-lg text-white hover:bg-brand/80 transition-colors"><Plus size={14} /></button>
        </div>
        <div className="space-y-1 max-h-40 overflow-y-auto">
          {tasks.length === 0 && <p className="text-xs text-text-muted text-center py-4">No tasks</p>}
          {tasks.map(t => (
            <div key={t.id} className="flex items-center gap-2 group">
              <button onClick={() => toggleTask(t.id)} className="text-text-muted hover:text-brand transition-colors">
                {t.done ? <CheckSquare size={14} className="text-green-400" /> : <Square size={14} />}
              </button>
              <span className={`text-sm flex-1 ${t.done ? 'line-through text-text-muted' : 'text-text'}`}>{t.text}</span>
              <button onClick={() => deleteTask(t.id)} className="opacity-0 group-hover:opacity-100 text-red-400 hover:text-red-300 transition-all"><Trash2 size={12} /></button>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-bg-card border border-border rounded-xl p-4">
        <h3 className="text-sm font-medium text-text mb-3 flex items-center gap-2"><Battery size={14} className="text-green-400" /> Battery</h3>
        <div className="text-center py-2">
          <p className="text-3xl font-bold text-text">{battery.level}%</p>
          <p className="text-xs text-text-muted mt-1">{battery.charging ? 'Charging' : 'On Battery'}</p>
          <div className="w-full h-2 bg-bg-elevated rounded-full mt-2 overflow-hidden">
            <div className="h-full bg-green-400 rounded-full" style={{ width: `${battery.level}%` }} />
          </div>
        </div>
      </div>

      <div className="bg-bg-card border border-border rounded-xl p-4">
        <h3 className="text-sm font-medium text-text mb-3 flex items-center gap-2"><Key size={14} className="text-yellow-400" /> Password Generator</h3>
        <div className="flex gap-2 mb-2">
          <input type="range" min="8" max="64" value={passwordLen} onChange={e => setPasswordLen(+e.target.value)} className="flex-1 accent-brand" />
          <span className="text-xs text-text-muted w-6">{passwordLen}</span>
        </div>
        <button onClick={genPassword} className="w-full py-1.5 bg-brand hover:bg-brand/80 rounded-lg text-sm text-white mb-2 transition-colors">Generate</button>
        {password && (
          <div className="bg-bg-elevated rounded-lg p-2 text-xs text-text font-mono break-all">{password}</div>
        )}
      </div>

      <div className="bg-bg-card border border-border rounded-xl p-4">
        <h3 className="text-sm font-medium text-text mb-3 flex items-center gap-2"><Search size={14} className="text-red-400" /> YouTube</h3>
        <div className="flex gap-2">
          <input value={ytQuery} onChange={e => setYtQuery(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && ytQuery) window.open(`https://youtube.com/results?search_query=${encodeURIComponent(ytQuery)}`, '_blank'); }}
            placeholder="Search YouTube..." className="flex-1 px-2 py-1.5 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
        </div>
      </div>

      <div className="col-span-2 sm:col-span-1 bg-bg-card border border-border rounded-xl p-4">
        <h3 className="text-sm font-medium text-text mb-3 flex items-center gap-2"><FileText size={14} className="text-brand" /> Daily Summary</h3>
        <div className="text-sm text-text-muted space-y-1">
          <p>Tasks completed: {tasks.filter(t => t.done).length}/{tasks.length}</p>
          <p>Session started: {new Date().toLocaleDateString()}</p>
          <p className="flex items-center gap-1"><MapPin size={12} /> {location}</p>
        </div>
      </div>
    </div>
  );
}
