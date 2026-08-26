import { Expense } from '../types';

export const financeService = {
  getExpenses(): Expense[] {
    const raw = localStorage.getItem('buildsmart_expenses');
    return raw ? JSON.parse(raw) : [];
  }
};
