import React, { useState } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { DocumentItem } from '../types';
import { FileText, Plus, Download, Trash2, Folder, Upload, Eye, FileSpreadsheet, FileCheck, Image as ImageIcon } from 'lucide-react';
import { formatDate } from '../utils/formatters';

export const Documents: React.FC = () => {
  const { selectedProject, documents, addDocument, deleteDocument } = useBuilderData();
  const [showModal, setShowModal] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string>('all');

  const [form, setForm] = useState({
    title: '',
    category: 'plans' as any,
    file_type: 'PDF',
    file_size: '2.4 MB',
    file_url: '',
    uploaded_by: 'Project Head'
  });

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-2">
        <Folder className="h-10 w-10 mx-auto text-slate-600" />
        <h3 className="font-bold text-white">No Project Selected</h3>
        <p className="text-xs">Please select or create a project from the top bar first to view and upload documents.</p>
      </div>
    );
  }

  const projectDocs = documents.filter(d => d.project_id === selectedProject.id);
  const filteredDocs = selectedCategory === 'all' 
    ? projectDocs 
    : projectDocs.filter(d => d.category === selectedCategory);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      const ext = file.name.split('.').pop()?.toUpperCase() || 'FILE';
      const sizeMB = (file.size / (1024 * 1024)).toFixed(1) + ' MB';
      setForm(prev => ({
        ...prev,
        title: prev.title || file.name.replace(/\.[^/.]+$/, ''),
        file_type: ext,
        file_size: sizeMB,
        file_url: URL.createObjectURL(file)
      }));
    }
  };

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title.trim()) return;

    addDocument({
      project_id: selectedProject.id,
      title: form.title.trim(),
      category: form.category,
      file_url: form.file_url || '#',
      file_type: form.file_type || 'PDF',
      file_size: form.file_size || '1.8 MB',
      uploaded_by: form.uploaded_by || 'Site Engineer'
    });

    setShowModal(false);
    setForm({
      title: '',
      category: 'plans',
      file_type: 'PDF',
      file_size: '2.4 MB',
      file_url: '',
      uploaded_by: 'Project Head'
    });
    setSelectedFile(null);
  };

  const getCategoryIcon = (cat: string) => {
    switch (cat) {
      case 'plans': return <Folder className="h-5 w-5 text-blue-400" />;
      case 'permits': return <FileCheck className="h-5 w-5 text-emerald-400" />;
      case 'contracts': return <FileSpreadsheet className="h-5 w-5 text-purple-400" />;
      case 'certificates': return <FileText className="h-5 w-5 text-amber-400" />;
      default: return <FileText className="h-5 w-5 text-slate-400" />;
    }
  };

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
            <FileText className="h-5 w-5 text-amber-400" />
            Project Documents, Drawings & Plans
          </h2>
          <p className="text-slate-400">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> • Structural blueprints, municipal NOCs, RERA permits, and contractor agreements
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
        >
          <Upload className="h-4 w-4" /> Upload Document
        </button>
      </div>

      {/* Category Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'all', label: `All Documents (${projectDocs.length})` },
          { id: 'plans', label: 'Architectural Plans' },
          { id: 'permits', label: 'RERA & Permits' },
          { id: 'contracts', label: 'Trade Contracts' },
          { id: 'certificates', label: 'QC Certificates' },
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setSelectedCategory(tab.id)}
            className={`px-3 py-1.5 rounded-xl font-bold transition text-xs ${
              selectedCategory === tab.id
                ? 'bg-amber-500 text-slate-950'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Empty State vs Document Grid */}
      {filteredDocs.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <FileText className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">No documents uploaded yet</h3>
            <p className="text-slate-400 max-w-sm mx-auto">
              Upload architectural CAD plans, RERA approvals, municipal NOCs, and trade contracts to keep your site compliant.
            </p>
          </div>
          <button
            onClick={() => setShowModal(true)}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs"
          >
            + Upload First Document
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredDocs.map(doc => (
            <div key={doc.id} className="p-5 rounded-2xl border border-slate-800 bg-slate-900 hover:border-slate-700 transition space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 shrink-0">
                      {getCategoryIcon(doc.category)}
                    </div>
                    <div>
                      <h4 className="font-bold text-white text-sm line-clamp-1">{doc.title}</h4>
                      <div className="text-[11px] text-slate-400 uppercase font-mono mt-0.5">
                        {doc.category} • {doc.file_type} ({doc.file_size})
                      </div>
                    </div>
                  </div>
                  <button
                    onClick={() => deleteDocument(doc.id)}
                    className="p-1 text-slate-500 hover:text-rose-400 transition shrink-0"
                    title="Delete"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 text-[10px] text-slate-400 flex items-center justify-between">
                <span>By: {doc.uploaded_by || 'Admin'}</span>
                <span>{formatDate(doc.created_at)}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Upload Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Upload className="h-4 w-4 text-amber-400" />
                Upload Project Document
              </h3>
              <button onClick={() => setShowModal(false)} className="text-slate-500 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleAdd} className="space-y-3">
              {/* File Input Area */}
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Select File</label>
                <label className="border-2 border-dashed border-slate-700 hover:border-amber-500/50 rounded-2xl p-4 flex flex-col items-center justify-center cursor-pointer bg-slate-950 transition">
                  <Upload className="h-6 w-6 text-amber-400 mb-1" />
                  <span className="text-slate-300 font-semibold">
                    {selectedFile ? selectedFile.name : 'Click to select file (PDF, DWG, DOCX, PNG)'}
                  </span>
                  <span className="text-[10px] text-slate-500 mt-0.5">Max size 25MB</span>
                  <input type="file" onChange={handleFileChange} className="hidden" />
                </label>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Document Title *</label>
                <input
                  required
                  placeholder="e.g. Tower A Structural Drawing Rev 3"
                  value={form.title}
                  onChange={e => setForm({...form, title: e.target.value})}
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 focus:border-amber-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Category</label>
                  <select
                    value={form.category}
                    onChange={e => setForm({...form, category: e.target.value as any})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  >
                    <option value="plans">Architectural & Structural Plans</option>
                    <option value="permits">Municipal & RERA Permits</option>
                    <option value="contracts">Trade & Vendor Contracts</option>
                    <option value="certificates">Material QC Certificates</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Uploaded By</label>
                  <input
                    placeholder="e.g. Chief Architect"
                    value={form.uploaded_by}
                    onChange={e => setForm({...form, uploaded_by: e.target.value})}
                    className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110"
                >
                  Save Document
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
