import React, { useState, useEffect } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { DocumentItem } from '../types';
import { 
  FileText, Plus, Download, Trash2, Folder, Upload, Eye, 
  FileSpreadsheet, FileCheck, Image as ImageIcon, Search, Filter,
  Sparkles, CheckCircle2, AlertCircle, HardHat, Loader2
} from 'lucide-react';
import { formatDate } from '../utils/formatters';
import { DocumentViewerModal } from '../components/documents/DocumentViewerModal';
import api from '../services/api';
import { resolveBackendProjectId } from '../utils/projectResolver';

export const Documents: React.FC = () => {
  const { selectedProject, updateProject, documents, deleteDocument } = useBuilderData();
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [viewingDoc, setViewingDoc] = useState<DocumentItem | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Backend documents state
  const [backendDocs, setBackendDocs] = useState<DocumentItem[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [backendProjectId, setBackendProjectId] = useState<number | null>(null);

  const [form, setForm] = useState({
    title: '',
    category: 'plans' as any,
    file_type: 'PDF',
    file_size: '2.4 MB',
    file_url: '',
    uploaded_by: 'Site Engineer'
  });

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  // Fetch persistent documents from FastAPI backend when selected project changes
  useEffect(() => {
    let isMounted = true;

    const loadDocuments = async () => {
      if (!selectedProject) {
        setBackendDocs([]);
        setBackendProjectId(null);
        return;
      }

      setLoadingDocs(true);
      try {
        const resolvedId = await resolveBackendProjectId(selectedProject, updateProject);
        if (!isMounted) return;
        setBackendProjectId(resolvedId);

        if (resolvedId) {
          const res = await api.get('/site-data/documents', {
            params: { project_id: resolvedId }
          });

          if (isMounted && Array.isArray(res.data)) {
            const normalized: DocumentItem[] = res.data.map((d: any) => ({
              id: String(d.id),
              project_id: selectedProject.id,
              title: d.title,
              category: d.category || 'plans',
              file_url: d.file_url,
              file_type: d.file_type || 'PDF',
              file_size: d.file_size || '1.0 MB',
              uploaded_by: d.uploaded_by || 'Site Engineer',
              created_at: d.created_at || new Date().toISOString()
            }));
            setBackendDocs(normalized);
            return;
          }
        }
      } catch (err) {
        console.warn('[Documents] Could not load backend documents:', err);
      } finally {
        if (isMounted) setLoadingDocs(false);
      }
    };

    loadDocuments();

    return () => {
      isMounted = false;
    };
  }, [selectedProject?.id, selectedProject?.backend_project_id]);

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-3 max-w-md mx-auto">
        <Folder className="h-12 w-12 mx-auto text-slate-600" />
        <h3 className="font-bold text-white text-base">No Project Selected</h3>
        <p className="text-xs">Please select or create an active project from the top navigation bar to manage blueprints, permits, and contracts.</p>
      </div>
    );
  }

  // Authoritative document list: backend docs if resolved, with fallback to local workspace docs
  const workspaceDocs = documents.filter(d => d.project_id === selectedProject.id);
  const displayDocs = backendProjectId ? backendDocs : (backendDocs.length > 0 ? backendDocs : workspaceDocs);
  
  const filteredDocs = displayDocs.filter(d => {
    const matchesCategory = selectedCategory === 'all' || d.category === selectedCategory;
    const matchesQuery = !searchQuery.trim() || 
      d.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      d.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (d.uploaded_by && d.uploaded_by.toLowerCase().includes(searchQuery.toLowerCase())) ||
      d.file_type.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesQuery;
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      const ext = file.name.split('.').pop()?.toUpperCase() || 'PDF';
      const sizeMB = file.size >= 1024 * 1024 
        ? `${(file.size / (1024 * 1024)).toFixed(1)} MB`
        : `${(file.size / 1024).toFixed(1)} KB`;

      setForm(prev => ({
        ...prev,
        title: prev.title || file.name.replace(/\.[^/.]+$/, ''),
        file_type: ext,
        file_size: sizeMB
      }));
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title.trim()) {
      setUploadError('Please provide a document title.');
      return;
    }
    if (!selectedFile) {
      setUploadError('Please select a file to upload.');
      return;
    }

    setIsUploading(true);
    setUploadError(null);

    try {
      // 1. Resolve backend integer project ID
      let resolvedId = backendProjectId;
      if (!resolvedId) {
        resolvedId = await resolveBackendProjectId(selectedProject, updateProject);
        setBackendProjectId(resolvedId);
      }

      if (!resolvedId) {
        throw new Error('Cannot upload document: project could not be synchronized with backend database. Please ensure the backend is reachable.');
      }

      // 2. Upload file via multipart form data to FastAPI -> Supabase Storage & PostgreSQL
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('project_id', String(resolvedId));
      formData.append('title', form.title.trim());
      formData.append('category', form.category);

      const res = await api.post('/site-data/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      if (!res.data || !res.data.id || !res.data.file_url) {
        throw new Error('Backend upload completed but returned an invalid document response.');
      }

      const newDoc: DocumentItem = {
        id: String(res.data.id),
        project_id: selectedProject.id,
        title: res.data.title || form.title.trim(),
        category: res.data.category || form.category,
        file_url: res.data.file_url,
        file_type: res.data.file_type || form.file_type,
        file_size: res.data.file_size || form.file_size,
        uploaded_by: res.data.uploaded_by || form.uploaded_by || 'Site Engineer',
        created_at: res.data.created_at || new Date().toISOString()
      };

      // Update authoritative state
      setBackendDocs(prev => [newDoc, ...prev.filter(d => d.id !== newDoc.id)]);

      setShowUploadModal(false);
      setForm({
        title: '',
        category: 'plans',
        file_type: 'PDF',
        file_size: '2.4 MB',
        file_url: '',
        uploaded_by: 'Site Engineer'
      });
      setSelectedFile(null);
    } catch (err: any) {
      console.error('[Documents] Upload error:', err);
      const detail = err.response?.data?.detail || err.message || 'Failed to upload document to backend.';
      setUploadError(typeof detail === 'string' ? detail : JSON.stringify(detail));
    } finally {
      setIsUploading(false);
    }
  };

  const handleDeleteDocument = async (doc: DocumentItem) => {
    if (!confirm(`Are you sure you want to delete "${doc.title}"?`)) return;

    const numericId = parseInt(doc.id, 10);
    if (!isNaN(numericId) && numericId > 0) {
      try {
        await api.delete(`/site-data/documents/${numericId}`);
      } catch (err) {
        console.warn('[Documents] Failed to delete document from backend API:', err);
      }
    }

    setBackendDocs(prev => prev.filter(d => d.id !== doc.id));
    deleteDocument(doc.id);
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

  const getCategoryBadgeClass = (cat: string) => {
    switch (cat) {
      case 'plans': return 'bg-blue-500/20 text-blue-400 border-blue-500/30';
      case 'permits': return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
      case 'contracts': return 'bg-purple-500/20 text-purple-400 border-purple-500/30';
      case 'certificates': return 'bg-amber-500/20 text-amber-400 border-amber-500/30';
      default: return 'bg-slate-800 text-slate-300 border-slate-700';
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
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> ({selectedProject.project_code}) • Structural blueprints, municipal NOCs, RERA permits, and contractor agreements
          </p>
        </div>
        
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              setUploadError(null);
              setShowUploadModal(true);
            }}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition"
          >
            <Upload className="h-4 w-4" /> Upload Document
          </button>
        </div>
      </div>

      {/* Search & Category Filter Bar */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-3">
        {/* Category Tabs */}
        <div className="flex flex-wrap gap-1.5 w-full md:w-auto">
          {[
            { id: 'all', label: `All (${displayDocs.length})` },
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
                  ? 'bg-amber-500 text-slate-950 shadow-md shadow-amber-500/20'
                  : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Search Input */}
        <div className="relative w-full md:w-72">
          <Search className="h-4 w-4 absolute left-3 top-2.5 text-slate-500" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search documents, plans, tags..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 text-xs"
          />
        </div>
      </div>

      {/* Loading State */}
      {loadingDocs && (
        <div className="flex items-center justify-center gap-2 py-8 text-slate-400">
          <Loader2 className="h-5 w-5 animate-spin text-amber-400" />
          <span>Loading project documents...</span>
        </div>
      )}

      {/* Documents Grid / Empty State */}
      {!loadingDocs && filteredDocs.length === 0 ? (
        <div className="rounded-3xl border border-slate-800 bg-slate-900 p-12 text-center space-y-4">
          <FileText className="h-12 w-12 mx-auto text-slate-600" />
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">
              {searchQuery ? 'No documents match your search' : 'No documents uploaded yet'}
            </h3>
            <p className="text-slate-400 max-w-md mx-auto text-xs">
              Upload architectural CAD plans, RERA approvals, municipal NOCs, and trade contracts to keep your site compliant and accessible to your engineering team.
            </p>
          </div>
          <button
            onClick={() => {
              setUploadError(null);
              setShowUploadModal(true);
            }}
            className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 shadow-lg shadow-amber-500/20"
          >
            + Upload First Document
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredDocs.map(doc => (
            <div 
              key={doc.id} 
              className="p-5 rounded-2xl border border-slate-800 bg-slate-900 hover:border-slate-700 transition space-y-4 flex flex-col justify-between group shadow-sm hover:shadow-xl"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800 shrink-0">
                      {getCategoryIcon(doc.category)}
                    </div>
                    <div className="min-w-0">
                      <h4 className="font-bold text-white text-sm truncate" title={doc.title}>
                        {doc.title}
                      </h4>
                      <div className="flex items-center gap-1.5 mt-1">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${getCategoryBadgeClass(doc.category)}`}>
                          {doc.category.toUpperCase()}
                        </span>
                        <span className="text-[10px] font-mono text-slate-500">
                          {doc.file_type} • {doc.file_size}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <button
                    onClick={() => handleDeleteDocument(doc)}
                    className="p-1.5 text-slate-500 hover:text-rose-400 transition shrink-0 rounded-lg hover:bg-slate-800"
                    title="Delete Document"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              {/* Action Buttons: View & Download */}
              <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between gap-2">
                <div className="text-[10px] text-slate-500 truncate">
                  By {doc.uploaded_by || 'Site Engineer'} • {formatDate(doc.created_at)}
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    onClick={() => setViewingDoc(doc)}
                    className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold text-xs flex items-center gap-1 transition"
                    title="Open in Document Viewer"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    <span>View</span>
                  </button>

                  <a
                    href={doc.file_url}
                    download={doc.title}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="p-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition"
                    title="Download File"
                  >
                    <Download className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Upload Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="w-full max-w-lg rounded-3xl border border-slate-800 bg-slate-900 p-6 shadow-2xl space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Upload className="h-4 w-4 text-amber-400" />
                Upload Project Document / Blueprint
              </h3>
              <button onClick={() => setShowUploadModal(false)} className="text-slate-500 hover:text-white text-sm">✕</button>
            </div>

            {uploadError && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 flex items-start gap-2">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span className="leading-tight">{uploadError}</span>
              </div>
            )}

            <form onSubmit={handleUploadSubmit} className="space-y-4">
              {/* File Dropzone Area */}
              <div className="border-2 border-dashed border-slate-700 hover:border-amber-500/60 rounded-2xl p-6 text-center bg-slate-950 transition cursor-pointer relative">
                <input
                  type="file"
                  onChange={handleFileChange}
                  accept=".pdf,.dwg,.dxf,.png,.jpg,.jpeg,.doc,.docx,.xlsx"
                  className="absolute inset-0 opacity-0 cursor-pointer w-full h-full"
                />
                <div className="space-y-2 pointer-events-none">
                  <Upload className="h-8 w-8 text-amber-400 mx-auto" />
                  <div className="font-bold text-slate-200">
                    {selectedFile ? selectedFile.name : 'Click or Drag & Drop File Here'}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Supports PDF, CAD Blueprints, PNG, JPG, Contracts, Excel (Up to 50 MB)
                  </div>
                </div>
              </div>

              {/* Title Input */}
              <div className="space-y-1">
                <label className="text-slate-400 font-bold">Document Title *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Master Structural Plan - Tower A Rev 2"
                  value={form.title}
                  onChange={e => setForm({ ...form, title: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                />
              </div>

              {/* Category & Uploader */}
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-slate-400 font-bold">Category</label>
                  <select
                    value={form.category}
                    onChange={e => setForm({ ...form, category: e.target.value as any })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  >
                    <option value="plans">Architectural & CAD Plans</option>
                    <option value="permits">RERA Approvals & Permits</option>
                    <option value="contracts">Trade & Vendor Contracts</option>
                    <option value="certificates">QC & Soil Test Reports</option>
                    <option value="other">General Documentation</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-slate-400 font-bold">Uploaded By</label>
                  <input
                    type="text"
                    value={form.uploaded_by}
                    onChange={e => setForm({ ...form, uploaded_by: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-amber-500"
                  />
                </div>
              </div>

              {/* Submit Buttons */}
              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="px-4 py-2 rounded-xl text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isUploading || !form.title.trim() || !selectedFile}
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:brightness-110 disabled:opacity-50 flex items-center gap-1.5 shadow-lg shadow-amber-500/20"
                >
                  {isUploading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>Uploading to Supabase...</span>
                    </>
                  ) : (
                    <span>Save & Upload</span>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Embedded Document Viewer Modal */}
      {viewingDoc && (
        <DocumentViewerModal
          document={viewingDoc}
          onClose={() => setViewingDoc(null)}
        />
      )}

    </div>
  );
};
