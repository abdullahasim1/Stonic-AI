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
    <div className="space-y-4">
      <div className="flex gap-1 bg-bg-elevated rounded-lg p-1">
        {['camera', 'screen'].map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-md text-sm font-medium transition-colors ${
              tab === t ? 'bg-brand text-white' : 'text-text-muted hover:text-text'
            }`}>
            {t === 'camera' ? <Camera size={16} /> : <Monitor size={16} />}
            {t === 'camera' ? 'Camera' : 'Screen'}
          </button>
        ))}
      </div>

      {tab === 'camera' ? (
        <div className="space-y-3">
          <div className="relative aspect-video bg-black rounded-xl overflow-hidden">
            <video ref={videoRef} autoPlay playsInline muted className="w-full h-full object-cover" />
            {!cameraActive && (
              <div className="absolute inset-0 flex items-center justify-center">
                <button onClick={startCamera} className="px-4 py-2 bg-brand rounded-lg text-sm font-medium hover:bg-brand/80 transition-colors">
                  Start Camera
                </button>
              </div>
            )}
            {cameraActive && faceCount > 0 && (
              <div className="absolute top-2 right-2 flex items-center gap-1.5 bg-black/60 px-2 py-1 rounded-full text-xs text-green-400">
                <Scan size={12} /> {faceCount} face{faceCount !== 1 ? 's' : ''}
              </div>
            )}
          </div>
          <div className="flex gap-2">
            <button onClick={cameraActive ? stopCamera : startCamera}
              className={`flex-1 py-2 rounded-lg text-sm font-medium transition-colors ${cameraActive ? 'bg-red-600 hover:bg-red-700 text-white' : 'bg-brand hover:bg-brand/80 text-white'}`}>
              {cameraActive ? 'Stop Camera' : 'Start Camera'}
            </button>
            <button onClick={capturePhoto} disabled={!cameraActive}
              className="flex-1 py-2 bg-bg-elevated hover:bg-border rounded-lg text-sm font-medium text-text transition-colors disabled:opacity-40">
              <Aperture size={16} className="inline mr-1" /> Capture
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="aspect-video bg-black rounded-xl overflow-hidden flex items-center justify-center">
            {screenCapture ? (
              <img src={screenCapture} alt="screen" className="w-full h-full object-contain" />
            ) : (
              <Monitor size={48} className="text-text-muted" />
            )}
          </div>
          <div className="flex gap-2">
            <button onClick={captureScreen} disabled={loading}
              className="flex-1 py-2 bg-brand hover:bg-brand/80 rounded-lg text-sm font-medium text-white disabled:opacity-40">
              {loading ? 'Capturing...' : 'Capture Screen'}
            </button>
            <button onClick={analyzeScreen} disabled={!screenCapture || loading}
              className="flex-1 py-2 bg-bg-elevated hover:bg-border rounded-lg text-sm font-medium text-text transition-colors disabled:opacity-40">
              Analyze
            </button>
          </div>
        </div>
      )}

      {lastCapture && (
        <div className="border-t border-border pt-3">
          <p className="text-xs text-text-muted mb-2 flex items-center gap-1"><Image size={12} /> Last Capture</p>
          <img src={lastCapture} alt="last capture" className="w-full h-32 object-cover rounded-lg" />
        </div>
      )}
    </div>
  );
}
