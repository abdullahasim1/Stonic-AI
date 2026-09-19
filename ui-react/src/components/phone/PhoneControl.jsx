import { useState, useEffect } from 'react';
import { Smartphone, Wifi, WifiOff, ArrowLeft, Home, LayoutGrid, Unlock, Camera, Bell, MessageSquare } from 'lucide-react';

const apps = [
  { id: 'whatsapp', name: 'WhatsApp', icon: '💬', color: 'bg-green-600' },
  { id: 'chrome', name: 'Chrome', icon: '🌐', color: 'bg-blue-600' },
  { id: 'settings', name: 'Settings', icon: '⚙️', color: 'bg-gray-600' },
  { id: 'camera', name: 'Camera', icon: '📷', color: 'bg-purple-600' },
];

export default function PhoneControl() {
  const [connected, setConnected] = useState(false);
  const [mirrorData, setMirrorData] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch('/api/phone/status')
      .then(r => r.json())
      .then(d => { setConnected(d.connected); setMirrorData(d); })
      .catch(() => setConnected(false));
  }, []);

  const action = async (type) => {
    setLoading(true);
    try {
      await fetch('/api/phone/action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: type }),
      });
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex flex-col items-center gap-4 animate-fade-in">
      <div className="flex items-center gap-2 text-sm">
        {connected ? <Wifi size={14} className="text-accent-green" /> : <WifiOff size={14} className="text-accent-red" />}
        <span className={connected ? 'text-accent-green font-semibold' : 'text-accent-red font-semibold'}>
          {connected ? 'Connected' : 'Disconnected'}
        </span>
      </div>

      <div className="relative w-64 h-[480px] glass rounded-3xl border border-border overflow-hidden">
        <div className="absolute top-0 inset-x-0 h-6 bg-black rounded-b-xl mx-8" />
        <div className="w-full h-full bg-bg-elevated/50 flex items-center justify-center">
          {mirrorData?.screenshot ? (
            <img src={mirrorData.screenshot} alt="mirror" className="w-full h-full object-cover" />
          ) : (
            <Smartphone size={40} className="text-text-muted" />
          )}
        </div>

        <div className="absolute bottom-0 inset-x-0 glass border-t border-border p-2">
          <div className="grid grid-cols-4 gap-2">
            {apps.map(app => (
              <button key={app.id} onClick={() => action(`open_${app.id}`)} className="flex flex-col items-center gap-1 p-2 rounded-xl hover:bg-white/5 transition-all">
                <span className="text-xl">{app.icon}</span>
                <span className="text-[10px] text-text-muted">{app.name}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="flex gap-2">
        <button onClick={() => action('back')} className="p-2.5 glass rounded-xl hover:bg-white/5 border border-border transition-all">
          <ArrowLeft size={16} className="text-text-muted" />
        </button>
        <button onClick={() => action('home')} className="p-2.5 glass rounded-xl hover:bg-white/5 border border-border transition-all">
          <Home size={16} className="text-text-muted" />
        </button>
        <button onClick={() => action('tasks')} className="p-2.5 glass rounded-xl hover:bg-white/5 border border-border transition-all">
          <LayoutGrid size={16} className="text-text-muted" />
        </button>
      </div>

      <div className="flex gap-2">
        <button onClick={() => action('unlock')} className="flex items-center gap-1.5 px-3 py-1.5 glass rounded-xl hover:bg-white/5 border border-border text-text-muted text-[11px] font-medium transition-all" disabled={loading}>
          <Unlock size={13} /> Unlock
        </button>
        <button onClick={() => action('screenshot')} className="flex items-center gap-1.5 px-3 py-1.5 glass rounded-xl hover:bg-white/5 border border-border text-text-muted text-[11px] font-medium transition-all" disabled={loading}>
          <Camera size={13} /> Screen
        </button>
        <button onClick={() => action('notifications')} className="flex items-center gap-1.5 px-3 py-1.5 glass rounded-xl hover:bg-white/5 border border-border text-text-muted text-[11px] font-medium transition-all" disabled={loading}>
          <Bell size={13} /> Notifs
        </button>
        <button onClick={() => action('sms')} className="flex items-center gap-1.5 px-3 py-1.5 glass rounded-xl hover:bg-white/5 border border-border text-text-muted text-[11px] font-medium transition-all" disabled={loading}>
          <MessageSquare size={13} /> SMS
        </button>
      </div>
    </div>
  );
}
