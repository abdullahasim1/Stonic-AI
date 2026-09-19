import { useState, useRef, useEffect } from 'react';
import { Radio, Smartphone, Monitor, Share2, Play, Pause, SkipForward, Volume2, VolumeX } from 'lucide-react';

const tabs = ['radar', 'phone', 'screen', 'share'];

export default function MediaLink() {
  const [tab, setTab] = useState('radar');
  const [playing, setPlaying] = useState(false);
  const [volume, setVolume] = useState(75);
  const [radarAngle, setRadarAngle] = useState(0);
  const canvasRef = useRef(null);

  useEffect(() => {
    if (tab !== 'radar') return;
    const interval = setInterval(() => setRadarAngle(a => (a + 2) % 360), 50);
    return () => clearInterval(interval);
  }, [tab]);

  useEffect(() => {
    if (tab !== 'radar') return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = (canvas.width = canvas.offsetWidth);
    const h = (canvas.height = canvas.offsetHeight);
    const cx = w / 2, cy = h / 2, r = Math.min(w, h) / 2 - 10;

    ctx.clearRect(0, 0, w, h);
    ctx.strokeStyle = '#27272a';
    ctx.lineWidth = 1;
    for (let i = 1; i <= 4; i++) {
      ctx.beginPath();
      ctx.arc(cx, cy, (r / 4) * i, 0, Math.PI * 2);
      ctx.stroke();
    }
    const lines = 12;
    for (let i = 0; i < lines; i++) {
      const a = (Math.PI * 2 * i) / lines;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
      ctx.stroke();
    }
    const grad = ctx.createConicGradient((radarAngle * Math.PI) / 180, cx, cy);
    grad.addColorStop(0, 'rgba(99,102,241,0.4)');
    grad.addColorStop(0.25, 'rgba(99,102,241,0)');
    grad.addColorStop(1, 'rgba(99,102,241,0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();
    const blips = [
      { x: 0.3, y: 0.4 }, { x: 0.7, y: 0.3 }, { x: 0.5, y: 0.6 },
      { x: 0.2, y: 0.7 }, { x: 0.8, y: 0.5 },
    ];
    blips.forEach(b => {
      ctx.fillStyle = '#6366f1';
      ctx.beginPath();
      ctx.arc(cx + (b.x - 0.5) * r * 2, cy + (b.y - 0.5) * r * 2, 3, 0, Math.PI * 2);
      ctx.fill();
    });
  }, [tab, radarAngle]);

  const controlMedia = (action) => {
    fetch('/api/media/control', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action }),
    });
    if (action === 'play_pause') setPlaying(!playing);
    if (action === 'volume_up') setVolume(v => Math.min(100, v + 10));
    if (action === 'volume_down') setVolume(v => Math.max(0, v - 10));
  };

  const iconMap = { radar: Radio, phone: Smartphone, screen: Monitor, share: Share2 };

  return (
    <div className="space-y-4">
      <div className="flex gap-1 bg-bg-elevated rounded-lg p-1">
        {tabs.map(t => {
          const Icon = iconMap[t];
          return (
            <button key={t} onClick={() => setTab(t)}
              className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-md text-sm font-medium capitalize transition-colors ${
                tab === t ? 'bg-brand text-white' : 'text-text-muted hover:text-text'
              }`}>
              <Icon size={14} /> {t}
            </button>
          );
        })}
      </div>

      <div className="aspect-video bg-black rounded-xl overflow-hidden flex items-center justify-center relative">
        {tab === 'radar' && <canvas ref={canvasRef} className="w-full h-full" />}
        {tab === 'phone' && <Smartphone size={48} className="text-text-muted" />}
        {tab === 'screen' && <Monitor size={48} className="text-text-muted" />}
        {tab === 'share' && (
          <button onClick={() => controlMedia('share_screen')}
            className="px-4 py-2 bg-brand rounded-lg text-sm font-medium hover:bg-brand/80 transition-colors">
            Start Screen Share
          </button>
        )}
      </div>

      <div className="flex items-center justify-center gap-3 py-2">
        <button onClick={() => controlMedia('play_pause')}
          className="p-3 bg-brand rounded-full hover:bg-brand/80 text-white transition-colors">
          {playing ? <Pause size={18} /> : <Play size={18} />}
        </button>
        <button onClick={() => controlMedia('next')}
          className="p-2 bg-bg-elevated rounded-full hover:bg-border text-text-muted transition-colors">
          <SkipForward size={16} />
        </button>
        <button onClick={() => controlMedia('volume_down')}
          className="p-2 bg-bg-elevated rounded-full hover:bg-border text-text-muted transition-colors">
          <VolumeX size={16} />
        </button>
        <span className="text-xs text-text-muted w-8 text-center">{volume}%</span>
        <button onClick={() => controlMedia('volume_up')}
          className="p-2 bg-bg-elevated rounded-full hover:bg-border text-text-muted transition-colors">
          <Volume2 size={16} />
        </button>
      </div>
    </div>
  );
}
