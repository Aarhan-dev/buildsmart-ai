import { DocumentItem } from '../types';
export const documentService = {
  getAll(): DocumentItem[] {
    const raw = localStorage.getItem('buildsmart_documents');
    return raw ? JSON.parse(raw) : [];
  }
};
