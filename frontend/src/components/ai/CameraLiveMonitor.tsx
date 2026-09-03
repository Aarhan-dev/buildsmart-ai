import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Camera, RestrictedZone } from '../../types';
import { 
  Play, Pause, AlertTriangle, ShieldCheck, ShieldAlert, 
  Eye, Sliders, Camera as CameraIcon, Upload, CheckCircle2,
  HardHat, Radio, Video as VideoIcon, Film
} from 'lucide-react';
import { useBuilderData } from '../../context/BuilderDataContext';
import api from '../../services/api';

interface CameraLiveMonitorProps {
  camera: Camera;
  onOpenZoneEditor?: (camera: Camera) => void;
}

export const CameraLiveMonitor: React.FC<CameraLiveMonitorProps> = ({ camera, onOpenZoneEditor }) => {
  const { addIncident, selectedProject } = useBuilderData();
  const [isPlaying, setIsPlaying] = useState(true);
  const [detectionData, setDetectionData] = useState<any>(null);
  const [zones, setZones] = useState<RestrictedZone[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [activeInputMode, setActiveInputMode] = useState<'stream' | 'webcam' | 'photo' | 'video'>('stream');
  
  // Webcam state
  const [webcamActive, setWebcamActive] = useState(false);
  const [webcamError, setWebcamError] = useState<string | null>(null);

  // Uploaded media state
  const [uploadedImageSrc, setUploadedImageSrc] = useState<string | null>(null);
  const [uploadedVideoSrc, setUploadedVideoSrc] = useState<string | null>(null);

  // Debounce logged incidents to prevent duplicate logs on consecutive frames
  const lastLoggedIncidentsRef = useRef<Record<string, number>>({});

  const videoRef = useRef<HTMLVideoElement>(null);
  const webcamVideoRef = useRef<HTMLVideoElement>(null);
  const uploadedVideoRef = useRef<HTMLVideoElement>(null);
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

  // Helper to dispatch incident into real-time BuilderDataContext Safety ledger
  const syncViolationsToSafetyLedger = useCallback((violations: any[]) => {
    if (!violations || violations.length === 0) return;
    const now = Date.now();
    const projId = selectedProject ? selectedProject.id : camera.project_id;

    violations.forEach(v => {
      const dedupeKey = `${camera.id}_${v.worker_id || 'W'}_${v.type}`;
      const lastLogged = lastLoggedIncidentsRef.current[dedupeKey] || 0;
      
      // Log at most once every 30 seconds per worker/violation pair
      if (now - lastLogged > 30000) {
        lastLoggedIncidentsRef.current[dedupeKey] = now;
        try {
          addIncident({
            incident_code: `INC-AI-${Date.now().toString().slice(-4)}`,
            project_id: projId,
            type: v.type ? v.type.replace(/_/g, ' ').replace(/\b\w/g, (c: string) => c.toUpperCase()) : 'Safety Violation',
            severity: v.severity || 'high',
            timestamp: new Date().toISOString(),
            location: camera.location || 'Site Camera Zone',
            description: v.description || 'AI automated PPE non-compliance detection.',
            assigned_person: 'Lead Safety Supervisor',
            status: 'new'
          });
        } catch (err) {
          console.warn('Could not sync incident to ledger:', err);
        }
      }
    });
  }, [camera.id, camera.location, camera.project_id, selectedProject, addIncident]);

  // 1. Backend Stream / Sample frame analysis
  const runDetection = useCallback(async (forced = false) => {
    try {
      setAnalyzing(true);
      const res = await api.post(`/ai-monitoring/process-stream/${camera.id}?force_violation=${forced}`);
      if (res.data) {
        setDetectionData(res.data);
        if (res.data.violations && res.data.violations.length > 0) {
          syncViolationsToSafetyLedger(res.data.violations);
        }
      }
    } catch (e) {
      console.warn('Process stream detection fallback:', e);
    } finally {
      setAnalyzing(false);
    }
  }, [camera.id, syncViolationsToSafetyLedger]);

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
      setUploadedImageSrc(null);
      setUploadedVideoSrc(null);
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

  // Analyze active video frame (Webcam or Uploaded Video) via AI API
  const analyzeVideoElementFrame = useCallback(async (videoElem: HTMLVideoElement) => {
    if (!videoElem || analyzing) return;

    try {
      setAnalyzing(true);
      const captureCanvas = captureCanvasRef.current || document.createElement('canvas');
      captureCanvas.width = videoElem.videoWidth || 640;
      captureCanvas.height = videoElem.videoHeight || 480;
      const ctx = captureCanvas.getContext('2d');
      if (!ctx) return;

      ctx.drawImage(videoElem, 0, 0, captureCanvas.width, captureCanvas.height);

      captureCanvas.toBlob(async (blob) => {
        if (!blob) {
          setAnalyzing(false);
          return;
        }
        const formData = new FormData();
        formData.append('image', blob, 'video_frame.jpg');

        try {
          const res = await api.post(`/ai-monitoring/analyze-image/${camera.id}`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
          });
          if (res.data) {
            setDetectionData(res.data);
            if (res.data.violations && res.data.violations.length > 0) {
              syncViolationsToSafetyLedger(res.data.violations);
            }
          }
        } catch (apiErr) {
          console.warn('Frame AI analysis fallback:', apiErr);
        } finally {
          setAnalyzing(false);
        }
      }, 'image/jpeg', 0.85);
    } catch (err) {
      console.error('Frame capture error:', err);
      setAnalyzing(false);
    }
  }, [camera.id, analyzing, syncViolationsToSafetyLedger]);

  // 3. User Media (Photo / Video) Upload
  const handleMediaUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      const isVid = file.type.startsWith('video/') || /\.(mp4|webm|mov)$/i.test(file.name);
      const url = URL.createObjectURL(file);

      stopWebcam();

      if (isVid) {
        setUploadedVideoSrc(url);
        setUploadedImageSrc(null);
        setActiveInputMode('video');
      } else {
        setUploadedImageSrc(url);
        setUploadedVideoSrc(null);
        setActiveInputMode('photo');

        // Direct single-image inference
        try {
          setAnalyzing(true);
          const formData = new FormData();
          formData.append('image', file);

          const res = await api.post(`/ai-monitoring/analyze-image/${camera.id}`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
          });
          if (res.data) {
            setDetectionData(res.data);
            if (res.data.violations && res.data.violations.length > 0) {
              syncViolationsToSafetyLedger(res.data.violations);
            }
          }
        } catch (err) {
          console.warn('Image analysis API error:', err);
        } finally {
          setAnalyzing(false);
        }
      }
    }
  };

  useEffect(() => {
    fetchZones();
    runDetection(false);
  }, [fetchZones, runDetection]);

  // Periodic polling for stream / webcam / video analysis
  useEffect(() => {
    let interval: any;
    if (isPlaying && activeInputMode === 'stream') {
      interval = setInterval(() => {
        runDetection(false);
      }, 5000);
    } else if (isPlaying && activeInputMode === 'webcam' && webcamActive && webcamVideoRef.current) {
      interval = setInterval(() => {
        analyzeVideoElementFrame(webcamVideoRef.current!);
      }, 3500);
    } else if (isPlaying && activeInputMode === 'video' && uploadedVideoRef.current) {
      interval = setInterval(() => {
        analyzeVideoElementFrame(uploadedVideoRef.current!);
      }, 3500);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [isPlaying, activeInputMode, webcamActive, runDetection, analyzeVideoElementFrame]);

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

  // Check overall violations for prominent Camera Feed Alert Overlay
  const hasViolations = detectionData?.violations && detectionData.violations.length > 0;
  const violationCount = detectionData?.violations?.length || 0;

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

          {/* Media Upload Trigger (Photos & Videos) */}
          <label className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-bold flex items-center gap-1 cursor-pointer transition">
            <Upload className="h-3.5 w-3.5 text-blue-400" />
            <span>Upload Photo/Video</span>
            <input
              type="file"
              accept="image/*,video/*"
              onChange={handleMediaUpload}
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
            title="Simulate Confirmed PPE Violation & Real-Time Incident Logging"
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
        {activeInputMode === 'photo' && uploadedImageSrc && (
          <img
            src={uploadedImageSrc}
            alt="Uploaded Construction Inspection"
            className="w-full h-full object-contain bg-slate-950"
          />
        )}

        {/* Mode 3: User Uploaded Video Feed */}
        {activeInputMode === 'video' && uploadedVideoSrc && (
          <video
            ref={uploadedVideoRef}
            src={uploadedVideoSrc}
            autoPlay
            loop
            muted
            playsInline
            className="w-full h-full object-contain bg-slate-950"
          />
        )}

        {/* Mode 4: Stream Video / Mock Feed */}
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

        {/* PROMINENT REAL-TIME CAMERA FEED ALERT OVERLAY */}
        {hasViolations ? (
          <div className="absolute top-3 right-3 flex items-center gap-2 pointer-events-none animate-bounce">
            <div className="bg-rose-600/95 text-white backdrop-blur-md px-3 py-1 rounded-xl text-[11px] font-black border border-rose-400/50 flex items-center gap-1.5 shadow-2xl">
              <AlertTriangle className="h-4 w-4 text-amber-300" />
              <span>⚠️ {violationCount} SAFETY VIOLATION{violationCount > 1 ? 'S' : ''} DETECTED</span>
            </div>
          </div>
        ) : (
          <div className="absolute top-3 right-3 flex items-center gap-2 pointer-events-none">
            <div className="bg-emerald-950/80 text-emerald-400 backdrop-blur-md px-2.5 py-0.5 rounded-lg text-[10px] font-bold border border-emerald-500/30 flex items-center gap-1">
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>PROTOCOLS COMPLIANT</span>
            </div>
          </div>
        )}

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
          <span>Feed: <strong className="text-slate-300">{activeInputMode.toUpperCase()}</strong></span>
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
