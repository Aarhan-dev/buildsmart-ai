import { Tower, Floor, Unit } from '../types';

export const inventoryService = {
  getTowers(): Tower[] {
    const raw = localStorage.getItem('buildsmart_towers');
    return raw ? JSON.parse(raw) : [];
  },
  getFloors(): Floor[] {
    const raw = localStorage.getItem('buildsmart_floors');
    return raw ? JSON.parse(raw) : [];
  },
  getUnits(): Unit[] {
    const raw = localStorage.getItem('buildsmart_units');
    return raw ? JSON.parse(raw) : [];
  }
};
