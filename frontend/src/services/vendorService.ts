import { Vendor } from '../types';
export const vendorService = {
  getAll(): Vendor[] {
    const raw = localStorage.getItem('buildsmart_vendors');
    return raw ? JSON.parse(raw) : [];
  }
};
