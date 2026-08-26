import { Material } from '../types';
export const materialService = {
  getAll(): Material[] {
    const raw = localStorage.getItem('buildsmart_materials');
    return raw ? JSON.parse(raw) : [];
  }
};
