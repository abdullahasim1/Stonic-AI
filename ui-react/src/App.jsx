import { useState, useEffect } from 'react'
import Header from './components/layout/Header'
import Sidebar from './components/layout/Sidebar'
import StatusBar from './components/layout/StatusBar'
import ChatPanel from './components/chat/ChatPanel'
import AgentTown from './components/agents/AgentTown'
import VoiceCore from './components/voice/VoiceCore'
import GlobeMonitor from './components/globe/GlobeMonitor'
import MediaLink from './components/media/MediaLink'
import PhoneControl from './components/phone/PhoneControl'
import CameraVision from './components/camera/CameraVision'
import CommandPalette from './components/common/CommandPalette'
import SuperFeatures from './components/common/SuperFeatures'
import Modal from './components/modals/Modal'
import CommsModal from './components/modals/CommsModal'
import AnalyticsModal from './components/modals/AnalyticsModal'
import ReportsModal from './components/modals/ReportsModal'
import ProcessModal from './components/modals/ProcessModal'
import MemoryModal from './components/modals/MemoryModal'
import SkillsModal from './components/modals/SkillsModal'
import SoulModal from './components/modals/SoulModal'
import SettingsModal from './components/modals/SettingsModal'
import WhiteboardModal from './components/modals/WhiteboardModal'
import { useSystemStore } from './store/systemStore'
import { MessageSquare, Radio, Bot, Globe, Layers } from 'lucide-react'

const LAYOUTS = {
  panorama: { left: '26%', center: '48%', right: '26%' },
  companion: { left: '16%', center: '52%', right: '32%' },
  agents: { left: '14%', center: '60%', right: '26%' },
  tactical: { left: '44%', center: '28%', right: '28%' },
}

const MOBILE_TABS = [
  { id: 'chat', label: 'Chat', icon: MessageSquare },
  { id: 'voice', label: 'Voice', icon: Radio },
  { id: 'agents', label: 'Agents', icon: Bot },
  { id: 'globe', label: 'Intel', icon: Globe },
  { id: 'more', label: 'More', icon: Layers },
]

function useIsMobile() {
  const [mobile, setMobile] = useState(() => window.innerWidth < 768)
  useEffect(() => {
    const check = () => setMobile(window.innerWidth < 768)
    window.addEventListener('resize', check)
    return () => window.removeEventListener('resize', check)
  }, [])
  return mobile
}

export default function App() {
  const [layout, setLayout] = useState('panorama')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [activeModal, setActiveModal] = useState(null)
  const [mobileTab, setMobileTab] = useState('chat')
  const isMobile = useIsMobile()
  const cols = LAYOUTS[layout]

  useEffect(() => {
    const handler = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault()
        setPaletteOpen((v) => !v)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [])

  useEffect(() => {
    let reconnectTimer
    const connect = () => {
      const id = crypto.randomUUID().slice(0, 8)
      const ws = new WebSocket(`ws://${location.host}/ws/${id}`)
      ws.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data)
          const store = useSystemStore.getState()

          switch (data.type) {
            case 'init': {
              const m = data.status?.metrics || {}
              store.setMetrics({
                cpu: Math.round(m.cpu_usage || 0),
                ram: Math.round(m.ram_usage || 0),
                phoneConnected: m.phone_connected ?? false,
                activeAgent: m.active_agent || 'STONIC',
                uptime: data.status?.uptime ? formatUptime(data.status.uptime) : store.uptime,
              })
              if (data.circuits) store.setCircuits(data.circuits)
              if (data.headlines) store.setHeadlines(data.headlines)
              break
            }
            case 'agent_status': {
              const m = data.agent?.metrics || data.status?.metrics || {}
              store.setMetrics({
                cpu: Math.round(m.cpu_usage || 0),
                ram: Math.round(m.ram_usage || 0),
                phoneConnected: m.phone_connected ?? false,
                activeAgent: m.active_agent || 'STONIC',
                uptime: data.agent?.uptime ? formatUptime(data.agent.uptime) : store.uptime,
              })
              break
            }
            case 'command_response': {
              if (data.response) {
                store.addMessage({ role: 'assistant', text: data.response, agent: data.agent || 'STONIC' })
              }
              store.setTyping(false)
              if (data.emotion) store.setEmotion(data.emotion)
              if (data.execution) store.setExecution(data.execution)
              break
            }
            case 'chat_message': {
              const isUser = data.role === 'user'
              store.addMessage({ role: isUser ? 'user' : 'assistant', text: data.message, agent: data.agent })
              store.setTyping(false)
              break
            }
            case 'stream_start': {
              store.setTyping(true)
              store.setStreamAgent(data.agent || 'STONIC')
              break
            }
            case 'stream_token': {
              if (data.delta) store.appendToStream(data.delta)
              break
            }
            case 'emotion': {
              if (data.emotion) store.setEmotion(data.emotion)
              break
            }
            case 'agent_delegation': {
              store.addMessage({
                role: 'assistant',
                text: `Delegated to ${data.agent}: ${data.task}`,
                agent: data.orchestrator || 'STONIC',
              })
              break
            }
            case 'proactive_alert':
            case 'companion_care': {
              store.addMessage({ role: 'assistant', text: data.message, agent: data.agent || 'STONIC' })
              break
            }
            case 'circuits_updated': {
              if (data.circuits) store.setCircuits(data.circuits)
              break
            }
            case 'assistant_speaking': {
              store.setSpeaking(true, data.agent, data.emotion)
              break
            }
            case 'audio_stream_start': {
              store.setSpeaking(true, data.agent)
              break
            }
            case 'audio_stream_end': {
              store.setSpeaking(false)
              break
            }
            case 'pong': break
            case 'whiteboard_draw': {
              store.addWhiteboardDraw(data.data)
              break
            }
          }
        } catch {}
      }
      ws.onclose = () => {
        clearInterval(ws._pingInterval)
        reconnectTimer = setTimeout(connect, 3000)
      }
      ws.onerror = () => ws.close()
      ws._pingInterval = setInterval(() => {
        if (ws.readyState === 1) ws.send(JSON.stringify({ type: 'ping' }))
      }, 30000)
      window._ws = ws
    }
    connect()
    return () => {
      clearTimeout(reconnectTimer)
      window._ws?.close()
    }
  }, [])

  const openModal = (name) => setActiveModal(name)
  const closeModal = () => setActiveModal(null)

  // ── MOBILE LAYOUT ──
  if (isMobile) {
    return (
      <div className="h-screen flex flex-col holo-bg overflow-hidden safe-area-inset relative">
        <Header layout={layout} onLayoutChange={setLayout} onToggleSidebar={() => setSidebarOpen(!sidebarOpen)} />
        <StatusBar />

        <main className="flex-1 overflow-y-auto p-2.5 min-h-0">
          {mobileTab === 'chat' && <ChatPanel />}
          {mobileTab === 'voice' && (
            <div className="space-y-2.5">
              <VoiceCore />
              <MediaLink />
            </div>
          )}
          {mobileTab === 'agents' && (
            <div className="space-y-2.5">
              <AgentTown />
              <PhoneControl />
              <CameraVision />
            </div>
          )}
          {mobileTab === 'globe' && (
            <div className="space-y-2.5">
              <GlobeMonitor />
            </div>
          )}
          {mobileTab === 'more' && (
            <div className="space-y-2.5">
              <SuperFeatures onOpenModal={openModal} />
            </div>
          )}
        </main>

        {/* Bottom Tab Bar */}
        <nav className="flex items-center border-t border-border glass shrink-0 relative z-10">
          {MOBILE_TABS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setMobileTab(id)}
              className={`flex-1 flex flex-col items-center gap-0.5 py-2 text-[10px] font-semibold transition-all duration-300 ${
                mobileTab === id ? 'text-brand' : 'text-text-muted'
              }`}
            >
              <Icon size={17} className={`transition-all duration-300 ${mobileTab === id ? 'scale-110' : ''}`} />
              {label}
            </button>
          ))}
        </nav>

        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} onOpenModal={openModal} />
        <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

        <Modal isOpen={activeModal === 'comms'} onClose={closeModal} title="Communications" size="lg"><CommsModal /></Modal>
        <Modal isOpen={activeModal === 'analytics'} onClose={closeModal} title="Analytics" size="lg"><AnalyticsModal /></Modal>
        <Modal isOpen={activeModal === 'reports'} onClose={closeModal} title="Reports" size="md"><ReportsModal /></Modal>
        <Modal isOpen={activeModal === 'processes'} onClose={closeModal} title="Process Manager" size="lg"><ProcessModal /></Modal>
        <Modal isOpen={activeModal === 'memory'} onClose={closeModal} title="Memory Chamber" size="lg"><MemoryModal /></Modal>
        <Modal isOpen={activeModal === 'skills'} onClose={closeModal} title="Skills Circuit" size="lg"><SkillsModal /></Modal>
        <Modal isOpen={activeModal === 'soul'} onClose={closeModal} title="Soul Circuit" size="md"><SoulModal /></Modal>
        <Modal isOpen={activeModal === 'settings'} onClose={closeModal} title="Settings" size="md"><SettingsModal /></Modal>
        <Modal isOpen={activeModal === 'whiteboard'} onClose={closeModal} title="Whiteboard" size="xl"><WhiteboardModal /></Modal>
        <Modal isOpen={activeModal === 'phone'} onClose={closeModal} title="Phone Control" size="lg"><PhoneControl /></Modal>
        <Modal isOpen={activeModal === 'camera'} onClose={closeModal} title="Camera & Vision" size="lg"><CameraVision /></Modal>
      </div>
    )
  }

  // ── DESKTOP LAYOUT ──
  return (
    <div className="h-screen flex flex-col holo-bg overflow-hidden relative">
      {/* Ambient glow */}
      <div className="absolute inset-0 pointer-events-none z-0">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-brand/5 rounded-full blur-3xl" />
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-accent-purple/5 rounded-full blur-3xl" />
      </div>

      <Header layout={layout} onLayoutChange={setLayout} onToggleSidebar={() => setSidebarOpen(!sidebarOpen)} />
      <StatusBar />

      <main
        className="flex-1 grid gap-2.5 p-2.5 min-h-0 relative z-10"
        style={{
          gridTemplateColumns: `${cols.left} ${cols.center} ${cols.right}`,
          perspective: '1200px',
          transformStyle: 'preserve-3d',
        }}
      >
        <div
          className="flex flex-col gap-2.5 min-h-0 overflow-y-auto"
          style={{ transform: 'translateZ(10px)' }}
        >
          <MediaLink />
          <GlobeMonitor />
          <SuperFeatures onOpenModal={openModal} />
        </div>
        <div
          className="flex flex-col gap-2.5 min-h-0 overflow-hidden"
          style={{ transform: 'translateZ(20px)' }}
        >
          <VoiceCore />
          <AgentTown />
        </div>
        <div
          className="flex flex-col gap-2.5 min-h-0 overflow-hidden"
          style={{ transform: 'translateZ(5px)' }}
        >
          <ChatPanel />
        </div>
      </main>

      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} onOpenModal={openModal} />
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

      <Modal isOpen={activeModal === 'comms'} onClose={closeModal} title="Communications" size="lg"><CommsModal /></Modal>
      <Modal isOpen={activeModal === 'analytics'} onClose={closeModal} title="Analytics" size="lg"><AnalyticsModal /></Modal>
      <Modal isOpen={activeModal === 'reports'} onClose={closeModal} title="Reports" size="md"><ReportsModal /></Modal>
      <Modal isOpen={activeModal === 'processes'} onClose={closeModal} title="Process Manager" size="lg"><ProcessModal /></Modal>
      <Modal isOpen={activeModal === 'memory'} onClose={closeModal} title="Memory Chamber" size="lg"><MemoryModal /></Modal>
      <Modal isOpen={activeModal === 'skills'} onClose={closeModal} title="Skills Circuit" size="lg"><SkillsModal /></Modal>
      <Modal isOpen={activeModal === 'soul'} onClose={closeModal} title="Soul Circuit" size="md"><SoulModal /></Modal>
      <Modal isOpen={activeModal === 'settings'} onClose={closeModal} title="Settings" size="md"><SettingsModal /></Modal>
      <Modal isOpen={activeModal === 'whiteboard'} onClose={closeModal} title="Whiteboard" size="xl"><WhiteboardModal /></Modal>
      <Modal isOpen={activeModal === 'phone'} onClose={closeModal} title="Phone Control" size="lg"><PhoneControl /></Modal>
      <Modal isOpen={activeModal === 'camera'} onClose={closeModal} title="Camera & Vision" size="lg"><CameraVision /></Modal>
    </div>
  )
}

function formatUptime(sec) {
  const s = Math.floor(sec)
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const secR = s % 60
  if (h > 0) return `${h}h ${m}m`
  if (m > 0) return `${m}m ${secR}s`
  return `${secR}s`
}
