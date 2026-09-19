import { useState, useRef, useEffect } from 'react';
import { Radio, Smartphone, Monitor, Share2, Play, Pause, SkipForward, Volume2, VolumeX } from 'lucide-react';

const tabs = ['radar', 'phone', 'screen', 'share'];
const iconMap = { radar: Radio, phone: Smartphone, screen: Monitor, share: Share2 };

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
    ctx.strokeStyle = 'rgba(6, 182, 212, 0.08)';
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
    grad.addColorStop(0, 'rgba(6, 182, 212, 0.35)');
    grad.addColorStop(0.25, 'rgba(6, 182, 212, 0)');
    grad.addColorStop(1, 'rgba(6, 182, 212, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();
    const blips = [
      { x: 0.3, y: 0.4 }, { x: 0.7, y: 0.3 }, { x: 0.5, y: 0.6 },
      { x: 0.2, y: 0.7 }, { x: 0.8, y: 0.5 },
    ];
    blips.forEach(b => {
      ctx.fillStyle = '#22d3ee';
      ctx.shadowColor = '#22d3ee';
      ctx.shadowBlur = 8;
      ctx.beginPath();
      ctx.arc(cx + (b.x - 0.5) * r * 2, cy + (b.y - 0.5) * r * 2, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;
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

  return (
    <div className="space-y-3 animate-fade-in">
      {/* Tabs */}
      <div className="flex gap-1 glass rounded-xl p-1">
        {tabs.map(t => {
          const Icon = iconMap[t];
          return (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-[11px] font-semibold capitalize transition-all duration-300 ${
                tab === t ? 'bg-brand/20 text-brand border border-brand/30' : 'text-text-muted hover:text-text hover:bg-white/5'
              }`}
            >
              <Icon size={13} /> {t}
            </button>
          );
        })}
      </div>

      {/* Display */}
      <div className="aspect-video glass rounded-xl overflow-hidden flex items-center justify-center relative">
        <div className="absolute inset-0 scanlines pointer-events-none" />
        {tab === 'radar' && <canvas ref={canvasRef} className="w-full h-full relative z-10" />}
        {tab === 'phone' && <Smartphone size={40} className="text-text-muted relative z-10" />}
        {tab === 'screen' && <Monitor size={40} className="text-text-muted relative z-10" />}
        {tab === 'share' && (
          <button
            onClick={() => controlMedia('share_screen')}
            className="px-4 py-2 glass rounded-xl text-sm font-medium hover:bg-brand/20 border border-brand/30 transition-all relative z-10"
          >
            Start Screen Share
          </button>
        )}
      </div>

      {/* Transport Controls */}
      <div className="flex items-center justify-center gap-3 py-1">
        <button
          onClick={() => controlMedia('play_pause')}
          className="p-3 glass rounded-full hover:bg-brand/20 border border-brand/30 transition-all"
        >
          {playing ? <Pause size={16} className="text-brand" /> : <Play size={16} className="text-brand" />}
        </button>
        <button
          onClick={() => controlMedia('next')}
          className="p-2.5 glass rounded-full hover:bg-white/5 border border-border transition-all"
        >
          <SkipForward size={14} className="text-text-muted" />
        </button>
        <button
          onClick={() => controlMedia('volume_down')}
          className="p-2.5 glass rounded-full hover:bg-white/5 border border-border transition-all"
        >
          <VolumeX size={14} className="text-text-muted" />
        </button>
        <span className="text-[11px] font-mono text-text-muted w-8 text-center">{volume}%</span>
        <button
          onClick={() => controlMedia('volume_up')}
          className="p-2.5 glass rounded-full hover:bg-white/5 border border-border transition-all"
        >
          <Volume2 size={14} className="text-text-muted" />
        </button>
      </div>
    </div>
  );
}
