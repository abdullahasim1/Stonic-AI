import { useState } from 'react';
import { MessageCircle, Mail, Smartphone, Aperture, Users, Send } from 'lucide-react';

const platformTabs = [
  { id: 'whatsapp', label: 'WhatsApp', icon: MessageCircle },
  { id: 'sms', label: 'SMS', icon: Smartphone },
  { id: 'email', label: 'Email', icon: Mail },
  { id: 'instagram', label: 'Instagram', icon: Aperture },
  { id: 'facebook', label: 'Facebook', icon: Users },
];

export default function CommsModal() {
  const [platform, setPlatform] = useState('whatsapp');
  const [contact, setContact] = useState('');
  const [message, setMessage] = useState('');
  const [emailTo, setEmailTo] = useState('');
  const [emailSubject, setEmailSubject] = useState('');
  const [emailBody, setEmailBody] = useState('');
  const [smsMessages] = useState([
    { from: 'Mom', text: 'Call me when you can', time: '10:30 AM' },
    { from: 'Bank', text: 'Your OTP is 4829', time: '9:15 AM' },
  ]);
  const [sending, setSending] = useState(false);

  const sendWhatsApp = async () => {
    if (!contact || !message) return;
    setSending(true);
    try {
      await fetch('/api/whatsapp/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contact, message }),
      });
      setMessage('');
    } catch {}
    setSending(false);
  };

  const sendSMS = async () => {
    if (!contact || !message) return;
    setSending(true);
    try {
      await fetch('/api/sms/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contact, message }),
      });
      setMessage('');
    } catch {}
    setSending(false);
  };

  const sendEmail = async () => {
    setSending(true);
    try {
      await fetch('/api/email/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ to: emailTo, subject: emailSubject, body: emailBody }),
      });
      setEmailTo('');
      setEmailSubject('');
      setEmailBody('');
    } catch {}
    setSending(false);
  };

  return (
    <div>
      <div className="flex gap-1 bg-bg-elevated rounded-lg p-1 mb-4 overflow-x-auto">
        {platformTabs.map(p => (
          <button key={p.id} onClick={() => setPlatform(p.id)}
            className={`flex items-center gap-1.5 px-3 py-2 rounded-md text-xs font-medium whitespace-nowrap transition-colors ${
              platform === p.id ? 'bg-brand text-white' : 'text-text-muted hover:text-text'
            }`}>
            <p.icon size={14} /> {p.label}
          </button>
        ))}
      </div>

      {platform === 'whatsapp' && (
        <div className="space-y-3">
          <input value={contact} onChange={e => setContact(e.target.value)} placeholder="Contact name or number"
            className="w-full px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
          <textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Type a message..." rows={3}
            className="w-full px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand resize-none" />
          <button onClick={sendWhatsApp} disabled={sending || !contact || !message}
            className="w-full py-2 bg-green-600 hover:bg-green-700 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-40 flex items-center justify-center gap-2">
            <Send size={14} /> {sending ? 'Sending...' : 'Send WhatsApp'}
          </button>
        </div>
      )}

      {platform === 'sms' && (
        <div className="space-y-3">
          <div className="space-y-2 max-h-48 overflow-y-auto">
            {smsMessages.map((m, i) => (
              <div key={i} className="flex items-start gap-3 p-2 rounded-lg bg-bg-elevated">
                <div className="w-8 h-8 rounded-full bg-brand/20 flex items-center justify-center text-brand text-xs font-bold">{m.from[0]}</div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-baseline gap-2"><span className="text-sm font-medium text-text">{m.from}</span><span className="text-xs text-text-muted">{m.time}</span></div>
                  <p className="text-sm text-text-muted">{m.text}</p>
                </div>
              </div>
            ))}
          </div>
          <input value={contact} onChange={e => setContact(e.target.value)} placeholder="To..."
            className="w-full px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
          <textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Message..." rows={2}
            className="w-full px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand resize-none" />
          <button onClick={sendSMS} disabled={sending || !contact || !message}
            className="w-full py-2 bg-brand hover:bg-brand/80 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-40 flex items-center justify-center gap-2">
            <Send size={14} /> {sending ? 'Sending...' : 'Send SMS'}
          </button>
        </div>
      )}

      {platform === 'email' && (
        <div className="space-y-3">
          <input value={emailTo} onChange={e => setEmailTo(e.target.value)} placeholder="To"
            className="w-full px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
          <input value={emailSubject} onChange={e => setEmailSubject(e.target.value)} placeholder="Subject"
            className="w-full px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand" />
          <textarea value={emailBody} onChange={e => setEmailBody(e.target.value)} placeholder="Body..." rows={5}
            className="w-full px-3 py-2 bg-bg-elevated border border-border rounded-lg text-sm text-text placeholder-text-muted outline-none focus:border-brand resize-none" />
          <button onClick={sendEmail} disabled={sending || !emailTo}
            className="w-full py-2 bg-brand hover:bg-brand/80 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-40 flex items-center justify-center gap-2">
            <Send size={14} /> {sending ? 'Sending...' : 'Send Email'}
          </button>
        </div>
      )}

      {(platform === 'instagram' || platform === 'facebook') && (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <div className="w-16 h-16 rounded-2xl bg-bg-elevated flex items-center justify-center mb-4">
            {platform === 'instagram' ? <Aperture size={28} className="text-pink-400" /> : <Users size={28} className="text-blue-400" />}
          </div>
          <p className="text-sm text-text-muted mb-1">{platform === 'instagram' ? 'Instagram' : 'Facebook'} integration</p>
          <p className="text-xs text-text-muted/60">Coming soon</p>
        </div>
      )}
    </div>
  );
}
