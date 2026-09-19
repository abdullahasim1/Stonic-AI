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
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center">
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <div className={`relative w-full ${sizes[size]} mx-0 sm:mx-4 bg-bg-card border border-border rounded-t-2xl sm:rounded-2xl shadow-2xl overflow-hidden max-h-[90vh] sm:max-h-[80vh] flex flex-col`}>
        <div className="flex items-center justify-between px-4 sm:px-6 py-3 sm:py-4 border-b border-border shrink-0">
          <h2 className="text-base sm:text-lg font-semibold text-text">{title}</h2>
          <button onClick={onClose} className="p-1 rounded-lg hover:bg-bg-elevated text-text-muted hover:text-text transition-colors">
            <X size={18} />
          </button>
        </div>
        <div className="p-4 sm:p-6 overflow-y-auto min-h-0 flex-1">{children}</div>
      </div>
    </div>
  )
}
