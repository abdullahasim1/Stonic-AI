import { useState } from 'react';
import { HeartPulse, BarChart3, Shield, Download } from 'lucide-react';

const reportTypes = [
  { id: 'system_health', label: 'System Health', icon: HeartPulse },
  { id: 'agent_performance', label: 'Agent Performance', icon: BarChart3 },
  { id: 'security_audit', label: 'Security Audit', icon: Shield },
];

export default function ReportsModal() {
  const [selected, setSelected] = useState('system_health');
  const [report, setReport] = useState('');
  const [loading, setLoading] = useState(false);

  const generate = async () => {
    setLoading(true);
    setReport('');
    try {
      const r = await fetch(`/api/reports/${selected}`);
      const d = await r.json();
      setReport(d.report || d.content || JSON.stringify(d, null, 2));
    } catch {
      setReport('Failed to generate report.');
    }
    setLoading(false);
  };

  const download = () => {
    const blob = new Blob([report], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selected}_report.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <div className="flex gap-2">
        {reportTypes.map(r => (
          <button key={r.id} onClick={() => setSelected(r.id)}
            className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-medium transition-colors border ${
              selected === r.id ? 'bg-brand/20 border-brand text-brand' : 'bg-bg-elevated border-border text-text-muted hover:text-text'
            }`}>
            <r.icon size={16} /> {r.label}
          </button>
        ))}
      </div>

      <button onClick={generate} disabled={loading}
        className="w-full py-2.5 bg-brand hover:bg-brand/80 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-40">
        {loading ? 'Generating...' : 'Generate Report'}
      </button>

      {report && (
        <div className="space-y-3">
          <div className="bg-bg-elevated rounded-xl p-4 border border-border max-h-64 overflow-y-auto">
            <pre className="text-sm text-text whitespace-pre-wrap font-mono">{report}</pre>
          </div>
          <button onClick={download}
            className="w-full py-2 bg-bg-elevated hover:bg-border rounded-lg text-sm font-medium text-text transition-colors flex items-center justify-center gap-2">
            <Download size={14} /> Download as Text
          </button>
        </div>
      )}
    </div>
  );
}
