import { useState, useRef, useEffect } from 'react';
import { Camera, Monitor, Aperture, Scan, Image } from 'lucide-react';

export default function CameraVision() {
  const [tab, setTab] = useState('camera');
  const [cameraActive, setCameraActive] = useState(false);
  const [screenCapture, setScreenCapture] = useState(null);
  const [lastCapture, setLastCapture] = useState(null);
  const [faceCount, setFaceCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
      setCameraActive(true);
    } catch {}
  };

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach(t => t.stop());
    setCameraActive(false);
  };

  useEffect(() => () => stopCamera(), []);

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;
    canvas.getContext('2d').drawImage(videoRef.current, 0, 0);
    setLastCapture(canvas.toDataURL('image/png'));
    fetch('/api/camera/capture').then(r => r.json()).then(d => setFaceCount(d.faces || 0));
  };

  const captureScreen = async () => {
    setLoading(true);
    try {
      const r = await fetch('/api/screen/capture');
      const d = await r.json();
      setScreenCapture(d.image);
      setLastCapture(d.image);
    } catch {}
    setLoading(false);
  };

  const analyzeScreen = async () => {
    setLoading(true);
    try {
      const r = await fetch('/api/screen/analyze');
      const d = await r.json();
      alert(d.analysis || 'Analysis complete');
    } catch {}
    setLoading(false);
  };

  return (
    <div className="space-y-3 animate-fade-in">
      {/* Tabs */}
      <div className="flex gap-1 glass rounded-xl p-1">
        {['camera', 'screen'].map(t => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-[11px] font-semibold transition-all duration-300 ${
              tab === t ? 'bg-brand/20 text-brand border border-brand/30' : 'text-text-muted hover:text-text hover:bg-white/5'
            }`}
          >
            {t === 'camera' ? <Camera size={13} /> : <Monitor size={13} />}
            {t === 'camera' ? 'Camera' : 'Screen'}
          </button>
        ))}
      </div>

      {tab === 'camera' ? (
        <div className="space-y-3">
          <div className="relative aspect-video glass rounded-xl overflow-hidden">
            <video ref={videoRef} autoPlay playsInline muted className="w-full h-full object-cover" />
            {!cameraActive && (
              <div className="absolute inset-0 flex items-center justify-center">
                <button onClick={startCamera} className="px-4 py-2 glass rounded-xl text-sm font-medium hover:bg-brand/20 border border-brand/30 transition-all">
                  Start Camera
                </button>
              </div>
            )}
            {cameraActive && faceCount > 0 && (
              <div className="absolute top-2 right-2 flex items-center gap-1.5 glass rounded-full px-2 py-1 text-[11px] text-accent-green border border-accent-green/30">
                <Scan size={11} /> {faceCount} face{faceCount !== 1 ? 's' : ''}
              </div>
            )}
          </div>
          <div className="flex gap-2">
            <button onClick={cameraActive ? stopCamera : startCamera}
              className={`flex-1 py-2 rounded-xl text-[11px] font-semibold transition-all ${
                cameraActive
                  ? 'bg-accent-red/20 border border-accent-red/30 text-accent-red'
                  : 'glass hover:bg-brand/20 border border-brand/30 text-brand'
              }`}>
              {cameraActive ? 'Stop Camera' : 'Start Camera'}
            </button>
            <button onClick={capturePhoto} disabled={!cameraActive}
              className="flex-1 py-2 glass rounded-xl text-[11px] font-semibold hover:bg-white/5 border border-border text-text transition-all disabled:opacity-30">
              <Aperture size={13} className="inline mr-1" /> Capture
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="aspect-video glass rounded-xl overflow-hidden flex items-center justify-center">
            {screenCapture ? (
              <img src={screenCapture} alt="screen" className="w-full h-full object-contain" />
            ) : (
              <Monitor size={36} className="text-text-muted" />
            )}
          </div>
          <div className="flex gap-2">
            <button onClick={captureScreen} disabled={loading}
              className="flex-1 py-2 glass rounded-xl text-[11px] font-semibold hover:bg-brand/20 border border-brand/30 text-brand disabled:opacity-30">
              {loading ? 'Capturing...' : 'Capture Screen'}
            </button>
            <button onClick={analyzeScreen} disabled={!screenCapture || loading}
              className="flex-1 py-2 glass rounded-xl text-[11px] font-semibold hover:bg-white/5 border border-border text-text transition-all disabled:opacity-30">
              Analyze
            </button>
          </div>
        </div>
      )}

      {lastCapture && (
        <div className="border-t border-border pt-3">
          <p className="text-[11px] font-semibold tracking-wide text-text-muted mb-2 flex items-center gap-1"><Image size={11} /> LAST CAPTURE</p>
          <img src={lastCapture} alt="last capture" className="w-full h-32 object-cover rounded-xl" />
        </div>
      )}
    </div>
  );
}
