import { Incident, Camera } from '../types';
export const safetyService = {
  getIncidents(): Incident[] {
    const raw = localStorage.getItem('buildsmart_incidents');
    return raw ? JSON.parse(raw) : [];
  },
  getCameras(): Camera[] {
    const raw = localStorage.getItem('buildsmart_cameras');
    return raw ? JSON.parse(raw) : [];
  }
};
