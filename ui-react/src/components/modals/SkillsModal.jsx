import { useState } from 'react';
import { Terminal, Folder, Info, Camera, Monitor, Grid3x3, Cpu, Wifi, Smartphone, MessageCircle, Bell, MessageSquare, Lock } from 'lucide-react';

const skillsData = [
  { id: 'run_shell_command', name: 'Run Shell', icon: Terminal, desc: 'Execute shell commands' },
  { id: 'open_application', name: 'Open App', icon: Monitor, desc: 'Launch applications' },
  { id: 'list_directory', name: 'List Directory', icon: Folder, desc: 'Browse file system' },
  { id: 'get_system_info', name: 'System Info', icon: Info, desc: 'Get system details' },
  { id: 'capture_screen', name: 'Capture Screen', icon: Camera, desc: 'Screenshot capture' },
  { id: 'control_media', name: 'Media Control', icon: Monitor, desc: 'Play/pause media' },
  { id: 'organize_directory', name: 'Organize Dir', icon: Grid3x3, desc: 'Auto-organize files' },
  { id: 'list_top_processes', name: 'Top Processes', icon: Cpu, desc: 'View process list' },
  { id: 'check_connection', name: 'Check Network', icon: Wifi, desc: 'Test connectivity' },
  { id: 'connect_wireless', name: 'WiFi Connect', icon: Wifi, desc: 'Connect to WiFi' },
  { id: 'unlock_phone', name: 'Unlock Phone', icon: Lock, desc: 'Unlock device' },
  { id: 'send_whatsapp_message', name: 'WhatsApp', icon: MessageCircle, desc: 'Send messages' },
  { id: 'read_notifications', name: 'Notifications', icon: Bell, desc: 'Read notifications' },
  { id: 'read_sms', name: 'Read SMS', icon: MessageSquare, desc: 'Read text messages' },
];

export default function SkillsModal() {
  const [skills, setSkills] = useState(
    Object.fromEntries(skillsData.map(s => [s.id, true]))
  );

  const toggle = (id) => setSkills(prev => ({ ...prev, [id]: !prev[id] }));

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
      {skillsData.map(s => (
        <div key={s.id} className="bg-bg-elevated rounded-xl border border-border p-3 flex flex-col gap-2">
          <div className="flex items-center gap-2">
            <s.icon size={16} className="text-brand" />
            <span className="text-sm font-medium text-text truncate">{s.name}</span>
          </div>
          <p className="text-xs text-text-muted">{s.desc}</p>
          <button onClick={() => toggle(s.id)}
            className={`ml-auto w-9 h-5 rounded-full transition-colors relative ${skills[s.id] ? 'bg-brand' : 'bg-border'}`}>
            <span className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full transition-transform ${skills[s.id] ? 'translate-x-4' : ''}`} />
          </button>
        </div>
      ))}
    </div>
  );
}
