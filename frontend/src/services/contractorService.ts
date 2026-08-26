import { Contractor } from '../types';
export const contractorService = {
  getAll(): Contractor[] {
    const raw = localStorage.getItem('buildsmart_contractors');
    return raw ? JSON.parse(raw) : [];
  }
};
