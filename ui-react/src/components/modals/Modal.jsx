import { X } from 'lucide-react'

const sizes = {
  sm: 'max-w-sm',
  md: 'max-w-md',
  lg: 'max-w-lg',
  xl: 'max-w-xl',
}

export default function Modal({ isOpen, onClose, title, children, size = 'md' }) {
  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center animate-fade-in">
      <div className="absolute inset-0 bg-black/70 backdrop-blur-md" onClick={onClose} />
      <div className={`relative w-full ${sizes[size]} mx-0 sm:mx-4 glass-strong rounded-t-2xl sm:rounded-2xl shadow-2xl shadow-brand/5 overflow-hidden max-h-[90vh] sm:max-h-[80vh] flex flex-col animate-slide-up`}>
        <div className="absolute inset-0 scanlines pointer-events-none" />
        <div className="flex items-center justify-between px-4 sm:px-6 py-3 sm:py-4 border-b border-border shrink-0 relative z-10">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-brand animate-pulse" />
            <h2 className="text-sm sm:text-base font-semibold tracking-wide">{title}</h2>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-accent-red/10 text-text-muted hover:text-accent-red transition-all">
            <X size={16} />
          </button>
        </div>
        <div className="p-4 sm:p-6 overflow-y-auto min-h-0 flex-1 relative z-10">{children}</div>
      </div>
    </div>
  )
}
