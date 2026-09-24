import api from './api';
import { DocumentItem } from '../types';

export const documentService = {
  async list(projectId?: number | string, category?: string): Promise<DocumentItem[]> {
    try {
      const params: Record<string, any> = {};
      if (projectId) {
        const numId = typeof projectId === 'number' ? projectId : parseInt(projectId, 10);
        if (!isNaN(numId) && numId > 0) {
          params.project_id = numId;
        }
      }
      if (category && category !== 'all') {
        params.category = category;
      }

      const res = await api.get('/site-data/documents', { params });
      if (Array.isArray(res.data)) {
        return res.data.map((d: any) => ({
          id: String(d.id),
          project_id: String(d.project_id),
          title: d.title,
          category: d.category || 'plans',
          file_url: d.file_url,
          file_type: d.file_type || 'PDF',
          file_size: d.file_size || '1.0 MB',
          uploaded_by: d.uploaded_by || 'Site Engineer',
          created_at: d.created_at || new Date().toISOString()
        }));
      }
      return [];
    } catch (err) {
      console.warn('[documentService] Could not fetch documents from API:', err);
      return [];
    }
  },

  async upload(
    file: File,
    projectId: number | string,
    title: string,
    category: string = 'plans',
    uploadedBy: string = 'Site Engineer'
  ): Promise<DocumentItem> {
    const numId = typeof projectId === 'number' ? projectId : parseInt(String(projectId), 10) || 1;
    const formData = new FormData();
    formData.append('file', file);
    formData.append('project_id', String(numId));
    formData.append('title', title.trim());
    formData.append('category', category);

    const res = await api.post('/site-data/documents/upload', formData);
    const d = res.data;

    return {
      id: String(d.id),
      project_id: String(projectId),
      title: d.title || title,
      category: d.category || category,
      file_url: d.file_url,
      file_type: d.file_type || file.name.split('.').pop()?.toUpperCase() || 'PDF',
      file_size: d.file_size || `${(file.size / (1024 * 1024)).toFixed(1)} MB`,
      uploaded_by: d.uploaded_by || uploadedBy,
      created_at: d.created_at || new Date().toISOString()
    };
  },

  async delete(docId: number | string): Promise<boolean> {
    try {
      const numericId = typeof docId === 'number' ? docId : parseInt(docId, 10);
      if (!isNaN(numericId) && numericId > 0) {
        await api.delete(`/site-data/documents/${numericId}`);
        return true;
      }
      return false;
    } catch (err) {
      console.warn('[documentService] Delete failed:', err);
      return false;
    }
  },

  getResolvedUrl(rawUrl: string): string {
    if (!rawUrl) return '';
    if (
      rawUrl.startsWith('http://') ||
      rawUrl.startsWith('https://') ||
      rawUrl.startsWith('blob:') ||
      rawUrl.startsWith('data:')
    ) {
      return rawUrl;
    }

    const backendBase = import.meta.env.VITE_API_URL
      ? import.meta.env.VITE_API_URL.replace(/\/api\/?$/, '')
      : (typeof window !== 'undefined' &&
         window.location.hostname !== 'localhost' &&
         window.location.hostname !== '127.0.0.1'
          ? 'https://buildsmart-ai-miu0.onrender.com'
          : 'http://localhost:8000');

    const cleanPath = rawUrl.startsWith('/') ? rawUrl : `/${rawUrl}`;
    return `${backendBase}${cleanPath}`;
  }
};

