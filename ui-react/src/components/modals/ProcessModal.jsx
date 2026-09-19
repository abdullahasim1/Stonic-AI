import { useState, useEffect } from 'react';
import { RefreshCw, XCircle, Cpu } from 'lucide-react';

export default function ProcessModal() {
  const [processes, setProcesses] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchProcesses = () => {
    setLoading(true);
    fetch('/api/processes')
      .then(r => r.json())
      .then(d => { setProcesses(d.processes || d || []); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(() => { fetchProcesses(); }, []);

  const kill = async (pid) => {
    await fetch('/api/processes/kill', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pid }),
    });
    fetchProcesses();
  };

  const total = processes.length;
  const highCpu = processes.filter(p => (p.cpu || 0) > 50).length;

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 bg-bg-elevated px-3 py-1.5 rounded-lg border border-border">
          <Cpu size={14} className="text-brand" />
          <span className="text-sm text-text">{total} processes</span>
        </div>
        {highCpu > 0 && (
          <div className="flex items-center gap-2 bg-red-500/10 px-3 py-1.5 rounded-lg border border-red-500/20">
            <span className="text-sm text-red-400">{highCpu} high CPU</span>
          </div>
        )}
        <button onClick={fetchProcesses} disabled={loading}
          className="ml-auto p-1.5 rounded-lg bg-bg-elevated hover:bg-border text-text-muted transition-colors disabled:opacity-40">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      <div className="bg-bg-elevated rounded-xl border border-border overflow-hidden">
        <div className="grid grid-cols-[1fr_80px_60px_60px_40px] gap-2 px-4 py-2 text-xs font-medium text-text-muted border-b border-border">
          <span>Name</span><span className="text-right">PID</span><span className="text-right">CPU%</span><span className="text-right">RAM%</span><span></span>
        </div>
        <div className="max-h-64 overflow-y-auto">
          {loading ? (
            <div className="flex items-center justify-center py-8"><div className="w-5 h-5 border-2 border-brand border-t-transparent rounded-full animate-spin" /></div>
          ) : processes.length === 0 ? (
            <p className="text-center text-text-muted text-sm py-8">No processes found</p>
          ) : processes.map((p, i) => (
            <div key={i} className="grid grid-cols-[1fr_80px_60px_60px_40px] gap-2 px-4 py-2 text-sm border-b border-border/50 last:border-0 hover:bg-bg-card/50">
              <span className="text-text truncate">{p.name || p.command || '-'}</span>
              <span className="text-text-muted text-right font-mono">{p.pid || '-'}</span>
              <span className={`text-right font-mono ${(p.cpu || 0) > 50 ? 'text-red-400' : 'text-text-muted'}`}>{p.cpu || 0}</span>
              <span className="text-text-muted text-right font-mono">{p.ram || 0}</span>
              <button onClick={() => kill(p.pid)} className="text-red-400 hover:text-red-300 transition-colors">
                <XCircle size={14} />
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
