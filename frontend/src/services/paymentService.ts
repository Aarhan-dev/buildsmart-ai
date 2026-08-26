import { PaymentRecord } from '../types';

export const paymentService = {
  getAll(): PaymentRecord[] {
    const raw = localStorage.getItem('buildsmart_payments');
    return raw ? JSON.parse(raw) : [];
  }
};
