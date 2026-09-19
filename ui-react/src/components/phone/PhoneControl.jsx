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
    <div className="flex flex-col items-center gap-4">
      <div className="flex items-center gap-2 text-sm">
        {connected ? <Wifi size={14} className="text-green-400" /> : <WifiOff size={14} className="text-red-400" />}
        <span className={connected ? 'text-green-400' : 'text-red-400'}>
          {connected ? 'Connected' : 'Disconnected'}
        </span>
      </div>

      <div className="relative w-64 h-[480px] bg-black rounded-3xl border-2 border-border overflow-hidden">
        <div className="absolute top-0 inset-x-0 h-6 bg-black rounded-b-xl mx-8" />
        <div className="w-full h-full bg-bg-elevated flex items-center justify-center">
          {mirrorData?.screenshot ? (
            <img src={mirrorData.screenshot} alt="mirror" className="w-full h-full object-cover" />
          ) : (
            <Smartphone size={48} className="text-text-muted" />
          )}
        </div>

        <div className="absolute bottom-0 inset-x-0 bg-bg-card/90 backdrop-blur border-t border-border p-2">
          <div className="grid grid-cols-4 gap-2">
            {apps.map(app => (
              <button key={app.id} onClick={() => action(`open_${app.id}`)} className="flex flex-col items-center gap-1 p-2 rounded-lg hover:bg-bg-elevated transition-colors">
                <span className="text-xl">{app.icon}</span>
                <span className="text-[10px] text-text-muted">{app.name}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="flex gap-2">
        <button onClick={() => action('back')} className="p-2 rounded-lg bg-bg-elevated hover:bg-border text-text-muted transition-colors">
          <ArrowLeft size={18} />
        </button>
        <button onClick={() => action('home')} className="p-2 rounded-lg bg-bg-elevated hover:bg-border text-text-muted transition-colors">
          <Home size={18} />
        </button>
        <button onClick={() => action('tasks')} className="p-2 rounded-lg bg-bg-elevated hover:bg-border text-text-muted transition-colors">
          <LayoutGrid size={18} />
        </button>
      </div>

      <div className="flex gap-2">
        <button onClick={() => action('unlock')} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-bg-elevated hover:bg-border text-text-muted text-sm transition-colors" disabled={loading}>
          <Unlock size={14} /> Unlock
        </button>
        <button onClick={() => action('screenshot')} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-bg-elevated hover:bg-border text-text-muted text-sm transition-colors" disabled={loading}>
          <Camera size={14} /> Screenshot
        </button>
        <button onClick={() => action('notifications')} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-bg-elevated hover:bg-border text-text-muted text-sm transition-colors" disabled={loading}>
          <Bell size={14} /> Notifications
        </button>
        <button onClick={() => action('sms')} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-bg-elevated hover:bg-border text-text-muted text-sm transition-colors" disabled={loading}>
          <MessageSquare size={14} /> SMS
        </button>
      </div>
    </div>
  );
}
