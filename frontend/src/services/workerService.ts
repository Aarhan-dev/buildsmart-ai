import { Worker } from '../types';
export const workerService = {
  getAll(): Worker[] {
    const raw = localStorage.getItem('buildsmart_workers');
    return raw ? JSON.parse(raw) : [];
  }
};
