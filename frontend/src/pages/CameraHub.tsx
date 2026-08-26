import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { Camera } from '../types';
import { Video, Plus, ShieldCheck, Eye, Trash2 } from 'lucide-react';

export const CameraHub: React.FC = () => {
  const { selectedProject, cameras, addCamera, deleteCamera } = useBuilderData();
  const [showAddModal, setShowAddModal] = useState(false);

  const [form, setForm] = useState({
    name: '',
    camera_code: '',
    location: 'Main Tower Crane 1',
    camera_type: 'Webcam' as any,
    stream_url: ''
  });

  if (!selectedProject) {
    return <div className="p-8 text-center text-slate-400">Please select or create a project first.</div>;
  }

  const handleAddCam = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    addCamera({
      project_id: selectedProject.id,
      camera_code: form.camera_code.trim() || `CAM-${Date.now().toString().slice(-4)}`,
      name: form.name.trim(),
      location: form.location,
      camera_type: form.camera_type,
      stream_url: form.stream_url,
      status: 'online'
    });
    setShowAddModal(false);
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <Video className="h-5 w-5 text-amber-400" />
            Site Cameras & AI Surveillance Feeds
          </h2>
          <p className="text-xs text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Connect real CCTV, RTSP streams, or test webcams for AI monitoring
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Plus className="h-4 w-4" /> Add Camera Feed
        </button>
      </div>

      {cameras.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <Video className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">AI monitoring is ready.</h3>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">Connect a camera feed or test webcam to begin automated PPE compliance and zone intrusion surveillance.</p>
          </div>
          <button onClick={() => setShowAddModal(true)} className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs">+ Connect Camera</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
          {cameras.map(cam => (
            <div key={cam.id} className="rounded-3xl border border-slate-800 bg-slate-900 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-mono text-slate-500">{cam.camera_code}</span>
                  <h3 className="font-bold text-white text-base">{cam.name}</h3>
                  <span className="text-slate-400">{cam.location}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold text-[10px]">LIVE</span>
                  <button onClick={() => deleteCamera(cam.id)} className="p-1 text-slate-500 hover:text-rose-400"><Trash2 className="h-4 w-4" /></button>
                </div>
              </div>

              {/* Stream Frame Canvas / Placeholder */}
              <div className="relative aspect-video bg-slate-950 rounded-2xl overflow-hidden border border-slate-800 flex items-center justify-center text-center p-4">
                <div className="space-y-2">
                  <Eye className="h-8 w-8 text-amber-400 mx-auto animate-pulse" />
                  <div className="text-slate-300 font-bold">AI Video Stream Active</div>
                  <div className="text-[10px] text-slate-500 font-mono">Stream Type: {cam.camera_type}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Camera Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Connect Site Camera</h3>
            <form onSubmit={handleAddCam} className="space-y-3">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Camera Name *</label>
                <input required placeholder="e.g. Tower A Slab Edge CCTV" value={form.name} onChange={e => setForm({...form, name: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Camera Feed Source</label>
                  <select value={form.camera_type} onChange={e => setForm({...form, camera_type: e.target.value as any})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100">
                    <option value="Webcam">Integrated / USB Webcam</option>
                    <option value="Simulated Feed">Simulated Site Video</option>
                    <option value="RTSP Stream">RTSP CCTV IP Stream</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Location</label>
                  <input value={form.location} onChange={e => setForm({...form, location: e.target.value})} className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300">Cancel</button>
                <button type="submit" className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110">Connect Camera</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
