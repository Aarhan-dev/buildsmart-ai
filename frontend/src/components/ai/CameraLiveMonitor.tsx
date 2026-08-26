import React, { useState, useEffect, useRef } from 'react';
import { Camera, RestrictedZone } from '../../types';
import { 
  Play, Pause, RefreshCw, AlertTriangle, ShieldCheck, ShieldAlert, 
  Maximize2, Eye, Sliders, HardHat, Sparkles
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
  const [forceViolation, setForceViolation] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const fetchZones = async () => {
    try {
      const res = await api.get(`/ai-monitoring/zones?camera_id=${camera.id}`);
      setZones(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  const runDetection = async (forced = false) => {
    try {
      setAnalyzing(true);
      const res = await api.post(`/ai-monitoring/process-stream/${camera.id}?force_violation=${forced}`);
      setDetectionData(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setAnalyzing(false);
    }
  };

  useEffect(() => {
    fetchZones();
    runDetection(false);
    const interval = setInterval(() => {
      if (isPlaying) runDetection(false);
    }, 4000);
    return () => clearInterval(interval);
  }, [camera.id, isPlaying]);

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
        const coords = JSON.parse(zone.polygon_coords);
        if (coords.length >= 3) {
          ctx.beginPath();
          ctx.moveTo(coords[0][0] * canvas.width, coords[0][1] * canvas.height);
          for (let i = 1; i < coords.length; i++) {
            ctx.lineTo(coords[i][0] * canvas.width, coords[i][1] * canvas.height);
          }
          ctx.closePath();
          ctx.fillStyle = 'rgba(239, 68, 68, 0.25)';
          ctx.fill();
          ctx.lineWidth = 2;
          ctx.strokeStyle = '#ef4444';
          ctx.setLineDash([4, 4]);
          ctx.stroke();
          ctx.setLineDash([]);

          // Label
          ctx.fillStyle = '#ef4444';
          ctx.font = 'bold 10px sans-serif';
          ctx.fillText(`⚠️ ${zone.zone_name}`, coords[0][0] * canvas.width + 4, coords[0][1] * canvas.height + 14);
        }
      } catch (err) {
        console.error(err);
      }
    });

    // 2. Draw Worker Detections & PPE Indicators
    if (detectionData?.detections) {
      detectionData.detections.forEach((d: any) => {
        const [x, y, w, h] = d.bbox;
        const rx = x * canvas.width;
        const ry = y * canvas.height;
        const rw = w * canvas.width;
        const rh = h * canvas.height;

        const isCompliant = d.has_helmet && d.has_vest && !d.in_restricted_zone;
        const color = isCompliant ? '#10b981' : '#f59e0b';
        const isHazard = d.in_restricted_zone || !d.has_helmet;

        ctx.strokeStyle = isHazard ? '#ef4444' : color;
        ctx.lineWidth = 2;
        ctx.strokeRect(rx, ry, rw, rh);

        // Header Tag
        ctx.fillStyle = isHazard ? 'rgba(239, 68, 68, 0.85)' : 'rgba(16, 185, 129, 0.85)';
        ctx.fillRect(rx, ry - 18, rw, 18);

        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 9px sans-serif';
        ctx.fillText(`${d.worker_track_id} (${Math.round(d.confidence * 100)}%)`, rx + 3, ry - 5);

        // PPE Badges below
        let badgeY = ry + rh + 12;
        ctx.font = '9px sans-serif';
        
        ctx.fillStyle = d.has_helmet ? '#10b981' : '#ef4444';
        ctx.fillText(`Helmet: ${d.has_helmet ? 'YES' : 'NO'}`, rx, badgeY);

        ctx.fillStyle = d.has_vest ? '#10b981' : '#ef4444';
        ctx.fillText(`Vest: ${d.has_vest ? 'YES' : 'NO'}`, rx + 55, badgeY);
      });
    }
  }, [detectionData, zones]);

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 overflow-hidden shadow-lg flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-3.5 py-2.5 bg-slate-950/80 border-b border-slate-800">
        <div className="flex items-center gap-2">
          <span className={`h-2.5 w-2.5 rounded-full ${camera.status === 'online' ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'}`} />
          <span className="text-xs font-bold text-white truncate max-w-[200px]">{camera.name}</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 font-mono">
            {camera.camera_code}
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          {onOpenZoneEditor && (
            <button 
              onClick={() => onOpenZoneEditor(camera)}
              className="text-[10px] flex items-center gap-1 px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-amber-300 transition"
              title="Edit Restricted Zones"
            >
              <Sliders className="h-3 w-3" />
              <span>Zones ({zones.length})</span>
            </button>
          )}
          <button 
            onClick={() => runDetection(true)}
            disabled={analyzing}
            className="text-[10px] flex items-center gap-1 px-2 py-1 rounded bg-rose-500/20 text-rose-300 border border-rose-500/30 hover:bg-rose-500/30 transition"
            title="Simulate Violation Detection"
          >
            <AlertTriangle className="h-3 w-3" />
            <span>Test PPE Breach</span>
          </button>
        </div>
      </div>

      {/* Video & AI Canvas Container */}
      <div className="relative aspect-video bg-black flex items-center justify-center overflow-hidden">
        {/* Background Visual / Video */}
        {camera.stream_type === 'mock_feed' && camera.stream_url ? (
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
          <div className="w-full h-full flex flex-col items-center justify-center bg-slate-950 text-slate-500 relative">
            <img 
              src="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80" 
              alt="Site Camera Feed"
              className="absolute inset-0 w-full h-full object-cover opacity-60"
            />
          </div>
        )}

        {/* AI Canvas Overlay */}
        <canvas 
          ref={canvasRef}
          width={640}
          height={360}
          className="absolute inset-0 w-full h-full pointer-events-none"
        />

        {/* Top Stream Status Overlay */}
        <div className="absolute top-2 left-2 flex items-center gap-2 pointer-events-none">
          <div className="bg-slate-900/90 backdrop-blur-md px-2 py-0.5 rounded text-[10px] font-mono text-emerald-400 border border-emerald-500/30 flex items-center gap-1.5">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-ping"></span>
            AI PPE DETECTOR • {camera.fps} FPS
          </div>
        </div>

        {/* Bottom Compliance Stat Strip */}
        <div className="absolute bottom-2 inset-x-2 flex items-center justify-between bg-slate-950/80 backdrop-blur-md px-3 py-1 rounded-lg text-[11px] border border-slate-800">
          <span className="text-slate-300">
            Workers Detected: <strong className="text-white">{detectionData?.workers_detected || 0}</strong>
          </span>
          <span className="text-slate-300 flex items-center gap-1">
            PPE Compliance: <strong className={`${(detectionData?.compliance_rate || 100) >= 90 ? 'text-emerald-400' : 'text-amber-400'}`}>
              {detectionData?.compliance_rate || 100}%
            </strong>
          </span>
          <span className="text-[10px] text-slate-400">
            {camera.location}
          </span>
        </div>
      </div>

      {/* Footer Details */}
      <div className="px-3.5 py-2 bg-slate-950/50 border-t border-slate-800 text-[11px] flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-400">
          <span>Resolution: <strong className="text-slate-300">{camera.resolution}</strong></span>
          <span>•</span>
          <span>Feed: <strong className="text-slate-300">{camera.stream_type}</strong></span>
        </div>
        <button 
          onClick={() => setIsPlaying(!isPlaying)}
          className="text-slate-400 hover:text-white transition flex items-center gap-1"
        >
          {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          <span>{isPlaying ? 'Pause Feed' : 'Resume Feed'}</span>
        </button>
      </div>
    </div>
  );
};
