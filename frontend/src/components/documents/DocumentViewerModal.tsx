import React, { useState } from 'react';
import { DocumentItem } from '../../types';
import { 
  X, Download, ExternalLink, ZoomIn, ZoomOut, RotateCw, 
  FileText, Image as ImageIcon, FileCheck, FileSpreadsheet, Folder,
  Maximize2, AlertCircle
} from 'lucide-react';
import { formatDate } from '../../utils/formatters';

interface DocumentViewerModalProps {
  document: DocumentItem | null;
  onClose: () => void;
}

export const DocumentViewerModal: React.FC<DocumentViewerModalProps> = ({ document, onClose }) => {
  const [zoomLevel, setZoomLevel] = useState<number>(100);
  const [rotation, setRotation] = useState<number>(0);

  if (!document) return null;

  const fileType = (document.file_type || '').toUpperCase();
  const isPDF = fileType === 'PDF' || document.file_url.toLowerCase().endsWith('.pdf');
  const isImage = ['JPG', 'JPEG', 'PNG', 'WEBP', 'SVG', 'GIF'].includes(fileType) || 
                  /\.(jpg|jpeg|png|webp|svg|gif)$/i.test(document.file_url);

  // Compute resolved file URL (relative backend paths point to API origin or current host)
  const resolvedUrl = document.file_url.startsWith('http') || document.file_url.startsWith('blob:') || document.file_url.startsWith('data:')
    ? document.file_url
    : `${window.location.origin}${document.file_url}`;

  const handleZoomIn = () => setZoomLevel(prev => Math.min(prev + 25, 250));
  const handleZoomOut = () => setZoomLevel(prev => Math.max(prev - 25, 50));
  const handleRotate = () => setRotation(prev => (prev + 90) % 360);
  const handleReset = () => {
    setZoomLevel(100);
    setRotation(0);
  };

  const getCategoryBadge = (category: string) => {
    switch (category) {
      case 'plans': return { label: 'Architectural / CAD Plan', color: 'bg-blue-500/20 text-blue-400 border-blue-500/30' };
      case 'permits': return { label: 'RERA & Permit NOC', color: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' };
      case 'contracts': return { label: 'Trade Agreement', color: 'bg-purple-500/20 text-purple-400 border-purple-500/30' };
      case 'certificates': return { label: 'QC & Soil Certificate', color: 'bg-amber-500/20 text-amber-400 border-amber-500/30' };
      default: return { label: 'Project Document', color: 'bg-slate-800 text-slate-300 border-slate-700' };
    }
  };

  const badge = getCategoryBadge(document.category);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-md p-2 sm:p-4 animate-in fade-in duration-200">
      <div className="relative w-full max-w-6xl h-[92vh] flex flex-col bg-slate-900 border border-slate-800 rounded-3xl shadow-2xl overflow-hidden">
        
        {/* Modal Header */}
        <div className="px-6 py-4 border-b border-slate-800 bg-slate-950/80 flex items-center justify-between gap-4 shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <div className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 shrink-0">
              {isPDF ? <FileText className="h-5 w-5 text-rose-400" /> :
               isImage ? <ImageIcon className="h-5 w-5 text-blue-400" /> :
               <Folder className="h-5 w-5 text-amber-400" />}
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-white text-base truncate">{document.title}</h3>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${badge.color}`}>
                  {badge.label}
                </span>
              </div>
              <div className="text-[11px] text-slate-400 flex items-center gap-2 mt-0.5">
                <span>{document.file_type} • {document.file_size}</span>
                <span>•</span>
                <span>Uploaded by {document.uploaded_by || 'Site Engineer'} on {formatDate(document.created_at)}</span>
              </div>
            </div>
          </div>

          {/* Action Toolbar */}
          <div className="flex items-center gap-2 shrink-0">
            {/* Image Zoom & Rotate Controls */}
            {isImage && (
              <div className="hidden sm:flex items-center gap-1 bg-slate-900 p-1 rounded-xl border border-slate-800 mr-2">
                <button
                  onClick={handleZoomOut}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
                  title="Zoom Out"
                >
                  <ZoomOut className="h-4 w-4" />
                </button>
                <span className="text-[11px] font-mono text-slate-300 px-1">{zoomLevel}%</span>
                <button
                  onClick={handleZoomIn}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
                  title="Zoom In"
                >
                  <ZoomIn className="h-4 w-4" />
                </button>
                <button
                  onClick={handleRotate}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
                  title="Rotate 90°"
                >
                  <RotateCw className="h-4 w-4" />
                </button>
              </div>
            )}

            <a
              href={resolvedUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold flex items-center gap-1.5 transition"
              title="Open in New Tab"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">New Tab</span>
            </a>

            <a
              href={resolvedUrl}
              download={document.title}
              className="px-3.5 py-1.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-bold flex items-center gap-1.5 transition shadow-lg shadow-amber-500/20"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Download</span>
            </a>

            <button
              onClick={onClose}
              className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition ml-2"
              title="Close Viewer"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Viewer Content Area */}
        <div className="flex-1 bg-slate-950 overflow-auto relative flex items-center justify-center p-4">
          
          {/* PDF Viewer Mode */}
          {isPDF ? (
            <div className="w-full h-full rounded-2xl overflow-hidden border border-slate-800 bg-slate-900 shadow-inner">
              <iframe
                src={`${resolvedUrl}#toolbar=1&navpanes=0&scrollbar=1`}
                title={document.title}
                className="w-full h-full border-0 rounded-2xl"
              />
            </div>
          ) : isImage ? (
            /* Image Preview with Dynamic Zoom & Rotation */
            <div className="w-full h-full flex items-center justify-center overflow-auto p-4">
              <img
                src={resolvedUrl}
                alt={document.title}
                style={{
                  transform: `scale(${zoomLevel / 100}) rotate(${rotation}deg)`,
                  transition: 'transform 0.15s ease-out',
                  maxWidth: '100%',
                  maxHeight: '100%',
                  objectFit: 'contain',
                }}
                className="rounded-xl shadow-2xl select-none"
              />
            </div>
          ) : (
            /* Unsupported / Generic Document Type Screen */
            <div className="max-w-md text-center space-y-4 p-8 rounded-3xl bg-slate-900 border border-slate-800">
              <AlertCircle className="h-12 w-12 text-amber-400 mx-auto" />
              <div className="space-y-1">
                <h4 className="text-base font-bold text-white">Preview not supported for {fileType} format</h4>
                <p className="text-xs text-slate-400">
                  This document type cannot be rendered inline in the browser. You can download the file or open it with your device's native CAD / Office viewer.
                </p>
              </div>
              <a
                href={resolvedUrl}
                download={document.title}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-amber-500 text-slate-950 font-bold text-xs hover:brightness-110 shadow-lg shadow-amber-500/20"
              >
                <Download className="h-4 w-4" /> Download {document.title}
              </a>
            </div>
          )}

        </div>

        {/* Modal Footer Info */}
        <div className="px-6 py-2.5 border-t border-slate-800 bg-slate-950 text-[11px] text-slate-500 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-400"></span>
            <span>Document securely loaded from project storage</span>
          </div>
          <div>Press ESC or click ✕ to return to document list</div>
        </div>

      </div>
    </div>
  );
};
