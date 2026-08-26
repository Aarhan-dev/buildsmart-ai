import { Customer } from '../types';

export const customerService = {
  getAll(): Customer[] {
    const raw = localStorage.getItem('buildsmart_customers');
    return raw ? JSON.parse(raw) : [];
  }
};
