import { DailyReport } from '../types';
export const reportService = {
  getAll(): DailyReport[] {
    const raw = localStorage.getItem('buildsmart_daily_reports');
    return raw ? JSON.parse(raw) : [];
  }
};
