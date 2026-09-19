import { useState, useEffect } from 'react';
import { Activity, CheckCircle, Clock, HeartPulse } from 'lucide-react';

export default function AnalyticsModal() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch('/api/analytics')
      .then(r => r.json())
      .then(d => { setData(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const stats = data ? [
    { label: 'Total Commands', value: data.total_commands || 0, icon: Activity, color: 'text-brand' },
    { label: 'Success Rate', value: `${data.success_rate || 0}%`, icon: CheckCircle, color: 'text-green-400' },
    { label: 'Avg Latency', value: `${data.avg_latency || 0}ms`, icon: Clock, color: 'text-yellow-400' },
    { label: 'Health Score', value: `${data.health_score || 0}/100`, icon: HeartPulse, color: 'text-red-400' },
  ] : [];

  const agents = data?.agent_distribution || {};
  const maxCount = Math.max(...Object.values(agents), 1);
  const tasks = data?.recent_tasks || [];

  return (
    loading ? (
      <div className="flex items-center justify-center py-12">
        <div className="w-6 h-6 border-2 border-brand border-t-transparent rounded-full animate-spin" />
      </div>
    ) : (
      <div className="space-y-6">
        <div className="grid grid-cols-2 gap-3">
          {stats.map(s => (
            <div key={s.label} className="bg-bg-elevated rounded-xl p-4 border border-border">
              <div className="flex items-center gap-2 mb-2">
                <s.icon size={16} className={s.color} />
                <span className="text-xs text-text-muted">{s.label}</span>
              </div>
              <p className="text-2xl font-bold text-text">{s.value}</p>
            </div>
          ))}
        </div>

        {Object.keys(agents).length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-text mb-3">Agent Distribution</h3>
            <div className="space-y-2">
              {Object.entries(agents).map(([name, count]) => (
                <div key={name} className="flex items-center gap-3">
                  <span className="text-xs text-text-muted w-24 truncate">{name}</span>
                  <div className="flex-1 h-2 bg-bg-elevated rounded-full overflow-hidden">
                    <div className="h-full bg-brand rounded-full" style={{ width: `${(count / maxCount) * 100}%` }} />
                  </div>
                  <span className="text-xs text-text-muted w-8 text-right">{count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {tasks.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-text mb-3">Recent Tasks</h3>
            <div className="space-y-1 max-h-48 overflow-y-auto">
              {tasks.map((t, i) => (
                <div key={i} className="flex items-center gap-3 px-3 py-2 rounded-lg bg-bg-elevated text-sm">
                  <CheckCircle size={14} className={t.success ? 'text-green-400' : 'text-red-400'} />
                  <span className="text-text flex-1 truncate">{t.command || t.action}</span>
                  <span className="text-xs text-text-muted">{t.latency || '-'}ms</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    )
  );
}
