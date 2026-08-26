import React, { useState, useRef, useEffect } from 'react';
import { Camera, RestrictedZone } from '../../types';
import { X, Plus, Trash2, Save, ShieldAlert, Undo } from 'lucide-react';
import api from '../../services/api';

interface ZoneEditorModalProps {
  camera: Camera | null;
  onClose: () => void;
  onSaved: () => void;
}

export const ZoneEditorModal: React.FC<ZoneEditorModalProps> = ({ camera, onClose, onSaved }) => {
  const [zones, setZones] = useState<RestrictedZone[]>([]);
  const [zoneName, setZoneName] = useState('Crane Swing Hazard Zone');
  const [severity, setSeverity] = useState('critical');
  const [points, setPoints] = useState<[number, number][]>([]);
  const [isDrawing, setIsDrawing] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const fetchZones = async () => {
    if (!camera) return;
    try {
      const res = await api.get(`/ai-monitoring/zones?camera_id=${camera.id}`);
      setZones(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchZones();
  }, [camera]);

  const redraw = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Existing saved zones
    zones.forEach(z => {
      try {
        const poly = JSON.parse(z.polygon_coords);
        if (poly.length >= 3) {
          ctx.beginPath();
          ctx.moveTo(poly[0][0] * canvas.width, poly[0][1] * canvas.height);
          for (let i = 1; i < poly.length; i++) {
            ctx.lineTo(poly[i][0] * canvas.width, poly[i][1] * canvas.height);
          }
          ctx.closePath();
          ctx.fillStyle = 'rgba(239, 68, 68, 0.25)';
          ctx.fill();
          ctx.strokeStyle = '#ef4444';
          ctx.lineWidth = 2;
          ctx.stroke();

          ctx.fillStyle = '#ef4444';
          ctx.font = 'bold 11px sans-serif';
          ctx.fillText(`⚠️ ${z.zone_name}`, poly[0][0] * canvas.width + 4, poly[0][1] * canvas.height + 14);
        }
      } catch (e) {}
    });

    // Currently drawing polygon points
    if (points.length > 0) {
      ctx.beginPath();
      ctx.moveTo(points[0][0] * canvas.width, points[0][1] * canvas.height);
      for (let i = 1; i < points.length; i++) {
        ctx.lineTo(points[i][0] * canvas.width, points[i][1] * canvas.height);
      }
      if (points.length >= 3) {
        ctx.closePath();
        ctx.fillStyle = 'rgba(245, 158, 11, 0.3)';
        ctx.fill();
      }
      ctx.strokeStyle = '#f59e0b';
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 4]);
      ctx.stroke();
      ctx.setLineDash([]);

      // Draw vertices
      points.forEach(([px, py]) => {
        ctx.beginPath();
        ctx.arc(px * canvas.width, py * canvas.height, 4, 0, Math.PI * 2);
        ctx.fillStyle = '#fbbf24';
        ctx.fill();
      });
    }
  };

  useEffect(() => {
    redraw();
  }, [points, zones]);

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / rect.width;
    const ny = (e.clientY - rect.top) / rect.height;
    setPoints(prev => [...prev, [Number(nx.toFixed(3)), Number(ny.toFixed(3))]]);
  };

  const handleSaveZone = async () => {
    if (!camera || points.length < 3) return;
    try {
      await api.post('/ai-monitoring/zones', {
        camera_id: camera.id,
        zone_name: zoneName,
        polygon_coords: JSON.stringify(points),
        severity: severity,
        is_active: true
      });
      setPoints([]);
      setIsDrawing(false);
      await fetchZones();
      onSaved();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDeleteZone = async (id: number | string) => {
    try {
      await api.delete(`/ai-monitoring/zones/${id}`);
      await fetchZones();
      onSaved();
    } catch (e) {
      console.error(e);
    }
  };

  if (!camera) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="w-full max-w-4xl rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-950">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-5 w-5 text-rose-500" />
            <div>
              <h2 className="text-base font-bold text-white">Restricted Safety Zone Polygon Editor</h2>
              <p className="text-xs text-slate-400">Define AI intrusion detection perimeters on {camera.name}</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Canvas Viewport */}
          <div className="lg:col-span-2 space-y-2">
            <div className="relative aspect-video bg-black rounded-xl overflow-hidden border border-slate-800">
              <img 
                src="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80" 
                alt="Camera frame" 
                className="absolute inset-0 w-full h-full object-cover opacity-70"
              />
              <canvas
                ref={canvasRef}
                width={640}
                height={360}
                onClick={handleCanvasClick}
                className={`absolute inset-0 w-full h-full ${isDrawing ? 'cursor-crosshair' : 'cursor-default'}`}
              />
            </div>
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>{isDrawing ? `Click on frame to place polygon points (${points.length} placed)` : 'Click "Draw New Zone" to begin'}</span>
              {points.length > 0 && (
                <button 
                  onClick={() => setPoints(p => p.slice(0, -1))}
                  className="flex items-center gap-1 text-slate-300 hover:text-white"
                >
                  <Undo className="h-3 w-3" /> Undo Point
                </button>
              )}
            </div>
          </div>

          {/* Controls & Saved Zones */}
          <div className="space-y-4 text-xs">
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-3">
              <h3 className="font-bold text-white">Create New Restricted Zone</h3>
              
              <div>
                <label className="block text-slate-400 mb-1">Zone Name</label>
                <input 
                  type="text" 
                  value={zoneName}
                  onChange={(e) => setZoneName(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200"
                />
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Violation Severity</label>
                <select 
                  value={severity}
                  onChange={(e) => setSeverity(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-slate-200"
                >
                  <option value="medium">Medium Priority</option>
                  <option value="high">High Priority</option>
                  <option value="critical">Critical (Immediate Stop-Work)</option>
                </select>
              </div>

              {!isDrawing ? (
                <button
                  onClick={() => { setIsDrawing(true); setPoints([]); }}
                  className="w-full py-2 rounded-lg bg-amber-500 text-slate-950 font-bold hover:brightness-110 transition flex items-center justify-center gap-1.5"
                >
                  <Plus className="h-4 w-4" /> Start Drawing Polygon
                </button>
              ) : (
                <div className="flex gap-2">
                  <button
                    onClick={handleSaveZone}
                    disabled={points.length < 3}
                    className="flex-1 py-2 rounded-lg bg-emerald-500 text-slate-950 font-bold hover:brightness-110 disabled:opacity-40 transition flex items-center justify-center gap-1"
                  >
                    <Save className="h-4 w-4" /> Save Zone ({points.length} pts)
                  </button>
                  <button
                    onClick={() => { setIsDrawing(false); setPoints([]); }}
                    className="px-3 py-2 rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700"
                  >
                    Cancel
                  </button>
                </div>
              )}
            </div>

            {/* Saved Zones List */}
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-2">
              <h3 className="font-bold text-white">Active Zones ({zones.length})</h3>
              {zones.length === 0 ? (
                <p className="text-slate-500">No restricted zones defined on this camera.</p>
              ) : (
                zones.map(z => (
                  <div key={z.id} className="flex items-center justify-between p-2 rounded-lg bg-slate-900 border border-slate-800">
                    <div>
                      <div className="font-semibold text-slate-200">{z.zone_name}</div>
                      <div className="text-[10px] text-rose-400 uppercase font-mono">{z.severity}</div>
                    </div>
                    <button 
                      onClick={() => handleDeleteZone(z.id)}
                      className="p-1 text-slate-400 hover:text-rose-400 transition"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
