import { useState, useRef, useEffect, useCallback } from 'react';
import { Eraser, Trash2 } from 'lucide-react';

const colors = ['#fafafa', '#6366f1', '#22c55e', '#eab308', '#ef4444', '#ec4899', '#06b6d4'];

export default function WhiteboardModal() {
  const canvasRef = useRef(null);
  const [drawing, setDrawing] = useState(false);
  const [color, setColor] = useState('#fafafa');
  const [brushSize, setBrushSize] = useState(2);

  const getPos = useCallback((e) => {
    const rect = canvasRef.current.getBoundingClientRect();
    const clientX = e.touches ? e.touches[0].clientX : e.clientX;
    const clientY = e.touches ? e.touches[0].clientY : e.clientY;
    return { x: clientX - rect.left, y: clientY - rect.top };
  }, []);

  const startDraw = useCallback((e) => {
    setDrawing(true);
    const ctx = canvasRef.current.getContext('2d');
    const pos = getPos(e);
    ctx.beginPath();
    ctx.moveTo(pos.x, pos.y);
  }, [getPos]);

  const draw = useCallback((e) => {
    if (!drawing) return;
    e.preventDefault();
    const ctx = canvasRef.current.getContext('2d');
    const pos = getPos(e);
    ctx.strokeStyle = color;
    ctx.lineWidth = brushSize;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.lineTo(pos.x, pos.y);
    ctx.stroke();
  }, [drawing, color, brushSize, getPos]);

  const stopDraw = useCallback(() => setDrawing(false), []);

  const clearCanvas = () => {
    const ctx = canvasRef.current.getContext('2d');
    ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
  };

  useEffect(() => {
    if (canvasRef.current) {
      canvasRef.current.width = canvasRef.current.offsetWidth;
      canvasRef.current.height = canvasRef.current.offsetHeight;
    }
  }, []);

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-3 flex-wrap">
        <div className="flex gap-1.5">
          {colors.map(c => (
            <button key={c} onClick={() => setColor(c)}
              className={`w-6 h-6 rounded-full border-2 transition-transform hover:scale-110 ${color === c ? 'border-brand scale-110' : 'border-border'}`}
              style={{ backgroundColor: c }} />
          ))}
        </div>
        <div className="flex items-center gap-2 ml-2">
          <Eraser size={14} className="text-text-muted" />
          <input type="range" min="1" max="20" value={brushSize} onChange={e => setBrushSize(+e.target.value)}
            className="w-20 accent-brand" />
          <span className="text-xs text-text-muted w-6">{brushSize}</span>
        </div>
        <button onClick={clearCanvas} className="ml-auto p-1.5 rounded-lg bg-bg-elevated hover:bg-border text-red-400 transition-colors">
          <Trash2 size={14} />
        </button>
      </div>
      <canvas
        ref={canvasRef}
        onMouseDown={startDraw}
        onMouseMove={draw}
        onMouseUp={stopDraw}
        onMouseLeave={stopDraw}
        onTouchStart={startDraw}
        onTouchMove={draw}
        onTouchEnd={stopDraw}
        className="w-full h-80 bg-black rounded-xl border border-border cursor-crosshair touch-none"
      />
    </div>
  );
}
