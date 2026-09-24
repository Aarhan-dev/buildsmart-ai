import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Camera, RestrictedZone } from '../../types';
import { 
  Play, Pause, AlertTriangle, ShieldCheck, 
  Sliders, Camera as CameraIcon, Upload,
  Radio, Power, Loader2, VideoOff
} from 'lucide-react';
import { useBuilderData } from '../../context/BuilderDataContext';
import api from '../../services/api';

interface CameraLiveMonitorProps {
  camera: Camera;
  onOpenZoneEditor?: (camera: Camera) => void;
}

type ConnectionState = 'disconnected' | 'connecting' | 'live';

export const CameraLiveMonitor: React.FC<CameraLiveMonitorProps> = ({ camera, onOpenZoneEditor }) => {
  const { addIncident, updateCamera, selectedProject } = useBuilderData();
  
  // Explicit Connection State Machine: Disconnected -> Connecting -> Live -> Disconnected
  const initialConnectionState: ConnectionState = camera.connection_status 
    ? camera.connection_status 
    : (camera.status === 'offline' ? 'disconnected' : 'live');
    
  const [connectionState, setConnectionState] = useState<ConnectionState>(initialConnectionState);
  const [isPlaying, setIsPlaying] = useState<boolean>(initialConnectionState === 'live');
  const [detectionData, setDetectionData] = useState<any>(null);
  const [zones, setZones] = useState<RestrictedZone[]>([]);
  const [analyzing, setAnalyzing] = useState(false);
  const [activeInputMode, setActiveInputMode] = useState<'stream' | 'webcam' | 'photo' | 'video'>('stream');
  
  // Webcam state
  const [webcamActive, setWebcamActive] = useState(false);
  const [webcamError, setWebcamError] = useState<string | null>(null);
  // Pending webcam stream — held until the <video> element mounts
  const pendingStreamRef = useRef<MediaStream | null>(null);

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

  // Synchronize initial prop changes
  useEffect(() => {
    if (camera.connection_status && camera.connection_status !== connectionState) {
      setConnectionState(camera.connection_status);
      setIsPlaying(camera.connection_status === 'live');
    }
  }, [camera.connection_status]);

  // Connect / Disconnect Handler
  const handleToggleConnection = async () => {
    if (connectionState === 'live' || connectionState === 'connecting') {
      // Disconnect camera immediately
      setConnectionState('disconnected');
      setIsPlaying(false);
      setDetectionData(null);
      if (webcamActive) {
        stopWebcam();
      }
      updateCamera(camera.id, {
        connection_status: 'disconnected',
        status: 'offline'
      });
    } else {
      // Transition: Disconnected -> Connecting -> Live
      setConnectionState('connecting');
      updateCamera(camera.id, {
        connection_status: 'connecting',
        status: 'online'
      });

      // Simulate connection establishment
      setTimeout(() => {
        setConnectionState('live');
        setIsPlaying(true);
        updateCamera(camera.id, {
          connection_status: 'live',
          status: 'online'
        });
      }, 750);
    }
  };

  const fetchZones = useCallback(async () => {
    try {
      const res = await api.get(`/ai-monitoring/zones?camera_id=${camera.id}`);
      setZones(res.data);
    } catch (e) {
      // zones not available - ignore
    }
  }, [camera.id]);

  // Helper to dispatch incident into real-time BuilderDataContext Safety ledger with snapshot image
  const syncViolationsToSafetyLedger = useCallback((violations: any[], snapshotUrl?: string) => {
    if (!violations || violations.length === 0) return;
    const now = Date.now();
    const projId = selectedProject ? selectedProject.id : camera.project_id;

    violations.forEach((v: any) => {
      const dedupeKey = `${camera.id}_${v.worker_id || 'W'}_${v.type}`;
      const lastLogged = lastLoggedIncidentsRef.current[dedupeKey] || 0;
      
      // Log at most once every 20 seconds per worker/violation pair
      if (now - lastLogged > 20000) {
        lastLoggedIncidentsRef.current[dedupeKey] = now;
        try {
          addIncident({
            incident_code: `INC-AI-${Date.now().toString().slice(-4)}`,
            project_id: projId,
            type: v.type ? v.type.replace(/_/g, ' ').replace(/\b\w/g, (c: string) => c.toUpperCase()) : 'Safety Violation',
            severity: v.severity || 'high',
            timestamp: new Date().toISOString(),
            location: camera.location || 'Site Camera Zone',
            description: v.description || 'AI automated YOLO PPE non-compliance detection.',
            snapshot_url: snapshotUrl || v.snapshot_url || (camera.stream_url && camera.stream_url.startsWith('http') ? camera.stream_url : undefined),
            confidence: v.confidence || 0.88,
            assigned_person: 'Lead Safety Supervisor',
            status: 'new'
          });
        } catch (err) {
          console.warn('Could not sync incident to ledger:', err);
        }
      }
    });
  }, [camera.id, camera.location, camera.project_id, camera.stream_url, selectedProject, addIncident]);

  // Backend Stream / Sample frame analysis
  const runDetection = useCallback(async (forced = false) => {
    if (analyzing) return;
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
      console.warn('Process stream detection error:', e);
    } finally {
      setAnalyzing(false);
    }
  }, [camera.id, analyzing, syncViolationsToSafetyLedger]);

  // ----------------------------------------------------------------
  // WEBCAM: request stream, switch mode, then attach in a ref callback
  // ----------------------------------------------------------------
  const startWebcam = async () => {
    setWebcamError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'environment' }
      });
      mediaStreamRef.current = stream;
      pendingStreamRef.current = stream;   // store for the ref-callback to pick up

      // Switch mode AFTER we have the stream — this causes the <video> to mount
      setWebcamActive(true);
      setActiveInputMode('webcam');
      setUploadedImageSrc(null);
      setUploadedVideoSrc(null);
    } catch (err: any) {
      console.error('Webcam error:', err);
      setWebcamError(err.message || 'Could not access webcam. Check browser permissions.');
    }
  };

  // Ref-callback: fires when the webcam <video> element mounts/unmounts.
  // This is the reliable place to attach the MediaStream.
  const webcamRefCallback = useCallback((node: HTMLVideoElement | null) => {
    // Save the node so interval code can read .videoWidth etc.
    (webcamVideoRef as React.MutableRefObject<HTMLVideoElement | null>).current = node;

    if (node && pendingStreamRef.current) {
      node.srcObject = pendingStreamRef.current;
      pendingStreamRef.current = null;
      node.play().catch(e => console.warn('webcam play():', e));
    }
  }, []);

  const stopWebcam = useCallback(() => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach(t => t.stop());
      mediaStreamRef.current = null;
    }
    pendingStreamRef.current = null;
    setWebcamActive(false);
    setActiveInputMode('stream');
  }, []);

  // Analyze active video frame (Webcam or Uploaded Video) via AI API
  const analyzeVideoElementFrame = useCallback(async (videoElem: HTMLVideoElement) => {
    if (!videoElem || analyzing) return;
    if (!videoElem.videoWidth || !videoElem.videoHeight) return; // not ready

    try {
      setAnalyzing(true);
      const w = videoElem.videoWidth;
      const h = videoElem.videoHeight;
      const captureCanvas = captureCanvasRef.current || document.createElement('canvas');
      captureCanvas.width = w;
      captureCanvas.height = h;
      const ctx = captureCanvas.getContext('2d');
      if (!ctx) { setAnalyzing(false); return; }

      ctx.drawImage(videoElem, 0, 0, w, h);

      captureCanvas.toBlob(async (blob) => {
        if (!blob) { setAnalyzing(false); return; }
        const formData = new FormData();
        formData.append('image', blob, 'frame.jpg');

        try {
          // IMPORTANT: do NOT set Content-Type manually — let browser set multipart boundary
          const res = await api.post(`/ai-monitoring/analyze-image/${camera.id}`, formData, {
            headers: { 'Content-Type': undefined as any }
          });
          if (res.data) {
            setDetectionData(res.data);
            if (res.data.violations && res.data.violations.length > 0) {
              syncViolationsToSafetyLedger(res.data.violations);
            }
          }
        } catch (apiErr) {
          console.warn('Frame AI analysis error:', apiErr);
        } finally {
          setAnalyzing(false);
        }
      }, 'image/jpeg', 0.85);
    } catch (err) {
      console.error('Frame capture error:', err);
      setAnalyzing(false);
    }
  }, [camera.id, analyzing, syncViolationsToSafetyLedger]);

  // User Media (Photo / Video) Upload
  const handleMediaUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || !e.target.files[0]) return;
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

        // IMPORTANT: let browser set Content-Type with multipart boundary
        const res = await api.post(`/ai-monitoring/analyze-image/${camera.id}`, formData, {
          headers: { 'Content-Type': undefined as any }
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

    // Reset the input so re-uploading the same file works
    e.target.value = '';
  };

  // Initial load
  useEffect(() => {
    fetchZones();
  }, [fetchZones]);

  // Periodic polling for stream / webcam / video analysis
  useEffect(() => {
    let interval: ReturnType<typeof setInterval> | undefined;

    if (isPlaying && activeInputMode === 'stream') {
      // Initial run + polling
      runDetection(false);
      interval = setInterval(() => { runDetection(false); }, 6000);
    } else if (isPlaying && activeInputMode === 'webcam' && webcamActive) {
      interval = setInterval(() => {
        const v = webcamVideoRef.current;
        if (v && v.readyState >= 2) analyzeVideoElementFrame(v);
      }, 4000);
    } else if (isPlaying && activeInputMode === 'video' && uploadedVideoRef.current) {
      interval = setInterval(() => {
        const v = uploadedVideoRef.current;
        if (v && v.readyState >= 2) analyzeVideoElementFrame(v);
      }, 4000);
    }

    return () => { if (interval) clearInterval(interval); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isPlaying, activeInputMode, webcamActive]);

  // Cleanup webcam on unmount
  useEffect(() => {
    return () => {
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach(t => t.stop());
      }
    };
  }, []);

  // ----------------------------------------------------------------
  // Canvas overlay: draw bounding boxes + zone polygons + PPE badges
  // ----------------------------------------------------------------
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

          ctx.fillStyle = 'rgba(239, 68, 68, 0.9)';
          ctx.fillRect(coords[0][0] * canvas.width, coords[0][1] * canvas.height - 18, 120, 18);
          ctx.fillStyle = '#ffffff';
          ctx.font = 'bold 9px sans-serif';
          ctx.fillText(`ZONE: ${zone.zone_name}`, coords[0][0] * canvas.width + 4, coords[0][1] * canvas.height - 5);
        }
      } catch {
        // skip malformed zones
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

        const isViolation = d.worker_state === 'violation';
        const isCompliant = d.worker_state === 'compliant';
        
        const boxColor = isViolation ? '#ef4444' : isCompliant ? '#22c55e' : '#94a3b8';

        // Draw Bounding Box
        ctx.strokeStyle = boxColor;
        ctx.lineWidth = 2.5;
        ctx.strokeRect(rx, ry, rw, rh);

        // Header Tag
        ctx.fillStyle = isViolation ? 'rgba(239, 68, 68, 0.92)' : isCompliant ? 'rgba(34, 197, 94, 0.92)' : 'rgba(51, 65, 85, 0.92)';
        const tagW = Math.max(rw, 130);
        ctx.fillRect(rx, ry - 22, tagW, 22);
        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 11px sans-serif';
        const label = `${d.worker_track_id || 'W'} ${isViolation ? 'VIOLATION' : isCompliant ? 'OK' : '?'}  ${Math.round((d.confidence || 0.8) * 100)}%`;
        ctx.fillText(label, rx + 4, ry - 6);

        // PPE sub-badges below bounding box
        const ppe = d.ppe_status || {};
        let badgeY = ry + rh + 14;
        ctx.font = 'bold 9px sans-serif';

        const items: [string, string][] = [
          ['Helmet', ppe.helmet || 'unknown'],
          ['Vest', ppe.vest || 'unknown'],
          ['Gloves', ppe.gloves || 'unknown'],
          ['Boots', ppe.boots || 'unknown'],
        ];

        let badgeX = rx;
        items.forEach(([name, status]) => {
          if (status === 'unknown') return; // only show confirmed present/missing
          ctx.fillStyle = status === 'present' ? '#22c55e' : '#ef4444';
          const icon = status === 'present' ? '✓' : '✗';
          const text = `${icon} ${name}`;
          ctx.fillText(text, badgeX, badgeY);
          badgeX += ctx.measureText(text).width + 8;
        });
      });
    }
  }, [detectionData, zones]);

  // ----------------------------------------------------------------
  // Violation alert state
  // ----------------------------------------------------------------
  const violations = detectionData?.violations || [];
  const hasViolations = violations.length > 0;
  const violationCount = violations.length;

  // Build a violation summary for the overlay
  const violationSummary = hasViolations 
    ? violations.map((v: any) => v.description || v.type).join(' | ')
    : '';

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

        {/* Top Header Bar Controls */}
        <div className="flex items-center gap-1.5 flex-wrap">
          {/* Connection Toggle: Disconnected -> Connecting -> Live -> Disconnected */}
          <button
            onClick={handleToggleConnection}
            disabled={connectionState === 'connecting'}
            className={`px-3 py-1 rounded-lg text-[11px] font-bold flex items-center gap-1.5 transition ${
              connectionState === 'live'
                ? 'bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/40'
                : connectionState === 'connecting'
                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40 cursor-wait'
                : 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-md shadow-emerald-500/20'
            }`}
            title={connectionState === 'live' ? 'Disconnect camera from active monitoring' : 'Connect and activate camera'}
          >
            {connectionState === 'connecting' ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                <span>Connecting...</span>
              </>
            ) : connectionState === 'live' ? (
              <>
                <Power className="h-3.5 w-3.5 text-rose-400" />
                <span>Disconnect</span>
              </>
            ) : (
              <>
                <Power className="h-3.5 w-3.5" />
                <span>Connect Camera</span>
              </>
            )}
          </button>

          {/* Input Mode Switchers (only enabled when connected) */}
          {connectionState === 'live' && (
            <>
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

              {/* Media Upload Trigger */}
              <label className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-bold flex items-center gap-1 cursor-pointer transition">
                <Upload className="h-3.5 w-3.5 text-blue-400" />
                <span>Upload</span>
                <input
                  type="file"
                  accept="image/*,video/*"
                  onChange={handleMediaUpload}
                  className="hidden"
                />
              </label>

              {/* Zone Editor */}
              {onOpenZoneEditor && (
                <button 
                  onClick={() => onOpenZoneEditor(camera)}
                  className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-amber-300 text-[11px] font-bold flex items-center gap-1 transition"
                >
                  <Sliders className="h-3.5 w-3.5" />
                  <span>Zones</span>
                </button>
              )}

              {/* Test Violation Button */}
              <button 
                onClick={() => runDetection(true)}
                disabled={analyzing}
                className="px-2.5 py-1 rounded-lg bg-rose-500/20 text-rose-300 border border-rose-500/30 hover:bg-rose-500/30 text-[11px] font-bold flex items-center gap-1 transition disabled:opacity-50"
              >
                <AlertTriangle className="h-3.5 w-3.5" />
                <span>Test</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Webcam Error Banner */}
      {webcamError && (
        <div className="bg-rose-900/60 border-b border-rose-700 px-4 py-2 text-rose-200 text-[11px] flex items-center gap-2">
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
          <span>{webcamError}</span>
        </div>
      )}

      {/* Video & AI Canvas Viewport */}
      <div className="relative aspect-video bg-black flex items-center justify-center overflow-hidden select-none">
        
        {/* State: Disconnected State View */}
        {connectionState === 'disconnected' && (
          <div className="flex flex-col items-center justify-center p-6 text-center space-y-3 z-10">
            <div className="p-3.5 rounded-full bg-slate-800/80 border border-slate-700 text-slate-500">
              <VideoOff className="h-8 w-8" />
            </div>
            <div className="space-y-1">
              <h4 className="font-bold text-white text-sm">Camera Disconnected</h4>
              <p className="text-slate-400 text-xs max-w-xs">
                This camera is currently offline. Click Connect above to start the live video feed and AI monitoring.
              </p>
            </div>
            <button
              onClick={handleToggleConnection}
              className="px-4 py-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs shadow-lg shadow-emerald-500/20 transition flex items-center gap-1.5"
            >
              <Power className="h-3.5 w-3.5" /> Connect Camera
            </button>
          </div>
        )}

        {/* State: Connecting State View */}
        {connectionState === 'connecting' && (
          <div className="flex flex-col items-center justify-center p-6 text-center space-y-3 z-10">
            <Loader2 className="h-8 w-8 text-amber-400 animate-spin" />
            <div className="space-y-1">
              <h4 className="font-bold text-white text-sm">Connecting to Stream...</h4>
              <p className="text-slate-400 text-xs">Initializing YOLO PPE Computer Vision Model</p>
            </div>
          </div>
        )}

        {/* State: Live Stream Active */}
        {connectionState === 'live' && (
          <>
            {/* Mode: Webcam Feed */}
            {webcamActive && (
              <video
                ref={webcamRefCallback}
                autoPlay
                playsInline
                muted
                className="w-full h-full object-cover"
                style={{ display: activeInputMode === 'webcam' ? 'block' : 'none' }}
              />
            )}

            {/* Mode: User Uploaded Image */}
            {activeInputMode === 'photo' && uploadedImageSrc && (
              <img
                src={uploadedImageSrc}
                alt="Uploaded Site Photo"
                className="w-full h-full object-contain bg-slate-950"
              />
            )}

            {/* Mode: User Uploaded Video */}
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

            {/* Mode: Stream / Mock Feed */}
            {activeInputMode === 'stream' && (
              camera.stream_url ? (
                <video
                  ref={videoRef}
                  src={camera.stream_url}
                  autoPlay loop muted playsInline
                  className="w-full h-full object-cover"
                />
              ) : (
                <img 
                  src="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80" 
                  alt="Site Camera Stream"
                  className="w-full h-full object-cover opacity-75"
                />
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

            {/* Top-left: Status indicator */}
            <div className="absolute top-3 left-3 flex items-center gap-2 pointer-events-none">
              <div className="bg-slate-950/85 backdrop-blur-md px-2.5 py-1 rounded-lg text-[10px] font-mono text-emerald-400 border border-emerald-500/30 flex items-center gap-1.5 shadow-md">
                <span className="h-2 w-2 rounded-full bg-emerald-400 animate-ping"></span>
                <span>AI PPE • {activeInputMode.toUpperCase()}</span>
              </div>
              {analyzing && (
                <div className="bg-amber-500/90 text-slate-950 px-2 py-0.5 rounded text-[10px] font-bold animate-pulse">
                  Analyzing…
                </div>
              )}
            </div>

            {/* Top-right: VIOLATION / COMPLIANT badge */}
            {hasViolations ? (
              <div className="absolute top-3 right-3 pointer-events-none">
                <div className="bg-rose-600 text-white backdrop-blur-md px-3 py-1.5 rounded-xl text-[12px] font-black border-2 border-rose-400 flex items-center gap-1.5 shadow-2xl animate-pulse">
                  <AlertTriangle className="h-4 w-4 text-yellow-300" />
                  <span>{violationCount} VIOLATION{violationCount > 1 ? 'S' : ''} DETECTED</span>
                </div>
              </div>
            ) : detectionData ? (
              <div className="absolute top-3 right-3 pointer-events-none">
                <div className="bg-emerald-950/80 text-emerald-400 backdrop-blur-md px-2.5 py-1 rounded-lg text-[10px] font-bold border border-emerald-500/30 flex items-center gap-1">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  <span>COMPLIANT</span>
                </div>
              </div>
            ) : null}

            {/* Violation Detail Strip (shown when violations exist) */}
            {hasViolations && (
              <div className="absolute left-3 right-3 top-12 pointer-events-none">
                <div className="bg-rose-950/90 border border-rose-700 rounded-lg px-3 py-1.5 text-[10px] text-rose-200 font-medium truncate">
                  {violationSummary}
                </div>
              </div>
            )}

            {/* Bottom: Metrics bar */}
            <div className="absolute bottom-3 inset-x-3 flex items-center justify-between bg-slate-950/85 backdrop-blur-md px-3.5 py-1.5 rounded-xl text-[11px] border border-slate-800 shadow-xl">
              <span className="text-slate-300">
                Workers: <strong className="text-white font-mono">{detectionData?.total_workers ?? '-'}</strong>
              </span>
              <span className="text-slate-300 flex items-center gap-1">
                Compliance: 
                <strong className={`font-mono ${(detectionData?.ppe_compliance_rate ?? 100) >= 90 ? 'text-emerald-400' : 'text-amber-400'}`}>
                  {detectionData?.ppe_compliance_rate ?? '-'}%
                </strong>
              </span>
              <span className="text-[10px] text-slate-400 font-mono truncate max-w-[120px]">
                {camera.location}
              </span>
            </div>
          </>
        )}
      </div>

      {/* Detection Detail Cards — show per-worker PPE status below the viewport */}
      {detectionData?.detections && detectionData.detections.length > 0 && (
        <div className="px-4 py-2 border-t border-slate-800 bg-slate-950/60 space-y-1.5 max-h-[140px] overflow-y-auto">
          {detectionData.detections.map((d: any, i: number) => {
            const ppe = d.ppe_status || {};
            const isViolation = d.worker_state === 'violation';
            return (
              <div key={i} className={`flex items-center gap-3 px-3 py-1.5 rounded-lg text-[11px] ${isViolation ? 'bg-rose-950/50 border border-rose-800' : 'bg-slate-800/50 border border-slate-700'}`}>
                <span className={`font-bold ${isViolation ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {d.worker_track_id}
                </span>
                <span className="text-slate-400">|</span>
                {(['helmet', 'vest', 'gloves', 'boots', 'goggles'] as const).map(item => {
                  const status = ppe[item] || 'unknown';
                  if (status === 'unknown') return (
                    <span key={item} className="text-slate-500">{item}: ?</span>
                  );
                  return (
                    <span key={item} className={status === 'present' ? 'text-emerald-400' : 'text-rose-400 font-bold'}>
                      {status === 'present' ? '✓' : '✗'} {item}
                    </span>
                  );
                })}
                <span className="ml-auto text-slate-500 font-mono">{Math.round((d.confidence || 0) * 100)}%</span>
              </div>
            );
          })}
        </div>
      )}

      {/* Footer */}
      <div className="px-4 py-2 bg-slate-950/80 border-t border-slate-800 text-[11px] flex items-center justify-between">
        <span className="text-slate-400">
          Feed: <strong className="text-slate-300">{activeInputMode.toUpperCase()}</strong>
          {' • '}
          {camera.resolution || '640×480'}
        </span>
        <button 
          onClick={() => setIsPlaying(!isPlaying)}
          className="text-slate-400 hover:text-white transition flex items-center gap-1"
        >
          {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          <span>{isPlaying ? 'Pause' : 'Resume'}</span>
        </button>
      </div>
    </div>
  );
};
