import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Camera } from '../types';
import { 
  Video, Plus, ShieldCheck, Eye, Trash2, Sliders, 
  Camera as CameraIcon, Radio, ShieldAlert, Sparkles, AlertTriangle
} from 'lucide-react';
import { CameraLiveMonitor } from '../components/ai/CameraLiveMonitor';
import { ZoneEditorModal } from '../components/ai/ZoneEditorModal';

export const CameraHub: React.FC = () => {
  const { selectedProject, cameras, addCamera, deleteCamera } = useBuilderData();
  const [showAddModal, setShowAddModal] = useState(false);
  const [activeZoneCam, setActiveZoneCam] = useState<Camera | null>(null);

  const [form, setForm] = useState({
    name: '',
    camera_code: '',
    location: 'Main Tower Crane 1',
    camera_type: 'Webcam' as any,
    stream_url: '',
    rtsp_user: '',
    rtsp_pass: ''
  });

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-3 max-w-md mx-auto">
        <Video className="h-12 w-12 mx-auto text-slate-600" />
        <h3 className="font-bold text-white text-base">No Project Selected</h3>
        <p className="text-xs">Please select or create an active project from the top navigation bar to configure site camera feeds.</p>
      </div>
    );
  }

  const projectCameras = cameras.filter(c => c.project_id === selectedProject.id);
  const activeCamerasCount = projectCameras.filter(c => c.connection_status === 'live' || (c.connection_status !== 'disconnected' && c.status === 'online')).length;
  const offlineCamerasCount = projectCameras.length - activeCamerasCount;

  const handleAddCam = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return;

    addCamera({
      project_id: selectedProject.id,
      camera_code: form.camera_code.trim() || `CAM-${Date.now().toString().slice(-4)}`,
      name: form.name.trim(),
      location: form.location || 'Site Perimeter',
      camera_type: form.camera_type,
      stream_url: form.stream_url || 'https://images.unsplash.com/photo-1541888946425-d0fbb180ec6b?w=800&auto=format&fit=crop&q=80',
      status: 'online',
      connection_status: 'live'
    });

    setShowAddModal(false);
    setForm({
      name: '',
      camera_code: '',
      location: 'Main Tower Crane 1',
      camera_type: 'Webcam',
      stream_url: '',
      rtsp_user: '',
      rtsp_pass: ''
    });
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Video className="h-5 w-5 text-amber-400" />
            Site Cameras & AI Computer-Vision Surveillance
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Real-time YOLO11 PPE compliance, helmet & vest verification, and restricted zone breach tracking
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs">
            <div className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-slate-300"><strong className="text-emerald-400">{activeCamerasCount}</strong> Active</span>
            </div>
            <span className="text-slate-600">|</span>
            <div className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-slate-500" />
              <span className="text-slate-400"><strong>{offlineCamerasCount}</strong> Offline</span>
            </div>
          </div>

          <button
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition"
          >
            <Plus className="h-4 w-4" /> Connect Camera Feed
          </button>
        </div>
      </div>

      {/* Empty State vs Live Camera Grid */}
      {projectCameras.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Video className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">AI Monitoring Ready</h3>
            <p className="text-slate-400 max-w-md mx-auto text-xs">
              Connect a laptop webcam, upload site photos, or integrate professional RTSP / IP CCTV streams to begin automated safety monitoring.
            </p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 shadow-lg shadow-amber-500/20"
          >
            + Connect First Camera
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {projectCameras.map(cam => (
            <div key={cam.id} className="relative group">
              <CameraLiveMonitor
                camera={cam}
                onOpenZoneEditor={(camera) => setActiveZoneCam(camera)}
              />
              <button
                onClick={() => deleteCamera(cam.id)}
                className="absolute top-3 right-3 p-1.5 rounded-lg bg-slate-950/80 hover:bg-rose-500/20 text-slate-500 hover:text-rose-400 border border-slate-800 transition"
                title="Remove Camera"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Add Camera Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Video className="h-4 w-4 text-amber-400" />
                Connect Site Camera
              </h3>
              <button onClick={() => setShowAddModal(false)} className="text-slate-500 hover:text-white text-sm">✕</button>
            </div>

            <form onSubmit={handleAddCam} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-bold mb-1">Camera Name *</label>
                <input
                  required
                  placeholder="e.g. Tower A Slab Edge CCTV"
                  value={form.name}
                  onChange={e => setForm({ ...form, name: e.target.value })}
                  className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">Camera Feed Source</label>
                  <select
                    value={form.camera_type}
                    onChange={e => setForm({ ...form, camera_type: e.target.value as any })}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="Webcam">Laptop / USB Webcam</option>
                    <option value="Simulated Feed">Simulated Site Video</option>
                    <option value="RTSP Stream">RTSP CCTV IP Stream</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">Site Location</label>
                  <input
                    value={form.location}
                    onChange={e => setForm({ ...form, location: e.target.value })}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
              </div>

              {form.camera_type === 'RTSP Stream' && (
                <div className="space-y-3 p-3 rounded-2xl bg-slate-950 border border-slate-800">
                  <div>
                    <label className="block text-slate-400 font-bold mb-1">RTSP Stream URL</label>
                    <input
                      placeholder="rtsp://192.168.1.100:554/live/ch0"
                      value={form.stream_url}
                      onChange={e => setForm({ ...form, stream_url: e.target.value })}
                      className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5 text-white font-mono text-[11px]"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-slate-400 font-bold mb-1">Username</label>
                      <input
                        placeholder="admin"
                        value={form.rtsp_user}
                        onChange={e => setForm({ ...form, rtsp_user: e.target.value })}
                        className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5 text-white font-mono text-[11px]"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-400 font-bold mb-1">Password</label>
                      <input
                        type="password"
                        placeholder="••••••••"
                        value={form.rtsp_pass}
                        onChange={e => setForm({ ...form, rtsp_pass: e.target.value })}
                        className="w-full rounded-xl border border-slate-800 bg-slate-900 px-3 py-1.5 text-white font-mono text-[11px]"
                      />
                    </div>
                  </div>
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!form.name.trim()}
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 shadow-lg shadow-amber-500/20 disabled:opacity-50"
                >
                  Connect Camera
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Restricted Danger Zone Editor Modal */}
      {activeZoneCam && (
        <ZoneEditorModal
          camera={activeZoneCam}
          onClose={() => setActiveZoneCam(null)}
          onSaved={() => setActiveZoneCam(null)}
        />
      )}

    </div>
  );
};
