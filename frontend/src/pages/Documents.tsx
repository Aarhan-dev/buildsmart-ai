import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useBuilderData } from '../context/BuilderDataContext';
import { DocumentItem } from '../types';
import { 
  FileText, Plus, Download, Trash2, Folder, Upload, Eye, 
  FileSpreadsheet, FileCheck, Search, RefreshCw, AlertCircle, 
  Loader2, AlertTriangle, CheckCircle2, Building, ShieldCheck
} from 'lucide-react';
import { formatDate } from '../utils/formatters';
import { DocumentViewerModal } from '../components/documents/DocumentViewerModal';
import { documentService } from '../services/documentService';

export const Documents: React.FC = () => {
  const { selectedProject, documents, addDocument, deleteDocument, currentUser } = useBuilderData();

  // Local component states
  const [projectDocs, setProjectDocs] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Filter & Search states
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  
  // Modals & Upload states
  const [showUploadModal, setShowUploadModal] = useState<boolean>(false);
  const [viewingDoc, setViewingDoc] = useState<DocumentItem | null>(null);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [form, setForm] = useState({
    title: '',
    category: 'plans' as any,
    uploaded_by: currentUser?.full_name || 'Site Engineer'
  });

  // Authoritative Document Fetching from FastAPI / Supabase PostgreSQL backend
  const fetchDocuments = useCallback(async () => {
    if (!selectedProject?.id) {
      setProjectDocs([]);
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const docs = await documentService.list(selectedProject.id);
      setProjectDocs(docs);
      
      // Synchronize into BuilderDataContext for global metrics without generating fake IDs
      docs.forEach(doc => {
        addDocument(doc);
      });
    } catch (err: any) {
      console.error('[Documents] Fetch failed:', err);
      const rawDetail = err.response?.data?.detail || err.message || 'Unable to connect to document server.';
      let displayMsg = 'Unable to load documents.';
      if (typeof rawDetail === 'string') {
        displayMsg = rawDetail;
      } else if (Array.isArray(rawDetail)) {
        displayMsg = rawDetail.map((d: any) => d.msg || JSON.stringify(d)).join(', ');
      } else if (typeof rawDetail === 'object') {
        displayMsg = JSON.stringify(rawDetail);
      }
      setError(displayMsg);
    } finally {
      setLoading(false);
    }
  }, [selectedProject?.id, addDocument]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  // Handle file selection
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      setForm(prev => ({
        ...prev,
        title: prev.title || file.name.replace(/\.[^/.]+$/, '')
      }));
    }
  };

  // Handle document upload
  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title.trim()) {
      setUploadError('Please enter a document title.');
      return;
    }
    if (!selectedFile) {
      setUploadError('Please choose a file to upload.');
      return;
    }
    if (!selectedProject?.id) {
      setUploadError('No active project selected.');
      return;
    }

    setIsUploading(true);
    setUploadError(null);

    try {
      const uploadedDoc = await documentService.upload(
        selectedFile,
        selectedProject.id,
        form.title.trim(),
        form.category,
        form.uploaded_by || currentUser?.full_name || 'Site Engineer'
      );

      // Update local authoritative list and context
      setProjectDocs(prev => [uploadedDoc, ...prev.filter(d => d.id !== uploadedDoc.id)]);
      addDocument(uploadedDoc);

      // Reset modal and form
      setShowUploadModal(false);
      setSelectedFile(null);
      setForm({
        title: '',
        category: 'plans',
        uploaded_by: currentUser?.full_name || 'Site Engineer'
      });
    } catch (err: any) {
      console.error('[Documents] Upload error:', err);
      const rawDetail = err.response?.data?.detail || err.message || 'Failed to upload document to persistent storage.';
      let displayMsg = 'Failed to upload document.';
      if (typeof rawDetail === 'string') {
        displayMsg = rawDetail;
      } else if (Array.isArray(rawDetail)) {
        displayMsg = rawDetail.map((d: any) => d.msg || JSON.stringify(d)).join(', ');
      } else if (typeof rawDetail === 'object') {
        displayMsg = JSON.stringify(rawDetail);
      }
      setUploadError(displayMsg);
    } finally {
      setIsUploading(false);
    }
  };

  // Handle document deletion
  const handleDeleteDocument = async (doc: DocumentItem) => {
    if (!confirm(`Are you sure you want to permanently delete "${doc.title}"?`)) return;

    try {
      await documentService.delete(doc.id);
      setProjectDocs(prev => prev.filter(d => d.id !== doc.id));
      deleteDocument(doc.id);
    } catch (err) {
      console.error('[Documents] Delete error:', err);
      alert('Failed to delete document from server.');
    }
  };

  // Filtered documents calculation
  const filteredDocs = useMemo(() => {
    return projectDocs.filter(d => {
      const matchesCategory = selectedCategory === 'all' || d.category === selectedCategory;
      const q = searchQuery.trim().toLowerCase();
      const matchesQuery = !q ||
        d.title.toLowerCase().includes(q) ||
        d.category.toLowerCase().includes(q) ||
        (d.uploaded_by && d.uploaded_by.toLowerCase().includes(q)) ||
        (d.file_type && d.file_type.toLowerCase().includes(q));
      return matchesCategory && matchesQuery;
    });
  }, [projectDocs, selectedCategory, searchQuery]);

  const getCategoryIcon = (cat: string) => {
    switch (cat.toLowerCase()) {
      case 'plans': return <Folder className="h-5 w-5 text-blue-400" />;
      case 'permits': return <FileCheck className="h-5 w-5 text-emerald-400" />;
      case 'contracts': return <FileSpreadsheet className="h-5 w-5 text-purple-400" />;
      case 'certificates': return <FileText className="h-5 w-5 text-amber-400" />;
      default: return <FileText className="h-5 w-5 text-slate-400" />;
    }
  };

  const getCategoryBadgeClass = (cat: string) => {
    switch (cat.toLowerCase()) {
      case 'plans': return 'bg-blue-500/10 text-blue-400 border-blue-500/20';
      case 'permits': return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20';
      case 'contracts': return 'bg-purple-500/10 text-purple-400 border-purple-500/20';
      case 'certificates': return 'bg-amber-500/10 text-amber-400 border-amber-500/20';
      default: return 'bg-slate-800 text-slate-300 border-slate-700';
    }
  };

  if (!selectedProject) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-3 max-w-md mx-auto">
        <Folder className="h-12 w-12 mx-auto text-slate-600" />
        <h3 className="font-bold text-white text-base">No Project Selected</h3>
        <p className="text-xs text-slate-400">Please select an active construction project from the top navigation bar to manage blueprints, municipal NOCs, and contracts.</p>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto text-xs animate-fade-in-up">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-black text-white tracking-tight flex items-center gap-2">
              <FileText className="h-5 w-5 text-amber-400" />
              Project Documents, Blueprints & Contracts
            </h2>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              Supabase Storage
            </span>
          </div>
          <p className="text-slate-400 mt-1">
            Site: <strong className="text-slate-200">{selectedProject.name}</strong> ({selectedProject.project_code || 'RERA'}) • Architectural CAD drawings, structural NOCs, permits, and trade agreements
          </p>
        </div>
        
        <div className="flex items-center gap-2">
          <button
            onClick={fetchDocuments}
            disabled={loading}
            className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 font-semibold text-xs flex items-center gap-1.5 transition disabled:opacity-50"
            title="Refresh documents from server"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin text-amber-400' : ''}`} />
            <span>Sync</span>
          </button>

          <button
            onClick={() => {
              setUploadError(null);
              setShowUploadModal(true);
            }}
            className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:bg-amber-400 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition active:scale-95"
          >
            <Upload className="h-4 w-4" /> 
            <span>Upload Document</span>
          </button>
        </div>
      </div>

      {/* Category Tabs & Search Bar */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-3">
        {/* Category Tabs */}
        <div className="flex flex-wrap gap-1.5 w-full md:w-auto">
          {[
            { id: 'all', label: `All (${projectDocs.length})` },
            { id: 'plans', label: 'Architectural Plans' },
            { id: 'permits', label: 'RERA & Permits' },
            { id: 'contracts', label: 'Trade Contracts' },
            { id: 'certificates', label: 'QC & Soil Reports' },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setSelectedCategory(tab.id)}
              className={`px-3 py-1.5 rounded-xl font-bold transition text-xs ${
                selectedCategory === tab.id
                  ? 'bg-amber-500 text-slate-950 shadow-md shadow-amber-500/10'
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
            placeholder="Search documents by title, tag, author..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-white placeholder-slate-500 focus:outline-none focus:border-amber-500 text-xs"
          />
        </div>
      </div>

      {/* 1. LOADING STATE */}
      {loading && (
        <div className="rounded-3xl border border-slate-800 bg-slate-900/60 p-12 text-center space-y-3">
          <Loader2 className="h-8 w-8 animate-spin text-amber-400 mx-auto" />
          <div className="text-sm font-bold text-white">Loading Project Documents...</div>
          <p className="text-xs text-slate-400">Retrieving persistent blueprints and files from Supabase Storage.</p>
        </div>
      )}

      {/* 2. ERROR STATE (WITH RETRY) */}
      {!loading && error && (
        <div className="rounded-3xl border border-rose-500/30 bg-rose-950/20 p-8 text-center space-y-4">
          <div className="w-12 h-12 rounded-full bg-rose-500/10 text-rose-400 flex items-center justify-center mx-auto border border-rose-500/30">
            <AlertTriangle className="h-6 w-6" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">Failed to Load Documents</h3>
            <p className="text-xs text-rose-300 max-w-md mx-auto">{error}</p>
          </div>
          <button
            onClick={fetchDocuments}
            className="px-4 py-2 rounded-xl bg-rose-500 text-white font-bold text-xs hover:bg-rose-600 transition inline-flex items-center gap-2"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Try Again
          </button>
        </div>
      )}

      {/* 3. EMPTY STATE */}
      {!loading && !error && filteredDocs.length === 0 && (
        <div className="rounded-3xl border border-slate-800 bg-slate-900/80 p-12 text-center space-y-4 shadow-xl">
          <div className="w-14 h-14 rounded-full bg-slate-800 flex items-center justify-center mx-auto text-slate-500">
            <FileText className="h-7 w-7" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white">
              {searchQuery ? 'No documents match your search criteria' : 'No documents uploaded yet'}
            </h3>
            <p className="text-slate-400 max-w-md mx-auto text-xs leading-relaxed">
              {searchQuery 
                ? 'Try adjusting your search terms or selecting "All" categories.'
                : 'Upload architectural CAD drawings, municipal approvals, RERA permits, and contractor agreements to store them persistently in Supabase.'}
            </p>
          </div>
          <button
            onClick={() => {
              setUploadError(null);
              setShowUploadModal(true);
            }}
            className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:bg-amber-400 shadow-lg shadow-amber-500/20 transition"
          >
            + Upload First Document
          </button>
        </div>
      )}

      {/* 4. DOCUMENTS GRID */}
      {!loading && !error && filteredDocs.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredDocs.map(doc => (
            <div 
              key={doc.id} 
              className="p-5 rounded-2xl border border-slate-800 bg-slate-900/90 hover:border-slate-700 transition space-y-4 flex flex-col justify-between group shadow-sm hover:shadow-xl"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800 shrink-0 group-hover:scale-105 transition">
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
                          {doc.file_type || 'PDF'} • {doc.file_size || '1.0 MB'}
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

              {/* Card Footer: Metadata & Actions */}
              <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between gap-2">
                <div className="text-[10px] text-slate-500 truncate">
                  By {doc.uploaded_by || 'Site Engineer'} • {formatDate(doc.created_at)}
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    onClick={() => setViewingDoc(doc)}
                    className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-400 font-bold text-xs flex items-center gap-1 transition"
                    title="Open Document Viewer"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    <span>View</span>
                  </button>

                  <a
                    href={documentService.getResolvedUrl(doc.file_url)}
                    download={doc.title}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="p-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition"
                    title="Download Original File"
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
                Upload Project Blueprint / Document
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
                    <option value="invoices">Invoices & Bills</option>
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
                  className="px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold hover:bg-amber-400 disabled:opacity-50 flex items-center gap-1.5 shadow-lg shadow-amber-500/20 transition"
                >
                  {isUploading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>Saving to Supabase...</span>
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
