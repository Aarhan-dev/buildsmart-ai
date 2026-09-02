import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Camera, RestrictedZone } from '../../types';
import { 
  Play, Pause, RefreshCw, AlertTriangle, ShieldCheck, ShieldAlert, 
  Eye, Sliders, Camera as CameraIcon, Upload, CheckCircle2,
  HardHat, Radio, Video
} from 'lucide-react';
import api from '../../services/api';

interface CameraLiveMonitorProps {
  camera: Camera;
  onOpenZoneEditor?: (camera: Camera) => void;
}

export const CameraLiveMonitor: React.FC<CameraLiveMonitorProps> = ({ camera, onOpenZoneEditor }) => {
  const [isPlaying, setIsPlaying] = useState(true);
  const [detectionData, setDetectionData] = useState<any>(null);
  const [zones, setZones] = useState<RestrictedZone[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [activeInputMode, setActiveInputMode] = useState<'stream' | 'webcam' | 'upload'>('stream');
  
  // Webcam state
  const [webcamActive, setWebcamActive] = useState(false);
  const [webcamError, setWebcamError] = useState<string | null>(null);

  // Uploaded inspection image state
  const [uploadedImageSrc, setUploadedImageSrc] = useState<string | null>(null);

  const videoRef = useRef<HTMLVideoElement>(null);
  const webcamVideoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const captureCanvasRef = useRef<HTMLCanvasElement>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);

  const fetchZones = async () => {
    try {
      const res = await api.get(`/ai-monitoring/zones?camera_id=${camera.id}`);
      setZones(res.data);
    } catch (e) {
      console.warn('Could not fetch zones:', e);
    }
  };

  // 1. Backend Stream / Sample frame analysis
  const runDetection = useCallback(async (forced = false) => {
    try {
      setAnalyzing(true);
      const res = await api.post(`/ai-monitoring/process-stream/${camera.id}?force_violation=${forced}`);
      if (res.data) {
        setDetectionData(res.data);
      }
    } catch (e) {
      console.warn('Process stream detection fallback:', e);
    } finally {
      setAnalyzing(false);
    }
  }, [camera.id]);

  // 2. Webcam Setup & Live Frame Analysis
  const startWebcam = async () => {
    setWebcamError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }
      });
      mediaStreamRef.current = stream;
      if (webcamVideoRef.current) {
        webcamVideoRef.current.srcObject = stream;
        await webcamVideoRef.current.play();
      }
      setWebcamActive(true);
      setActiveInputMode('webcam');
    } catch (err: any) {
      console.error('Webcam error:', err);
      setWebcamError(err.message || 'Could not access webcam. Please verify browser permissions.');
    }
  };

  const stopWebcam = () => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach(t => t.stop());
      mediaStreamRef.current = null;
    }
    setWebcamActive(false);
    setActiveInputMode('stream');
  };

  // Analyze current webcam frame via AI API
  const analyzeWebcamFrame = useCallback(async () => {
    if (!webcamVideoRef.current || !webcamActive || analyzing) return;

    try {
      setAnalyzing(true);
      const video = webcamVideoRef.current;
      const captureCanvas = captureCanvasRef.current || document.createElement('canvas');
      captureCanvas.width = video.videoWidth || 640;
      captureCanvas.height = video.videoHeight || 480;
      const ctx = captureCanvas.getContext('2d');
      if (!ctx) return;

      ctx.drawImage(video, 0, 0, captureCanvas.width, captureCanvas.height);

      captureCanvas.toBlob(async (blob) => {
        if (!blob) return;
        const formData = new FormData();
        formData.append('image', blob, 'webcam_frame.jpg');

        try {
          const res = await api.post(`/ai-monitoring/analyze-image/${camera.id}`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
          });
          if (res.data) {
            setDetectionData(res.data);
          }
        } catch (apiErr) {
          console.warn('Webcam frame AI analysis fallback:', apiErr);
        } finally {
          setAnalyzing(false);
        }
      }, 'image/jpeg', 0.85);
    } catch (err) {
      console.error('Frame capture error:', err);
      setAnalyzing(false);
    }
  }, [camera.id, webcamActive, analyzing]);

  // 3. User Image Upload Analysis
  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      const previewUrl = URL.createObjectURL(file);
      setUploadedImageSrc(previewUrl);
      setActiveInputMode('upload');
      stopWebcam();

      try {
        setAnalyzing(true);
        const formData = new FormData();
        formData.append('image', file);

        const res = await api.post(`/ai-monitoring/analyze-image/${camera.id}`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        if (res.data) {
          setDetectionData(res.data);
        }
      } catch (err) {
        console.warn('Image analysis API error:', err);
      } finally {
        setAnalyzing(false);
      }
    }
  };

  useEffect(() => {
    fetchZones();
    runDetection(false);
  }, [fetchZones, runDetection]);

  // Periodic polling for stream mode
  useEffect(() => {
    let interval: any;
    if (isPlaying && activeInputMode === 'stream') {
      interval = setInterval(() => {
        runDetection(false);
      }, 5000);
    } else if (isPlaying && activeInputMode === 'webcam' && webcamActive) {
      interval = setInterval(() => {
        analyzeWebcamFrame();
      }, 4000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [isPlaying, activeInputMode, webcamActive, runDetection, analyzeWebcamFrame]);

  // Render bounding boxes & restricted zones on Canvas overlay
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 1. Draw Restricted Zones
    zones.forEach(zone => {
      try {
        const coords = typeof zone.polygon_coords === 'string' 
          ? JSON.parse(zone.polygon_coords) 
          : zone.polygon_coords;

        if (Array.isArray(coords) && coords.length >= 3) {
          ctx.beginPath();
          ctx.moveTo(coords[0][0] * canvas.width, coords[0][1] * canvas.height);
          for (let i = 1; i < coords.length; i++) {
            ctx.lineTo(coords[i][0] * canvas.width, coords[i][1] * canvas.height);
          }
          ctx.closePath();
          ctx.fillStyle = 'rgba(239, 68, 68, 0.22)';
          ctx.fill();
          ctx.lineWidth = 2;
          ctx.strokeStyle = '#ef4444';
          ctx.setLineDash([4, 4]);
          ctx.stroke();
          ctx.setLineDash([]);

          // Zone Tag
          ctx.fillStyle = 'rgba(239, 68, 68, 0.9)';
          ctx.fillRect(coords[0][0] * canvas.width, coords[0][1] * canvas.height - 18, 120, 18);
          ctx.fillStyle = '#ffffff';
          ctx.font = 'bold 9px sans-serif';
          ctx.fillText(`⚠️ ${zone.zone_name}`, coords[0][0] * canvas.width + 4, coords[0][1] * canvas.height - 5);
        }
      } catch (err) {
        // Ignore JSON parse errors for non-polygon entries
      }
    });

    // 2. Draw Worker Detections & PPE Indicators
    if (detectionData?.detections) {
      detectionData.detections.forEach((d: any) => {
        const [x, y, w, h] = d.bbox || [0.2, 0.2, 0.2, 0.4];
        const rx = x * canvas.width;
        const ry = y * canvas.height;
        const rw = w * canvas.width;
        const rh = h * canvas.height;

        const isViolation = d.worker_state === 'violation' || d.in_restricted_zone || (d.ppe_status?.helmet === 'missing');
        const isCompliant = d.worker_state === 'compliant' || (!isViolation && d.has_helmet && d.has_vest);
        
        const boxColor = isViolation ? '#ef4444' : isCompliant ? '#10b981' : '#94a3b8';

        // Draw Bounding Box
        ctx.strokeStyle = boxColor;
        ctx.lineWidth = 2.5;
        ctx.strokeRect(rx, ry, rw, rh);

        // Header Tag
        ctx.fillStyle = isViolation ? 'rgba(239, 68, 68, 0.9)' : isCompliant ? 'rgba(16, 185, 129, 0.9)' : 'rgba(51, 65, 85, 0.9)';
        ctx.fillRect(rx, ry - 20, Math.max(rw, 110), 20);

        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 10px sans-serif';
        const label = `${d.worker_track_id} • ${Math.round((d.confidence || 0.85) * 100)}%`;
        ctx.fillText(label, rx + 4, ry - 6);

        // Sub Status Badges
        const helmetStatus = d.ppe_status?.helmet || (d.has_helmet ? 'present' : 'unknown');
        const vestStatus = d.ppe_status?.vest || (d.has_vest ? 'present' : 'unknown');

        let badgeY = ry + rh + 14;
        ctx.font = 'bold 9px sans-serif';

        // Helmet badge
        ctx.fillStyle = helmetStatus === 'present' ? '#10b981' : helmetStatus === 'missing' ? '#ef4444' : '#94a3b8';
        ctx.fillText(`⛑️ Helmet: ${helmetStatus.toUpperCase()}`, rx, badgeY);

        // Vest badge
        ctx.fillStyle = vestStatus === 'present' ? '#10b981' : vestStatus === 'missing' ? '#ef4444' : '#94a3b8';
        ctx.fillText(`🦺 Vest: ${vestStatus.toUpperCase()}`, rx + 65, badgeY);
      });
    }
  }, [detectionData, zones]);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 overflow-hidden shadow-lg flex flex-col text-xs">
      
      {/* Top Header Bar */}
      <div className="flex flex-wrap items-center justify-between px-4 py-3 bg-slate-950/90 border-b border-slate-800 gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className={`h-2.5 w-2.5 rounded-full ${camera.status === 'online' ? 'bg-emerald-400 animate-pulse' : 'bg-slate-500'}`} />
          <span className="font-bold text-white truncate max-w-[180px]">{camera.name}</span>
          <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 font-mono">
            {camera.camera_code}
          </span>
        </div>

        {/* Input Mode Switchers */}
        <div className="flex items-center gap-1.5">
          {/* Webcam Toggle */}
          {!webcamActive ? (
            <button
              onClick={startWebcam}
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-bold flex items-center gap-1 transition"
              title="Use Laptop / USB Camera"
            >
              <CameraIcon className="h-3.5 w-3.5 text-amber-400" />
              <span>Webcam</span>
            </button>
          ) : (
            <button
              onClick={stopWebcam}
              className="px-2.5 py-1 rounded-lg bg-rose-500/20 text-rose-300 border border-rose-500/30 text-[11px] font-bold flex items-center gap-1"
            >
              <Radio className="h-3.5 w-3.5 animate-pulse" />
              <span>Stop Cam</span>
            </button>
          )}

          {/* Image Upload Trigger */}
          <label className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-bold flex items-center gap-1 cursor-pointer transition">
            <Upload className="h-3.5 w-3.5 text-blue-400" />
            <span>Upload Photo</span>
            <input
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              className="hidden"
            />
          </label>

          {/* Zone Editor Trigger */}
          {onOpenZoneEditor && (
            <button 
              onClick={() => onOpenZoneEditor(camera)}
              className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-amber-300 text-[11px] font-bold flex items-center gap-1 transition"
              title="Edit Restricted Danger Zones"
            >
              <Sliders className="h-3.5 w-3.5" />
              <span>Zones ({zones.length})</span>
            </button>
          )}

          {/* Test Violation Button */}
          <button 
            onClick={() => runDetection(true)}
            disabled={analyzing}
            className="px-2.5 py-1 rounded-lg bg-rose-500/20 text-rose-300 border border-rose-500/30 hover:bg-rose-500/30 text-[11px] font-bold flex items-center gap-1 transition disabled:opacity-50"
            title="Simulate Confirmed PPE Violation"
          >
            <AlertTriangle className="h-3.5 w-3.5" />
            <span>Test Breach</span>
          </button>
        </div>
      </div>

      {/* Video & AI Canvas Viewport */}
      <div className="relative aspect-video bg-black flex items-center justify-center overflow-hidden select-none">
        
        {/* Mode 1: Webcam Feed */}
        {activeInputMode === 'webcam' && (
          <video
            ref={webcamVideoRef}
            autoPlay
            playsInline
            muted
            className="w-full h-full object-cover"
          />
        )}

        {/* Mode 2: User Uploaded Image Feed */}
        {activeInputMode === 'upload' && uploadedImageSrc && (
          <img
            src={uploadedImageSrc}
            alt="Uploaded Construction Inspection"
            className="w-full h-full object-contain bg-slate-950"
          />
        )}

        {/* Mode 3: Stream Video / Mock Feed */}
        {activeInputMode === 'stream' && (
          camera.stream_url ? (
            <video
              ref={videoRef}
              src={camera.stream_url}
              autoPlay
              loop
              muted
              playsInline
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="w-full h-full relative">
              <img 
                src="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80" 
                alt="Site Camera Stream"
                className="w-full h-full object-cover opacity-75"
              />
            </div>
          )
        )}

        {/* AI Canvas Overlay for Bounding Boxes & Zones */}
        <canvas 
          ref={canvasRef}
          width={640}
          height={360}
          className="absolute inset-0 w-full h-full pointer-events-none"
        />

        {/* Hidden capture canvas for frame extraction */}
        <canvas ref={captureCanvasRef} className="hidden" />

        {/* Top Status Banner */}
        <div className="absolute top-3 left-3 flex items-center gap-2 pointer-events-none">
          <div className="bg-slate-950/85 backdrop-blur-md px-2.5 py-1 rounded-lg text-[10px] font-mono text-emerald-400 border border-emerald-500/30 flex items-center gap-1.5 shadow-md">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-ping"></span>
            <span>AI PPE DETECTOR • {activeInputMode.toUpperCase()}</span>
          </div>

          {analyzing && (
            <div className="bg-amber-500/90 text-slate-950 px-2 py-0.5 rounded text-[10px] font-bold animate-pulse">
              Inference Running...
            </div>
          )}
        </div>

        {/* Bottom Compliance & Worker Metrics Bar */}
        <div className="absolute bottom-3 inset-x-3 flex items-center justify-between bg-slate-950/85 backdrop-blur-md px-3.5 py-1.5 rounded-xl text-[11px] border border-slate-800 shadow-xl">
          <span className="text-slate-300">
            Workers Detected: <strong className="text-white font-mono">{detectionData?.total_workers || detectionData?.workers_detected || 0}</strong>
          </span>

          <span className="text-slate-300 flex items-center gap-1.5">
            Compliance Rate: 
            <strong className={`font-mono ${(detectionData?.ppe_compliance_rate || detectionData?.compliance_rate || 100) >= 90 ? 'text-emerald-400' : 'text-amber-400'}`}>
              {detectionData?.ppe_compliance_rate || detectionData?.compliance_rate || 100}%
            </strong>
          </span>

          <span className="text-[10px] text-slate-400 font-mono">
            {camera.location}
          </span>
        </div>
      </div>

      {/* Footer Info & Control Bar */}
      <div className="px-4 py-2.5 bg-slate-950/80 border-t border-slate-800 text-[11px] flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-400">
          <span>Feed: <strong className="text-slate-300">{camera.stream_type}</strong></span>
          <span>•</span>
          <span>Resolution: <strong className="text-slate-300">{camera.resolution}</strong></span>
        </div>

        <div className="flex items-center gap-3">
          <button 
            onClick={() => setIsPlaying(!isPlaying)}
            className="text-slate-400 hover:text-white transition flex items-center gap-1"
          >
            {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
            <span>{isPlaying ? 'Pause Feed' : 'Resume Feed'}</span>
          </button>
        </div>
      </div>

    </div>
  );
};
